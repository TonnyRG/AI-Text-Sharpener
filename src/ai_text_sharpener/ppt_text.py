"""Editable DrawingML text over the compositor's exact repaired background.

Complex math stays outlined; simple inline labels flow as native scripts.
Text is emitted as real runs, never as
invisible text under duplicate visible outlines. Fonts are referenced by name.
"""
from functools import lru_cache
from html import escape
import math
import re
import unicodedata

import numpy as np
from PIL import Image

from pptx.dml.color import RGBColor
from pptx.enum.text import MSO_AUTO_SIZE, MSO_ANCHOR, PP_ALIGN
from pptx.oxml.xmlchemy import OxmlElement

from .colors import region_layout
from .inline_math import region_has_inline_math, split_inline_math
from .ppt_vectors import add_vector_page
from .rich_text import FIELDS, has_styles
from .typography import _tt, _text_layout, font_catalog, render_mask, supports, svg_document


def element(tag, parent, **attrs):
    node = OxmlElement(tag)
    for key, value in attrs.items():
        node.set(key, str(value))
    parent.append(node)
    return node


@lru_cache(maxsize=512)
def font_info(font_id):
    font = _tt(font_id)
    entry = font_catalog()[font_id]
    names = font['name']
    family = names.getDebugName(1) or entry['family']
    style = (names.getDebugName(2) or entry['style']).lower()
    # Weight-specific legacy family names select Medium/Light/Semibold faces
    # without synthesizing bold on top of the already weighted font.
    canonical = {'regular', 'normal', 'roman', 'book', 'bold', 'italic', 'oblique',
                 'bold italic', 'bold oblique'}
    if style not in canonical:
        family = names.getDebugName(4) or family
    flags = font['OS/2'].fsSelection if 'OS/2' in font else 0
    bold = bool(flags & 32) if style in canonical else False
    italic = bool(flags & 1)
    upem = font['head'].unitsPerEm
    return dict(family=family, bold=bold, italic=italic,
                width_class=font['OS/2'].usWidthClass if 'OS/2' in font else 5,
                ascent=font['hhea'].ascent / upem, descent=-font['hhea'].descent / upem)


def character_styles(region):
    base = {key: region.get(key, 0) for key in FIELDS}
    styles = [dict(base, color=region['color']) for _ in region['text']]
    if has_styles(region):
        for run in region['style_runs']:
            patch = {key: run[key] for key in FIELDS if key in run}
            for i in range(run['start'], run['end']):
                styles[i].update(patch)
    if region.get('color_mode') == 'multi' and region.get('color_text') == region['text']:
        for run in region.get('color_runs', []):
            for i in range(run['start'], run['end']):
                styles[i]['color'] = run['color']
    return styles


@lru_cache(maxsize=512)
def editable_weight(font_id, text, size, stroke):
    """Approximate outlined thickening with an installed face of the same family.

    LibreOffice drops DrawingML run outlines. Compare actual glyph masks rather
    than assuming that e.g. 1 px always means Bold. Never change font families,
    slant, user state, or unthickened text. Keep outlines when no better face is
    available so readers supporting them can still use the original styling.
    """
    if stroke <= 0 or not text.strip():
        return font_id
    # A fixed supported sample keeps identical styles consistent across lines,
    # including runs split only because a few words have another color.
    sample = ''.join(c for c in '文字研究细胞信号响应AaBbg02368%' if supports(font_id, c))
    if not sample:
        sample = ''.join(dict.fromkeys(c for c in text if not c.isspace()))[:16]
    catalog = font_catalog()
    source = catalog[font_id]
    original = font_info(font_id)
    # Bound raster cost independently of the page's resolution/font size.
    normalized_stroke = min(12, stroke * 48 / max(size, 1))
    target, target_layout = render_mask(font_id, sample, 48, 0, normalized_stroke)

    def difference(candidate):
        mask, layout = render_mask(candidate, sample, 48)
        resized = np.asarray(Image.fromarray(mask).resize(
            (target.shape[1], target.shape[0]), Image.Resampling.BILINEAR))
        geometry = sum(abs(layout[k] - target_layout[k]) / max(target_layout[k], 1)
                       for k in ('width', 'height'))
        # Ink mass measures thickness without mistaking accumulated advance
        # differences for a change in weight. Shape/geometry break close ties.
        ink = abs(float(mask.sum()) / max(float(target.sum()), 1) - 1)
        return ink + .15 * float(np.abs(resized - target).mean()) + .15 * geometry

    best, score = font_id, difference(font_id)
    for candidate, entry in catalog.items():
        if candidate == font_id or entry['family'] != source['family']:
            continue
        face = font_info(candidate)
        if (face['italic'] != original['italic'] or face['width_class'] != original['width_class']
                or not supports(candidate, text) or not supports(candidate, sample)):
            continue
        candidate_score = difference(candidate)
        if candidate_score < score - .005:
            best, score = candidate, candidate_score
    return best


def text_pieces(region, layout):
    """Keep adjacent rich runs in one editable frame, splitting only at math."""
    if not region_has_inline_math(region):
        return [dict(start=0, end=len(region['text']), kind='text', x=0, y=0, layout=layout)]
    groups = []
    for piece in layout['segments']:
        if groups and piece['kind'] == 'text' and groups[-1][-1]['kind'] == 'text':
            groups[-1].append(piece)
        else:
            groups.append([piece])
    result = []
    for group in groups:
        first = group[0]
        if len(group) == 1:
            result.append(first)
            continue
        start, end = first['start'], group[-1]['end']
        text = region['text'][start:end]
        if not text.strip():
            continue
        part_region = dict(region, text=text, original_text=text, text_format='plain', justify_width=None)
        for prefix in ('style', 'color'):
            if region.get(prefix + '_text') != region['text']:
                continue
            part_region[prefix + '_text'] = text
            part_region[prefix + '_runs'] = [dict(run, start=max(run['start'], start)-start,
                                                  end=min(run['end'], end)-start)
                                           for run in region.get(prefix + '_runs', [])
                                           if run['start'] < end and run['end'] > start]
        part = region_layout(part_region)
        extra = sum(gap for i, gap in layout.get('justify_gaps', {}).items() if start < i < end)
        if extra:
            part = dict(part, advance=part['advance'] + extra, width=part['width'] + extra)
        result.append(dict(start=start, end=end, kind='text', layout=part,
                           x=first['x']-first['layout']['left']+part['left'],
                           y=layout['baseline']-part['baseline']))
    return result


def native_inline_label(region, styles, gaps=None):
    """Flow explicit roman labels such as EC_{50} with editable prose.

    Deliberately narrow: complex math and standalone formulas retain their
    exact vector rendering. Never guess that arbitrary TeX is plain text.
    """
    if not region_has_inline_math(region):
        return None
    spans = split_inline_math(region['text'])
    if not any(s.kind == 'text' and s.value.strip() for s in spans):
        return None
    chars, formatted = [], []
    for span in spans:
        if span.kind == 'text':
            chars.extend(span.value)
            formatted.extend(styles[span.start:span.end])
            continue
        match = re.fullmatch(r'\s*\\mathrm\s*\{\s*([A-Za-z0-9]+)\s*\}\s*([_^])\s*'
                             r'(?:\{\s*([A-Za-z0-9+\-]+)\s*\}|([A-Za-z0-9]))\s*', span.value)
        if match is None:
            return None
        # Match the compositor's local-math style selection and color rules.
        base = {key: region.get(key, 0) for key in FIELDS}
        base['color'] = styles[span.start]['color']
        style = next((s for s in styles[span.start:span.end]
                      if any(s[k] != base[k] for k in FIELDS)), base)
        color = next((r['color'] for r in region.get('color_runs', [])
                      if r['start'] < span.end and r['end'] > span.start), base['color']) \
                if region.get('color_mode') == 'multi' and region.get('color_text') == region['text'] else base['color']
        head, script = match[1], match[3] or match[4]
        if font_info(style['font_id'])['italic'] or not supports(style['font_id'], head + script):
            return None
        chars.extend(head + script)
        formatted.extend([dict(style, color=color)] * len(head))
        # Office applies its native script-size reduction from baseline;
        # shrinking sz as well would make the subscript doubly small.
        formatted.extend([dict(style, color=color,
                               baseline=-25000 if match[2] == '_' else 30000)] * len(script))
        if gaps and span.end in gaps:
            formatted[-1] = dict(formatted[-1], letter_spacing=style['letter_spacing'] + gaps[span.end])
    return ''.join(chars), formatted


def fit_native_label(native, layout):
    """Estimate a flowing line's scale from its original advance.

    Office's auto-fit may wrap even nowrap script runs. Measure native glyphs
    instead, approximating its script reduction and Asian/Latin boundary spacing.
    """
    text, styles = native
    width = 0
    start = 0
    while start < len(text):
        end = start + 1
        while end < len(text) and styles[end] == styles[start]:
            end += 1
        style = styles[start]
        fid = editable_weight(style['font_id'], text[start:end], style['font_size'], style['stroke_width'])
        size = style['font_size'] * (.58 if style.get('baseline') else 1)
        width += _text_layout(fid, text[start:end], size, style['letter_spacing'], 0, ())['advance']
        if end < len(text):
            width += style['letter_spacing']
        start = end
    for i in range(1, len(text)):
        a, b = text[i-1], text[i]
        if (a.isalnum() and b.isalnum()
                and (unicodedata.east_asian_width(a) in 'WF') != (unicodedata.east_asian_width(b) in 'WF')):
            width += max(styles[i-1]['font_size'], styles[i]['font_size']) / 4
    factor = min(1, max(layout['width'], layout['advance']) / max(width, 1))
    return text, [dict(s, font_size=s['font_size'] * factor,
                       letter_spacing=s['letter_spacing'] * factor) for s in styles]


def _office_runs(text, styles):
    """Coalesce styles and measure the actual face Office will use.

    A heavier face can have wider advances, especially for Latin text. Distribute
    the difference over the run so that it does not push following words away.
    Leave custom justification and baseline scripts to their own layout code.
    """
    start = 0
    while start < len(text):
        end = start + 1
        while end < len(text) and styles[end] == styles[start]:
            end += 1
        style = styles[start]
        value = text[start:end]
        original = style['font_id']
        size = style['font_size']
        fid = editable_weight(original, value, size, style['stroke_width'])
        spacing = style['letter_spacing']
        if fid != original and not style.get('baseline') and len(value) > 1:
            before = _text_layout(original, value, size, 0, 0, ())
            after = _text_layout(fid, value, size, 0, 0, ())
            if before['cluster_count'] == after['cluster_count'] == len(value):
                adjustment = (before['advance'] - after['advance']) / (len(value) - (end == len(text)))
                if abs(adjustment) <= .08 * size:
                    spacing += adjustment
        yield value, style, fid, spacing
        start = end


def _textbox(slide, region, layout, piece, styles, left, top, scale, native=None):
    start, end = piece['start'], piece['end']
    text = native[0] if native else region['text'][start:end]
    if not text.strip():
        return
    part = piece['layout']
    chosen = native[1] if native else styles[start:end]
    runs = list(_office_runs(text, chosen))
    ascent = max(font_info(fid)['ascent'] * s['font_size'] for _, s, fid, _ in runs)
    descent = max(font_info(fid)['descent'] * s['font_size'] for _, s, fid, _ in runs)
    # Studio coordinates refer to visible ink. Office frames start at the font
    # line box, so subtract the left side-bearing and align a shared baseline.
    x = region['x'] + piece['x'] - part['left']
    y = region['y'] + piece['y'] + part['baseline'] - ascent
    width = max(part['advance'], part['width']) + max(s['font_size'] for s in chosen)
    height = max(1, ascent + descent)
    rotation = region.get('rotation', 0)
    if rotation:
        cx = region['x'] + layout['width'] / 2
        cy = region['y'] + layout['height'] / 2
        dx, dy = x + width / 2 - cx, y + height / 2 - cy
        angle = math.radians(rotation)
        x = cx + dx * math.cos(angle) - dy * math.sin(angle) - width / 2
        y = cy + dx * math.sin(angle) + dy * math.cos(angle) - height / 2
    box = slide.shapes.add_textbox(round(left + x * scale), round(top + y * scale),
                                  max(1, round(width * scale)), max(1, round(height * scale)))
    box.name = '文字 ' + region['id']
    box.rotation = rotation
    frame = box.text_frame
    frame.margin_left = frame.margin_right = frame.margin_top = frame.margin_bottom = 0
    frame.word_wrap = False
    frame.auto_size = MSO_AUTO_SIZE.NONE
    frame.vertical_anchor = MSO_ANCHOR.BOTTOM
    body = frame._txBody.bodyPr
    body.set('vertOverflow', 'overflow')
    body.set('horzOverflow', 'overflow')
    paragraph = frame.paragraphs[0]
    paragraph.alignment = PP_ALIGN.LEFT
    paragraph.space_before = paragraph.space_after = 0
    paragraph._p.get_or_add_pPr().set('fontAlgn', 'base')
    element('a:buNone', paragraph._p.get_or_add_pPr())
    for value, style, font_id, spacing in runs:
        face = font_info(font_id)
        run = paragraph.add_run()
        run.text = value
        font = run.font
        font.name = face['family']
        font.size = max(100, min(400000, round(style['font_size'] * scale / 127))) * 127
        font.bold, font.italic = face['bold'], face['italic']
        font.color.rgb = RGBColor.from_string(style['color'].lstrip('#'))
        props = run._r.get_or_add_rPr()
        props.set('spc', str(max(-400000, min(400000, round(spacing * scale / 127)))))
        props.set('kern', '0')
        props.set('lang', 'zh-CN')
        props.set('altLang', 'en-US')
        if 'baseline' in style:
            props.set('baseline', str(style['baseline']))
        # Explicit East Asian / complex-script faces prevent theme substitution.
        element('a:ea', props, typeface=face['family'])
        element('a:cs', props, typeface=face['family'])
        if style['stroke_width'] and font_id == style['font_id']:
            line = OxmlElement('a:ln')
            line.set('w', str(round(style['stroke_width'] * scale)))
            fill = element('a:solidFill', line)
            element('a:srgbClr', fill, val=style['color'].lstrip('#'))
            element('a:round', line)
            props.insert(0, line)


def add_editable_page(slide, svg, page, left, top, width, height):
    regions = {r['id']: r for r in page['regions']}
    scale = width / page['width']

    def write_region(node):
        region = regions[node.get('data-region-id')]
        if region.get('kind') == 'formula':
            return False  # Unopened legacy projects still use their vector math.
        layout = region_layout(region)
        styles = character_styles(region)
        # Each OCR line is its own Office frame, hence always a paragraph's
        # last line. Carry the measured extra spaces in editable runs.
        gaps = layout.get('justify_gaps', {})
        for index, extra in gaps.items():
            styles[index - 1]['letter_spacing'] += extra
        native = native_inline_label(region, styles, gaps)
        if native:
            native = fit_native_label(native, layout)
            piece = dict(start=0, end=len(region['text']), x=0, y=0, layout=layout)
            _textbox(slide, region, layout, piece, styles, left, top, scale, native=native)
            return True
        for piece in text_pieces(region, layout):
            if piece['kind'] == 'text':
                _textbox(slide, region, layout, piece, styles, left, top, scale)
            else:
                color = region['color']
                if region.get('color_mode') == 'multi' and region.get('color_text') == region['text']:
                    color = next((run['color'] for run in region.get('color_runs', [])
                                  if run['start'] < piece['end'] and run['end'] > piece['start']), color)
                body = (f'<g transform="{escape(node.get("transform", ""), quote=True)}" '
                        f'fill="{color}" color="{color}"><g transform="translate({piece["x"]} {piece["y"]})">'
                        + piece['layout']['body'] + '</g></g>')
                add_vector_page(slide, svg_document(page['width'], page['height'], body),
                                page, left, top, width, height)
        return True

    # Let the compositor decide visibility, fallback and paint order. In
    # particular, protected original crops must remain above moved text.
    add_vector_page(slide, svg, page, left, top, width, height, region_writer=write_region)


def editable_summary(path):
    """Read back actual DrawingML runs, including substitutions made for stroke weight."""
    import zipfile
    from xml.etree import ElementTree as ET

    families = set()
    count = 0
    with zipfile.ZipFile(path) as archive:
        for name in archive.namelist():
            if not re.fullmatch(r'ppt/slides/slide\d+\.xml', name):
                continue
            slide = ET.fromstring(archive.read(name))
            for box in slide.findall('.//{*}sp/{*}txBody'):
                if not any(t.text for t in box.findall('.//{*}t')):
                    continue
                count += 1
                for props in box.findall('.//{*}rPr'):
                    for tag in ('latin', 'ea', 'cs'):
                        face = props.find('{*}' + tag)
                        if face is not None and face.get('typeface'):
                            families.add(face.get('typeface'))
    return {'textboxes': count, 'fonts': sorted(families)}
