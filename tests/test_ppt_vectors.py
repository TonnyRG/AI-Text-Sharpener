"""Native PPT contours must survive a real LibreOffice render at high zoom."""
import base64
import io
import shutil
import subprocess

import numpy as np
import pytest
import resvg_py
from lxml import etree
from PIL import Image
from pptx import Presentation
from pptx.util import Inches

from ai_text_sharpener.ppt_vectors import add_vector_page
from ai_text_sharpener.typography import svg_document


def embedded_image(color, x, y, w, h):
    data = io.BytesIO()
    Image.new('RGB', (w, h), color).save(data, format='PNG')
    return (f'<image x="{x}" y="{y}" width="{w}" height="{h}" '
            f'xlink:href="data:image/png;base64,{base64.b64encode(data.getvalue()).decode()}"/>')


def drawing():
    # Font-like curves with a hole, reflected math geometry and a fraction bar.
    # The last image covers part of a glyph, as protected source regions do.
    return svg_document(320, 180,
        embedded_image('#f5f5f5', 0, 0, 320, 180) + '''
        <g transform="translate(20 25) rotate(18 40 30)" color="#123456">
          <path fill="currentColor" stroke="currentColor" stroke-width="0.4"
            d="M0 0 C80 -20 80 80 0 60 Z M12 12 L12 48 Q55 50 55 30 Q55 10 12 12 Z"/>
          <path fill="#bb2200" transform="translate(80 0) scale(0.6 0.6)"
            d="M0 0 H40 V20 H20 V40 H40 V60 H0 Z"/>
        </g>
        <g transform="translate(210 95) scale(.04 -.04)" fill="#2255aa">
          <path d="M0 300 L600 900 L1200 300 L1000 300 L600 700 L200 300 Z"/>
          <rect x="0" y="0" width="1200" height="40"/>
          <path d="M0 -300 Q600 -1200 1200 -300 L1000 -300 Q600 -800 200 -300 Z"/>
        </g>''' + embedded_image('#ffeeaa', 45, 55, 20, 15))


def test_geometry_keeps_transforms_colors_strokes_and_paint_order():
    deck = Presentation()
    slide = deck.slides.add_slide(deck.slide_layouts[6])
    svg = svg_document(200, 100, '''<g transform="translate(10 20) rotate(90)">
      <path d="M0 0 L4 0 L4 3 Z" fill="#123456" stroke="#abc" stroke-width=".5"/>
      <rect x="1" y="2" width="3" height="4" fill="black"/>
    </g>''')
    add_vector_page(slide, svg, {'width': 200, 'height': 100}, 50, 60, 200000, 100000)
    first = slide.shapes[0].element
    assert first.xpath('.//a:path/a:moveTo/a:pt/@x') == ['10000']
    assert first.xpath('.//a:path/a:moveTo/a:pt/@y') == ['20000']
    assert first.xpath('.//a:path/a:lnTo/a:pt/@x') == ['10000', '7000', '10000']
    assert first.xpath('.//a:path/a:lnTo/a:pt/@y') == ['24000', '24000', '20000']
    assert first.xpath('.//a:xfrm/a:off/@x') == ['50']
    assert first.xpath('.//a:ln/@w') == ['500']
    assert first.xpath('.//a:srgbClr/@val') == ['123456', 'AABBCC']
    assert slide.shapes[1].element.xpath('.//a:srgbClr/@val') == ['000000']
    assert slide.shapes[0].shape_id != slide.shapes[1].shape_id


@pytest.mark.skipif(not all(shutil.which(x) for x in ('libreoffice', 'pdftoppm', 'pdftocairo')),
                    reason='LibreOffice and Poppler are required')
def test_libreoffice_high_zoom_matches_curves_holes_rotation_and_formula_bars(tmp_path):
    svg = drawing()
    deck = Presentation()
    deck.slide_width, deck.slide_height = Inches(13.333), Inches(7.5)
    slide = deck.slides.add_slide(deck.slide_layouts[6])
    add_vector_page(slide, svg, {'width': 320, 'height': 180}, 0, 0,
                    deck.slide_width, deck.slide_height)
    path = tmp_path / 'native.pptx'
    deck.save(path)
    result = subprocess.run(['libreoffice', '-env:UserInstallation=' + (tmp_path/'profile').as_uri(),
                             '--headless', '--convert-to', 'pdf', '--outdir', str(tmp_path), str(path)],
                            capture_output=True, timeout=60)
    pdf = path.with_suffix('.pdf')
    assert result.returncode == 0 and pdf.exists(), result.stderr
    # 8x source resolution: a flattened 320px preview cannot pass this comparison.
    subprocess.run(['pdftoppm', '-scale-to-x', '2560', '-scale-to-y', '1440', '-png', '-singlefile',
                    str(pdf), str(tmp_path/'actual')], check=True, capture_output=True, timeout=30)
    root = etree.fromstring(svg.encode())
    root.set('width', '2560'); root.set('height', '1440')
    expected = np.asarray(Image.open(io.BytesIO(resvg_py.svg_to_bytes(
        svg_string=etree.tostring(root).decode()))).convert('RGB'))
    actual = np.asarray(Image.open(tmp_path/'actual.png').convert('RGB'))
    assert np.abs(actual.astype(float)-expected).mean() < 1.5
    # Count only text pixels so a large matching background cannot hide lost ink.
    mask = expected.min(axis=2) < 150
    assert np.abs(actual.astype(float)-expected)[mask].mean() < 6
    subprocess.run(['pdftocairo', '-svg', str(pdf), str(tmp_path/'from-pdf.svg')],
                   check=True, capture_output=True, timeout=30)
    rendered = etree.parse(str(tmp_path/'from-pdf.svg'))
    assert len(rendered.xpath('//*[local-name()="path"]')) >= 5
    # Only the original 320x180 background and the protected 20x15 crop are bitmaps.
    sizes = {(int(n.get('width')), int(n.get('height')))
             for n in rendered.xpath('//*[local-name()="image"]')}
    assert sizes == {(320, 180), (20, 15)}


def test_unknown_svg_elements_fail_instead_of_silently_losing_content():
    deck = Presentation()
    slide = deck.slides.add_slide(deck.slide_layouts[6])
    with pytest.raises(ValueError, match='不支持的矢量元素'):
        add_vector_page(slide, svg_document(100, 100, '<text>unconverted</text>'),
                        {'width': 100, 'height': 100}, 0, 0, 10000, 10000)
