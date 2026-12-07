"""Convert Studio-generated SVG glyph geometry to native DrawingML shapes.

This deliberately handles our own compositor's image/group/path/rect output,
not arbitrary imported SVG. Unsupported elements fail instead of disappearing.
"""
import base64
import io
import math
import re

from fontTools.misc.transform import Identity, Transform
from fontTools.pens.basePen import BasePen
from fontTools.pens.transformPen import TransformPen
from fontTools.svgLib.path import parse_path
from lxml import etree
from PIL import ImageColor
from pptx.oxml.xmlchemy import OxmlElement


# A thousandth of a source pixel avoids rounding away small formula details.
UNITS = 1000


def _element(tag, parent=None, **attrs):
    node = OxmlElement(tag)
    for key, value in attrs.items():
        node.set(key, str(value))
    if parent is not None:
        parent.append(node)
    return node


def _transform(value):
    result = Identity
    for name, args in re.findall(r'(\w+)\s*\(([^)]*)\)', value or ''):
        values = [float(x) for x in re.findall(
            r'[-+]?(?:\d*\.\d+|\d+\.?\d*)(?:[eE][-+]?\d+)?', args)]
        if name == 'translate':
            step = Identity.translate(values[0], values[1] if len(values) > 1 else 0)
        elif name == 'scale':
            step = Identity.scale(values[0], values[1] if len(values) > 1 else values[0])
        elif name == 'rotate':
            x, y = values[1:] if len(values) == 3 else (0, 0)
            step = Identity.translate(x, y).rotate(math.radians(values[0])).translate(-x, -y)
        elif name == 'matrix':
            step = Transform(*values)
        else:
            raise ValueError('不支持的矢量变换：' + name)
        result = result.transform(step)
    return result


class _PathPen(BasePen):
    def __init__(self, node):
        super().__init__(None)
        self.node = node

    def command(self, name, *points):
        command = _element('a:' + name, self.node)
        for x, y in points:
            _element('a:pt', command, x=round(x * UNITS), y=round(y * UNITS))

    def _moveTo(self, point):
        self.command('moveTo', point)

    def _lineTo(self, point):
        self.command('lnTo', point)

    def _curveToOne(self, a, b, c):
        self.command('cubicBezTo', a, b, c)

    def _qCurveToOne(self, a, b):
        self.command('quadBezTo', a, b)

    def _closePath(self):
        self.command('close')

    def _endPath(self):
        pass


def add_vector_page(slide, svg, page, left, top, width, height, *, region_writer=None):
    """Append repaired background, glyphs and protected images in paint order.

    Coordinates are baked into native curves, including nested font transforms
    and rotation about a region's centre. No full-page preview image covers the
    glyphs, and no Office-specific SVG extension is needed to display them.
    """
    sx, sy = width / page['width'], height / page['height']
    root = etree.fromstring(svg.encode())
    next_id = slide.shapes._next_shape_id

    def walk(node, matrix, paint):
        nonlocal next_id
        if region_writer and node.get('data-region-id') and region_writer(node):
            next_id = slide.shapes._next_shape_id
            return
        matrix = matrix.transform(_transform(node.get('transform')))
        paint = dict(paint)
        for key in ('fill', 'stroke', 'stroke-width', 'color'):
            if key in node.attrib:
                paint[key] = node.get(key)
        tag = etree.QName(node).localname
        if tag == 'image':
            href = node.get('{http://www.w3.org/1999/xlink}href', '')
            if not href.startswith('data:image/png;base64,') or matrix != Identity:
                raise ValueError('矢量导出背景必须为未变换的 PNG。')
            picture = slide.shapes.add_picture(
                io.BytesIO(base64.b64decode(href.split(',', 1)[1])),
                round(left + float(node.get('x', 0)) * sx),
                round(top + float(node.get('y', 0)) * sy),
                round(float(node.get('width')) * sx),
                round(float(node.get('height')) * sy))
            next_id = picture.shape_id + 1
        elif tag in ('path', 'rect'):
            shape = _element('p:sp')
            nv = _element('p:nvSpPr', shape)
            _element('p:cNvPr', nv, id=next_id, name='Text outline')
            next_id += 1
            _element('p:cNvSpPr', nv)
            _element('p:nvPr', nv)
            props = _element('p:spPr', shape)
            xf = _element('a:xfrm', props)
            _element('a:off', xf, x=left, y=top)
            _element('a:ext', xf, cx=width, cy=height)
            geom = _element('a:custGeom', props)
            for name in ('avLst', 'gdLst', 'ahLst', 'cxnLst'):
                _element('a:' + name, geom)
            _element('a:rect', geom, l=0, t=0, r='r', b='b')
            paths = _element('a:pathLst', geom)
            path = _element('a:path', paths, w=round(page['width'] * UNITS),
                            h=round(page['height'] * UNITS))
            pen = TransformPen(_PathPen(path), matrix)
            if tag == 'path':
                parse_path(node.get('d', ''), pen)
            else:
                # MathJax uses rectangles for fraction bars and radicals.
                x, y = float(node.get('x', 0)), float(node.get('y', 0))
                w, h = float(node.get('width', 0)), float(node.get('height', 0))
                if node.get('rx') or node.get('ry'):
                    raise ValueError('不支持圆角公式矩形。')
                pen.moveTo((x, y))
                pen.lineTo((x + w, y))
                pen.lineTo((x + w, y + h))
                pen.lineTo((x, y + h))
                pen.closePath()
            for kind in ('fill', 'stroke'):
                color = paint.get(kind, 'none')
                if color == 'currentColor':
                    color = paint.get('color', '#000000')
                parent = props
                if kind == 'stroke':
                    # Studio glyph transforms use uniform scaling plus rotation
                    # or reflection; determinant magnitude gives stroke scaling.
                    factor = math.sqrt(abs(matrix.xx * matrix.yy - matrix.xy * matrix.yx))
                    line_width = float(paint.get('stroke-width', 1)) * factor * sx
                    parent = _element('a:ln', props, w=max(0, round(line_width)))
                if color == 'none':
                    _element('a:noFill', parent)
                else:
                    fill = _element('a:solidFill', parent)
                    rgb = ImageColor.getrgb(color)
                    _element('a:srgbClr', fill, val=''.join(f'{c:02X}' for c in rgb))
                if kind == 'stroke':
                    _element('a:round', parent)
            slide.shapes._spTree.insert_element_before(shape, 'p:extLst')
        elif tag not in ('svg', 'g'):
            raise ValueError('不支持的矢量元素：' + tag)
        for child in node:
            walk(child, matrix, paint)

    walk(root, Identity, {'fill': '#000000', 'stroke': 'none', 'color': '#000000'})
