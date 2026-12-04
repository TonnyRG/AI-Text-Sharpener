"""Verify exported pages contain source backgrounds and native vector geometry."""
import base64
import posixpath
from lxml import etree


def assert_vector_page(package, number, svg):
    if isinstance(svg, str):
        svg = svg.encode()
    source = etree.fromstring(svg)
    slide = etree.fromstring(package.read(f'ppt/slides/slide{number}.xml'))
    assert not slide.xpath('//*[local-name()="svgBlip" or local-name()="AlternateContent"]')
    paths = slide.xpath('//*[local-name()="custGeom"]/*[local-name()="pathLst"]/*')
    assert len(paths) == len(source.xpath('//*[local-name()="path" or local-name()="rect"]'))
    assert all(len(path) for path in paths)
    relations = etree.fromstring(package.read(f'ppt/slides/_rels/slide{number}.xml.rels'))
    images = {r.get('Id'): posixpath.normpath('ppt/slides/' + r.get('Target'))
              for r in relations if r.get('Type').endswith('/image')}
    pictures = slide.xpath('//*[local-name()="pic"]//*[local-name()="blip"]')
    originals = source.xpath('//*[local-name()="image"]')
    assert len(pictures) == len(originals)
    for picture, original in zip(pictures, originals):
        rid = picture.get('{http://schemas.openxmlformats.org/officeDocument/2006/relationships}embed')
        data = original.get('{http://www.w3.org/1999/xlink}href').split(',', 1)[1]
        assert package.read(images[rid]) == base64.b64decode(data)
    return slide
