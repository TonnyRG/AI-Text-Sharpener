"""Explicit character-range typography, kept separate from OCR/fitting defaults."""
import math
import unicodedata

from .geometry import round_style
from .inline_math import InlineSpan, region_has_inline_math, split_inline_math
from .typography import _text_layout, font_catalog, outline_layout, supports

FIELDS = {'font_id', 'font_size', 'letter_spacing', 'stroke_width'}
LIMITS = {'font_size': (4, 1000), 'letter_spacing': (-300, 300), 'stroke_width': (0, 12)}


def validate_styles(region):
    text, runs = region.get('style_text', ''), region.get('style_runs', [])
    if not isinstance(text, str) or len(text) > 4096 or not isinstance(runs, list) or len(runs) > 512:
        raise ValueError('局部文字样式无效。')
    previous = 0
    for run in runs:
        if not isinstance(run, dict) or not {'start', 'end'} <= run.keys() or run.keys() - (FIELDS | {'start', 'end'}):
            raise ValueError('局部文字样式属性无效。')
        start, end = run['start'], run['end']
        if type(start) is not int or type(end) is not int or not previous <= start < end <= len(text):
            raise ValueError('局部文字样式范围无效。')
        previous = end
        if 'font_id' in run and (not isinstance(run['font_id'], str) or run['font_id'] not in font_catalog()):
            raise ValueError('局部文字字体在本机不可用。')
        for key, (low, high) in LIMITS.items():
            if key in run:
                value = run[key]
                if type(value) not in (int, float) or not math.isfinite(value) or not low <= value <= high:
                    raise ValueError('局部字号、字距或笔画超出允许范围。')
                if key in ('font_size', 'letter_spacing'):
                    run[key] = round_style(value)


def has_styles(region):
    return bool(region.get('style_runs')) and region.get('style_text') == region.get('text')


def justify_line(region, colors, layout):
    """Expand word spaces and CJK boundaries, leaving tracking and glyph shapes intact."""
    width = region.get('justify_width')
    if not width or width <= layout['width'] + .005:
        return layout
    text = region['text']
    starts = list(dict.fromkeys(glyph['start'] for glyph in layout['glyphs']))
    if starts != sorted(starts):
        return layout  # No visual ordering of bidirectional runs here.
    math_ends = {s['start']: s['end'] for s in layout.get('segments', ()) if s['kind'] == 'math'}
    slots = []
    for left, right in zip(starts, starts[1:]):
        a, b = text[left], text[right]
        if text[math_ends.get(left, left + 1):right].endswith(' '):
            slots.append(right)
        elif (a not in '（【《“‘「『' and b not in '）】》”’」』，。！？、：；,.!?;:%'
              and (unicodedata.east_asian_width(a) in 'WF' or unicodedata.east_asian_width(b) in 'WF')):
            slots.append(right)
    if not slots:
        return layout
    extra = (width - layout['width']) / len(slots)
    gaps = dict.fromkeys(slots, extra)
    result = styled_layout(region, colors, gaps=gaps)
    result['justify_gaps'] = gaps
    return result


def styled_layout(region, colors, *, gaps=None):
    """Shape equal-style runs, align their baselines and retain source indices.

    Color changes do not split shaping runs. Math remains an indivisible layout
    using its own math font, with local size/stroke/color inherited from selection.
    """
    text = region['text']
    base = {key: region.get(key, 0) for key in FIELDS}
    styles = [dict(base) for _ in text]
    for run in region['style_runs'] if has_styles(region) else ():
        patch = {key: value for key, value in run.items() if key in FIELDS}
        for index in range(run['start'], run['end']):
            styles[index].update(patch)
    spans = split_inline_math(text) if region_has_inline_math(region) else (InlineSpan('text', 0, len(text), text),)
    pieces = []
    for span in spans:
        if span.kind == 'math':
            from .formula import formula_layout
            # The UI expands selections across complete formula tokens. Also
            # handle older/API-authored selections beginning inside a formula.
            index = next((i for i in range(span.start, span.end) if styles[i] != base), span.start)
            style = styles[index]
            part = formula_layout(span.value, style['font_size'], style['stroke_width'])
            part = dict(part, cluster_count=1, glyphs=[{'start': 0, 'box': [0, 0, part['width'], part['height']]}])
            color = next((c for c in colors[span.start:span.end] if c), None)
            if color:
                part['body'] = f'<g fill="{color}" color="{color}">{part["body"]}</g>'
            pieces.append((span.start, span.end, 'math', part, style['letter_spacing']))
            continue
        start = span.start
        while start < span.end:
            end = start + 1
            while end < span.end and styles[end] == styles[start]:
                end += 1
            style, value = styles[start], text[start:end]
            args = (style['font_id'], value, style['font_size'], style['letter_spacing'],
                    style['stroke_width'], tuple(colors[start:end]))
            if not supports(style['font_id'], value):
                raise ValueError('所选局部字体缺少部分字符，请选择支持这些字符的字体。')
            if gaps:
                part = _text_layout(*args, gaps=gaps, offset=start)
            else:
                part = outline_layout(*args) if value.strip() else _text_layout(*args)
            pieces.append((start, end, 'text', part, style['letter_spacing']))
            start = end
    cursor, previous_spacing, clusters = 0., 0., 0
    painted, glyphs, segments = [], [], []
    for index, (start, end, kind, part, spacing) in enumerate(pieces):
        if index:
            cursor += previous_spacing
            if gaps:
                cursor += gaps.get(start, 0)
        x, y = cursor + part['left'], -part['baseline']
        segments.append(dict(start=start, end=end, kind=kind, x=x, y=y, layout=part))
        if part['body']:
            painted.append((x, y, part['width'], part['height'],
                            f'<g transform="translate({x:.5f} {y:.5f})">{part["body"]}</g>'))
            for glyph in part['glyphs']:
                gx, gy, w, h = glyph['box']
                glyphs.append({'start': start + glyph['start'], 'box': [x + gx, y + gy, w, h]})
        cursor += part['advance']
        previous_spacing = spacing
        clusters += part['cluster_count']
    if not painted:
        raise ValueError('该区域没有可见字符。')
    left, top = min(p[0] for p in painted), min(p[1] for p in painted)
    right, bottom = max(x+w for x,y,w,h,_ in painted), max(y+h for x,y,w,h,_ in painted)
    for glyph in glyphs:
        glyph['box'][0] -= left
        glyph['box'][1] -= top
    for segment in segments:
        segment['x'] -= left
        segment['y'] -= top
    body = ''.join(p[4] for p in painted)
    return dict(width=right-left, height=bottom-top, baseline=-top, left=left, advance=cursor,
                spacing_slots=max(0, clusters-1), cluster_count=clusters, glyphs=glyphs, segments=segments,
                body=f'<g transform="translate({-left:.5f} {-top:.5f})">{body}</g>')
