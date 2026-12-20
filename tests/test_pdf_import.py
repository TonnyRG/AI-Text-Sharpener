import io
from copy import deepcopy

import pytest
from PIL import Image
from pptx import Presentation

from ai_text_sharpener import pdf_import, studio_project
from ai_text_sharpener.studio_project import StudioStore, image_inputs, export_vector_pptx


def pdf_data():
    buf = io.BytesIO()
    Image.new('RGB', (90, 160), 'red').save(buf, 'PDF', save_all=True, append_images=[
        Image.new('RGB', (160, 90), 'blue')])
    return buf.getvalue()


def test_pdf_order_dimensions_and_detached_images(tmp_path, monkeypatch):
    monkeypatch.setattr(studio_project, 'RENDER_LONG_SIDE', 320)
    pages = list(image_inputs(pdf_data(), '汇报.PDF'))
    assert [(name, im.size) for name, im in pages] == [('第 1 页', (180, 320)), ('第 2 页', (320, 180))]
    assert pages[0][1].getpixel((60, 60))[0] >= 250
    assert pages[1][1].getpixel((60, 60))[2] >= 250
    store = StudioStore(tmp_path)
    project = store.create('PDF')
    store.add_images(project, pages)
    deck = Presentation(export_vector_pptx(store.directory(project['id']), project))
    assert deck.slide_height > deck.slide_width
    assert len(deck.slides) == 2
    assert not any(s.has_notes_slide for s in deck.slides)


def test_pdf_limits_and_bad_file(monkeypatch):
    with pytest.raises(ValueError, match='PDF'):
        list(image_inputs(b'not a PDF', 'oops.pdf'))
    monkeypatch.setattr(pdf_import, 'MAX_PDF_PAGES', 1)
    with pytest.raises(ValueError, match='拆分'):
        list(image_inputs(pdf_data(), 'report.pdf'))


def test_selected_pdf_pages_for_windows_pptx_fallback(tmp_path):
    pdf = tmp_path / '转换.pdf'
    pdf.write_bytes(pdf_data())
    with pytest.raises(ValueError, match='页数不一致'):
        list(pdf_import.pdf_pages(pdf, 100, expected_count=3))
    pages = dict(pdf_import.pdf_pages(pdf, 320, selected=[2], expected_count=2))
    assert list(pages) == [2]
    assert pages[2].getpixel((60, 60))[2] >= 250


def test_failed_later_page_leaves_workspace_unchanged(tmp_path):
    store = StudioStore(tmp_path)
    project = store.create('work')
    store.add_images(project, [('first', Image.new('RGB', (60, 60)))])
    before = deepcopy(project)
    folder = store.directory(project['id'])
    files = set(folder.iterdir())

    def broken():
        yield 'ok', Image.new('RGB', (20, 20))
        raise ValueError('page 2')
    with pytest.raises(ValueError, match='page 2'):
        store.add_images(project, broken(), after_page_id=project['pages'][0]['id'])
    assert set(folder.iterdir()) == files
    assert project == before == store.load(project['id'])


@pytest.mark.parametrize('size', [(120, 1200), (1400, 50)])
def test_tall_and_wide_posters_stay_within_pptx_dimensions(size, tmp_path):
    from pptx.util import Inches
    store = StudioStore(tmp_path)
    project = store.create('Poster')
    store.add_images(project, [('poster', Image.new('RGB', size, 'white'))])
    deck = Presentation(export_vector_pptx(store.directory(project['id']), project))
    for side in (deck.slide_width, deck.slide_height):
        assert Inches(1) <= side <= Inches(56)
    assert deck.slide_width/deck.slide_height == pytest.approx(size[0]/size[1])
