"""Editable DrawingML text over the compositor's exact repaired background.

Only user-authored math stays outlined. Text is emitted as real runs, never as
invisible text under duplicate visible outlines. Fonts are referenced by name.
"""
from functools import lru_cache
from html import escape
import math

import numpy as np
from PIL import Image

from pptx.dml.color import RGBColor
from pptx.enum.text import MSO_AUTO_SIZE, MSO_ANCHOR, PP_ALIGN
from pptx.oxml.xmlchemy import OxmlElement

from .colors import region_layout
from .inline_math import region_has_inline_math
from .ppt_vectors import add_vector_page
from .rich_text import FIELDS, has_styles
from .typography import _tt, font_catalog, render_mask, supports, svg_document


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
                or not supports(candidate, text)):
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
        part_region = dict(region, text=text, original_text=text, text_format='plain')
        for prefix in ('style', 'color'):
            if region.get(prefix + '_text') != region['text']:
                continue
            part_region[prefix + '_text'] = text
            part_region[prefix + '_runs'] = [dict(run, start=max(run['start'], start)-start,
                                                  end=min(run['end'], end)-start)
                                           for run in region.get(prefix + '_runs', [])
                                           if run['start'] < end and run['end'] > start]
        part = region_layout(part_region)
        result.append(dict(start=start, end=end, kind='text', layout=part,
                           x=first['x']-first['layout']['left']+part['left'],
                           y=layout['baseline']-part['baseline']))
    return result


def _textbox(slide, region, layout, piece, styles, left, top, scale):
    start, end = piece['start'], piece['end']
    text = region['text'][start:end]
    if not text.strip():
        return
    part = piece['layout']
    chosen = styles[start:end]
    ascent = max(font_info(s['font_id'])['ascent'] * s['font_size'] for s in chosen)
    descent = max(font_info(s['font_id'])['descent'] * s['font_size'] for s in chosen)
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
    index = 0
    while index < len(text):
        stop = index + 1
        while stop < len(text) and chosen[stop] == chosen[index]:
            stop += 1
        style = chosen[index]
        font_id = editable_weight(style['font_id'], text[index:stop], style['font_size'], style['stroke_width'])
        face = font_info(font_id)
        run = paragraph.add_run()
        run.text = text[index:stop]
        font = run.font
        font.name = face['family']
        font.size = max(1, round(style['font_size'] * scale))
        font.bold, font.italic = face['bold'], face['italic']
        font.color.rgb = RGBColor.from_string(style['color'].lstrip('#'))
        props = run._r.get_or_add_rPr()
        props.set('spc', str(round(style['letter_spacing'] * scale / 127)))
        props.set('kern', '0')
        props.set('lang', 'zh-CN')
        props.set('altLang', 'en-US')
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
        index = stop


def add_editable_page(slide, svg, page, left, top, width, height):
    regions = {r['id']: r for r in page['regions']}
    scale = width / page['width']

    def write_region(node):
        region = regions[node.get('data-region-id')]
        if region.get('kind') == 'formula':
            return False  # Unopened legacy projects still use their vector math.
        layout = region_layout(region)
        styles = character_styles(region)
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
