from pptx_assertions import assert_vector_page
import io
import zipfile
import numpy as np
import pytest
from PIL import Image
from pptx import Presentation
from ai_text_sharpener.studio_project import StudioStore, image_inputs, export_vector_pptx
from ai_text_sharpener.retouch import retouch_background, validate_strokes


def test_brush_cleans_only_painted_background():
    image = np.full((120,180,3),240,np.uint8)
    image[45:55,45:55]=90
    image[80:90,120:140]=20
    strokes=[{'radius':12,'points':[[50,50],[53,50]]}]
    out=retouch_background(image,strokes)
    assert out[50,50].min()>230
    assert np.array_equal(out[80:90,120:140],image[80:90,120:140])
    assert np.array_equal(retouch_background(image,[]),image)
    with pytest.raises(ValueError):validate_strokes([{'radius':float('nan'),'points':[[4,4]]}],180,120)


@pytest.mark.parametrize('text_mode', ['outlines', 'editable'])
def test_original_notes_xml_and_links_survive_and_empty_stays_empty(tmp_path, text_mode):
    source=Presentation()
    image=io.BytesIO();Image.new('RGB',(800,600),'white').save(image,format='PNG')
    for i in range(2):
        slide=source.slides.add_slide(source.slide_layouts[6]);image.seek(0)
        slide.shapes.add_picture(image,0,0,width=source.slide_width,height=source.slide_height)
        if i==0:
            frame=slide.notes_slide.notes_text_frame
            frame.text='原始备注\n第二行'
            run=frame.paragraphs[0].add_run();run.text='链接';run.font.bold=True
            run.hyperlink.address='https://example.com/'
    stream=io.BytesIO();source.save(stream)
    store=StudioStore(tmp_path);project=store.create('test')
    store.add_images(project,image_inputs(stream.getvalue(),'source.pptx'))
    project=store.load(project['id'])
    out=export_vector_pptx(store.directory(project['id']),project,text_mode=text_mode)
    with zipfile.ZipFile(out) as z,zipfile.ZipFile(stream) as original:
        assert z.read('ppt/preserved_notes/0/ppt/notesSlides/notesSlide1.xml')==original.read('ppt/notesSlides/notesSlide1.xml')
    result=Presentation(out)
    assert result.slides[0].notes_slide.notes_text_frame.paragraphs[0].runs[-1].hyperlink.address=='https://example.com/'
    assert not result.slides[1].has_notes_slide
    project['pages']=project['pages'][1:]
    result=Presentation(export_vector_pptx(store.directory(project['id']),project,text_mode=text_mode))
    assert not result.slides[0].has_notes_slide


def test_brush_preview_persists_and_matches_export(tmp_path):
    from ai_text_sharpener.studio_project import render_page
    image=np.full((120,180,3),240,np.uint8);image[45:55,45:55]=90
    store=StudioStore(tmp_path);project=store.create('brush')
    store.add_images(project,[('page',Image.fromarray(image))])
    page=project['pages'][0]
    page['retouch_strokes']=[{'radius':12,'points':[[50,50]]}]
    store.save(project);project=store.load(project['id']);page=project['pages'][0]
    directory=store.directory(project['id']);svg,png=render_page(directory,page)
    assert np.asarray(Image.open(io.BytesIO(png)))[50,50,:3].min()>230
    output=export_vector_pptx(directory,project)
    with zipfile.ZipFile(output) as package:
        assert_vector_page(package, 1, svg)
    page['retouch_strokes']=[]
    _,png=render_page(directory,page)
    assert np.array_equal(np.asarray(Image.open(io.BytesIO(png)).convert('RGB')),image)
