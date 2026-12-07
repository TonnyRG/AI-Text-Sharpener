"""Editable export: true text, rich runs, math, paint order and Office rendering."""
import io
import shutil
import subprocess
import zipfile
from copy import deepcopy

import numpy as np
import pytest
from PIL import Image
from pptx import Presentation

from ai_text_sharpener import formula
from ai_text_sharpener.ppt_text import font_info
from ai_text_sharpener.studio_project import StudioStore, export_pages
from ai_text_sharpener.typography import candidate_fonts, outline_layout


def region(text='Editable 100%', **patch):
    r = dict(id='text', kind='text', text=text, original_text=text,
             bbox=[40, 40, 500, 80], x=40, y=40,
             font_id=candidate_fonts(text, 1)[0], font_size=36,
             letter_spacing=0, stroke_width=0, color='#123456',
             enabled=True, erase_mode='none', fit_status='edited')
    r.update(patch)
    return r


def project_at(root, regions):
    store = StudioStore(root)
    project = store.create('editable test')
    store.add_images(project, [('first', Image.new('RGB', (800, 450), 'white')),
                               ('second', Image.new('RGB', (400, 400), '#eeeeee'))])
    project['pages'][0]['regions'] = regions
    project['pages'][1]['regions'] = [region('Second page')]
    store.save(project)
    return store, project


def textboxes(slide):
    return [s for s in slide.shapes if s.element.xpath('./p:txBody')]


def test_plain_text_is_one_editable_box_with_rich_runs_and_no_duplicate_outlines(tmp_path):
    r = region('Hello world', rotation=-20)
    r.update(style_text=r['text'], style_runs=[dict(start=6, end=11, font_size=48, letter_spacing=2, stroke_width=.5)],
             color_mode='multi', color_text=r['text'], color_runs=[dict(start=0, end=5, color='#ff0000')])
    store, p = project_at(tmp_path, [r])
    file = export_pages(store.directory(p['id']), p, text_mode='editable')
    deck = Presentation(file)
    boxes = textboxes(deck.slides[0])
    assert len(boxes) == 1 and boxes[0].text == r['text']
    box = boxes[0]
    assert box.rotation == 340
    assert box.text_frame.word_wrap is False
    assert box.text_frame.margin_left == box.text_frame.margin_top == 0
    runs = box.text_frame.paragraphs[0].runs
    assert [run.text for run in runs] == ['Hello', ' ', 'world']
    assert str(runs[0].font.color.rgb) == 'FF0000'
    assert runs[-1].font.size > runs[0].font.size
    assert runs[-1]._r.xpath('./a:rPr/@spc') == [str(round(2 * deck.slide_width / 800 / 127))]
    assert runs[-1]._r.xpath('./a:rPr/a:ln/@w')
    assert runs[0]._r.xpath('./a:rPr/a:ea/@typeface') == [font_info(r['font_id'])['family']]
    assert not box.element.getparent().xpath('.//a:custGeom')
    assert len({s.shape_id for s in deck.slides[0].shapes}) == len(deck.slides[0].shapes)
    # A downstream editor can replace characters without invoking Studio.
    runs[0].text = 'Edited'
    deck.save(tmp_path/'changed.pptx')
    assert textboxes(Presentation(tmp_path/'changed.pptx').slides[0])[0].text == 'Edited world'
    assert not deck.slides[0].has_notes_slide


def test_mixed_text_remains_editable_around_vector_math(tmp_path, monkeypatch):
    def math_layout(latex, size, stroke=0):
        return dict(body='<path d="M0 0H25V20H0Z"/>', width=25, height=20,
                    baseline=16, left=0, advance=27)
    monkeypatch.setattr(formula, 'formula_layout', math_layout)
    outline_layout.cache_clear()
    try:
        r = region(r'Before \[x^2\] after', text_format='inline_math', rotation=15)
        r.update(style_text=r['text'],style_runs=[dict(start=0,end=6,font_size=42)],
                 color_mode='multi',color_text=r['text'],color_runs=[dict(start=7,end=14,color='#aa0011')])
        store, p = project_at(tmp_path, [r])
        d = Presentation(export_pages(store.directory(p['id']),p,text_mode='editable'))
        slide = d.slides[0]
        assert ''.join(s.text for s in textboxes(slide)) == 'Before  after'
        shapes = [s for s in slide.shapes if s.element.xpath('.//a:custGeom')]
        assert len(shapes) == 1
        assert shapes[0].element.xpath('.//a:srgbClr/@val') == ['AA0011']
        assert len({s.shape_id for s in slide.shapes}) == len(slide.shapes)
    finally:
        outline_layout.cache_clear()


def test_paint_order_and_failed_fits_use_compositor_decisions(tmp_path):
    good = region()
    failed = region('bad fit', id='failed', score=0, fit_status='review', y=140)
    preserved = region('original only', id='preserved', enabled=False, preserve_original=True, bbox=[40,40,30,30])
    store, p = project_at(tmp_path, [good, failed, preserved])
    d = Presentation(export_pages(store.directory(p['id']),p,text_mode='editable'))
    slide = d.slides[0]
    assert [s.text for s in textboxes(slide)] == [good['text']]
    assert not slide.shapes[0].has_text_frame and slide.shapes[1].has_text_frame
    assert not slide.shapes[-1].has_text_frame
    with zipfile.ZipFile(store.directory(p['id'])/'export.pptx') as package:
        images = [Image.open(io.BytesIO(package.read(n))) for n in package.namelist() if n.startswith('ppt/media/')]
        assert (800,450) in [i.size for i in images] and (30,30) in [i.size for i in images]


def test_modes_and_page_scope_are_independent(tmp_path):
    store,p = project_at(tmp_path,[region()])
    directory = store.directory(p['id'])
    for scope, count in [('current',1),('all',2)]:
        for mode in ['editable','outlines']:
            path=export_pages(directory,p,scope=scope,page_id=p['pages'][1]['id'],text_mode=mode)
            d=Presentation(path)
            assert len(d.slides)==count
            assert bool(textboxes(d.slides[-1])) == (mode=='editable')
            if mode=='editable':assert textboxes(d.slides[-1])[0].text=='Second page'
    with pytest.raises(ValueError,match='文字方式'):
        export_pages(directory,p,text_mode='invalid')


@pytest.mark.skipif(not all(shutil.which(x) for x in ['libreoffice','pdftoppm','pdftotext']), reason='Office renderer required')
def test_libreoffice_text_is_selectable_and_keeps_ink_near_outline_positions(tmp_path):
    r=region('Editable 6,738 100%',font_size=40)
    cjk=region('中文可编辑文字',id='cjk',y=170)
    r.update(style_text=r['text'], style_runs=[dict(start=9,end=14,font_size=48)])
    store,p=project_at(tmp_path/'data',[r,cjk])
    p['pages']=p['pages'][:1]
    directory=store.directory(p['id'])
    for mode in ['editable','outlines']:
        path=export_pages(directory,deepcopy(p),text_mode=mode)
        target=tmp_path/(mode+'.pptx');target.write_bytes(path.read_bytes())
        result=subprocess.run(['libreoffice','-env:UserInstallation='+(tmp_path/'profile').as_uri(),
                               '--headless','--convert-to','pdf','--outdir',str(tmp_path),str(target)],
                              capture_output=True,timeout=60)
        assert result.returncode==0 and target.with_suffix('.pdf').exists(),result.stderr
        subprocess.run(['pdftoppm','-scale-to-x','1600','-scale-to-y','900','-png','-singlefile',
                        str(target.with_suffix('.pdf')),str(tmp_path/mode)],check=True,capture_output=True,timeout=30)
    text=subprocess.check_output(['pdftotext',str(tmp_path/'editable.pdf'),'-'],text=True)
    assert 'Editable 6,738 100%' in text and '中文可编辑文字' in text
    actual=np.asarray(Image.open(tmp_path/'editable.png').convert('RGB'))
    expected=np.asarray(Image.open(tmp_path/'outlines.png').convert('RGB'))
    for y0,y1 in [(0,260),(280,550)]:
        bounds=[]
        for a in [actual,expected]:
            yy,xx=np.where(a[y0:y1].min(axis=2)<160)
            assert len(xx)>1000
            bounds.append(np.array([xx.min(),yy.min(),xx.max(),yy.max()]))
        # Native font engines have different line metrics/hinting; tolerate a
        # few source pixels, but catch missing text, wrapping or wrong scaling.
        assert np.max(np.abs(bounds[0]-bounds[1]))<=12, bounds
