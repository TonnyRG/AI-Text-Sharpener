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
from ai_text_sharpener.colors import region_layout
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


@pytest.mark.parametrize('text, slots', [('One two three', [4, 8]), ('中文排版', [1, 2, 3]), ('中文，排版', [1, 3, 4])])
def test_justified_gaps_survive_save_and_editable_export(tmp_path, text, slots):
    r = region(text, letter_spacing=1, style_text=text, style_runs=[dict(start=0, end=1, font_size=40)],
               color_mode='multi', color_text=text, color_runs=[dict(start=0, end=1, color='#ff0000')])
    plain = region_layout(r)
    r['justify_width'] = plain['width'] + 12.5 * len(slots)
    store, project = project_at(tmp_path, [r])
    reopened = store.load(project['id'], editable=True)
    saved = reopened['pages'][0]['regions'][0]
    layout = region_layout(saved)
    assert layout['width'] == pytest.approx(r['justify_width'])
    assert layout['height'] == plain['height']
    assert list(layout['justify_gaps']) == slots
    assert saved == r
    for new, old in zip(layout['glyphs'], plain['glyphs']):
        assert new['box'][1:] == pytest.approx(old['box'][1:])
        assert new['box'][0] - old['box'][0] == pytest.approx(12.5 * sum(i <= new['start'] for i in slots))
    deck = Presentation(export_pages(store.directory(project['id']), reopened, text_mode='editable'))
    box, = textboxes(deck.slides[0])
    assert box.text == text
    runs = box.text_frame.paragraphs[0].runs
    spacing = [int(run._r.xpath('./a:rPr/@spc')[0]) for run in runs for char in run.text]
    assert spacing == [round((13.5 if i+1 in slots else 1) * deck.slide_width / 800 / 127) for i in range(len(text))]
    assert str(runs[0].font.color.rgb) == 'FF0000'


@pytest.mark.parametrize('text', ['single', '字', '100%', 'EC50'])
def test_justify_does_not_stretch_a_single_word(text):
    r = region(text)
    assert region_layout(dict(r, justify_width=500)) == region_layout(r)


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


def test_thickening_matches_real_weight_without_changing_family_slant_or_width(monkeypatch):
    from ai_text_sharpener import ppt_text
    catalog={name:dict(family='family' if name!='other' else 'different')
             for name in ['base','medium','bold','other','italic','condensed','missing']}
    density={'base':.2,'medium':.4,'bold':.8,'other':.4,'italic':.4,'condensed':.4,'missing':.4}
    monkeypatch.setattr(ppt_text,'font_catalog',lambda:catalog)
    monkeypatch.setattr(ppt_text,'font_info',lambda fid:dict(italic=fid=='italic',width_class=3 if fid=='condensed' else 5))
    monkeypatch.setattr(ppt_text,'supports',lambda fid,text:fid!='missing')
    monkeypatch.setattr(ppt_text,'render_mask',lambda fid,text,size,spacing=0,stroke=0:
                        (np.full((10,20),.4 if stroke else density[fid],dtype=np.float32),dict(width=20,height=10)))
    ppt_text.editable_weight.cache_clear()
    try:
        assert ppt_text.editable_weight('base','研究细胞',35,1)=='medium'
        assert ppt_text.editable_weight('base','ABC 123',35,1)=='medium'
        assert ppt_text.editable_weight('base','研究细胞',35,0)=='base'
        assert ppt_text.editable_weight('base',' ',35,1)=='base'
        catalog.pop('medium')
        ppt_text.editable_weight.cache_clear()
        assert ppt_text.editable_weight('base','研究细胞',35,1)=='base'
    finally:ppt_text.editable_weight.cache_clear()


def test_export_real_weight_does_not_double_outline_or_mutate_workspace(tmp_path, monkeypatch):
    from ai_text_sharpener import ppt_text
    from ai_text_sharpener.typography import font_catalog, supports
    r=region('Weight test',stroke_width=1)
    other=next((fid for fid in font_catalog() if fid!=r['font_id'] and supports(fid,r['text'])),None)
    if other is None:pytest.skip('Second font required')
    monkeypatch.setattr(ppt_text,'editable_weight',lambda *args:other)
    store,p=project_at(tmp_path,[r]);before=deepcopy(p)
    d=Presentation(export_pages(store.directory(p['id']),p,text_mode='editable'))
    run=textboxes(d.slides[0])[0].text_frame.paragraphs[0].runs[0]
    assert run.font.name==font_info(other)['family']
    assert not run._r.xpath('./a:rPr/a:ln')
    for key,value in before['pages'][0]['regions'][0].items():
        assert p['pages'][0]['regions'][0][key]==value
    assert store.load(p['id'])['pages'][0]['regions']==before['pages'][0]['regions']


@pytest.mark.skipif(not all(shutil.which(x) for x in ['libreoffice','pdftoppm']), reason='Office renderer required')
def test_libreoffice_thickened_text_uses_real_weight_and_recovers_ink(tmp_path):
    from ai_text_sharpener import ppt_text
    from ai_text_sharpener.typography import font_catalog
    c=font_catalog()
    source=next((fid for fid,f in c.items() if f['family']=='Source Han Sans CN' and f['style']=='Normal'),None)
    if source is None:pytest.skip('Source Han Sans CN weight family required')
    r=region('研究细胞信号 ABC 123',font_id=source,font_size=35,stroke_width=1,color='#000000')
    store,p=project_at(tmp_path/'data',[r]);p['pages']=p['pages'][:1];directory=store.directory(p['id'])
    selected=ppt_text.editable_weight(source,r['text'],35,1)
    assert c[selected]['family']==c[source]['family'] and selected!=source
    areas={}
    for mode in ['outlines','editable','old']:
        with pytest.MonkeyPatch.context() as patch:
            if mode=='old':patch.setattr(ppt_text,'editable_weight',lambda fid,*args:fid)
            output=export_pages(directory,deepcopy(p),text_mode='outlines' if mode=='outlines' else 'editable')
        target=tmp_path/(mode+'.pptx');target.write_bytes(output.read_bytes())
        result=subprocess.run(['libreoffice','-env:UserInstallation='+(tmp_path/'profile').as_uri(),
                               '--headless','--convert-to','pdf','--outdir',str(tmp_path),str(target)],
                              capture_output=True,timeout=60)
        assert result.returncode==0 and target.with_suffix('.pdf').exists(),result.stderr
        subprocess.run(['pdftoppm','-scale-to-x','1600','-scale-to-y','900','-png','-singlefile',
                        str(target.with_suffix('.pdf')),str(tmp_path/mode)],check=True,capture_output=True,timeout=30)
        a=np.asarray(Image.open(tmp_path/(mode+'.png')).convert('L'),dtype=float)
        areas[mode]=float((1-a/255).sum())
    previous=abs(areas['old']/areas['outlines']-1)
    improved=abs(areas['editable']/areas['outlines']-1)
    assert previous>.15 and improved<.15 and improved<previous/2,areas


@pytest.mark.parametrize('label,plain,baseline',[(r'\mathrm {EC}_{50}','EC50',-25000),(r'\mathrm{IC}_5','IC5',-25000),(r'\mathrm{cm}^{2}','cm2',30000)])
def test_inline_roman_scripts_flow_in_one_editable_box(tmp_path,monkeypatch,label,plain,baseline):
    from ai_text_sharpener.ppt_text import native_inline_label,character_styles
    monkeypatch.setattr(formula,'formula_layout',lambda *args:dict(body='<path d="M0 0H25V20H0Z"/>',width=25,height=20,baseline=16,left=0,advance=27))
    outline_layout.cache_clear()
    try:
        text='Before \\['+label+'\\] after'
        r=region(text,text_format='inline_math',rotation=15)
        r.update(style_text=text,style_runs=[dict(start=7,end=len(text)-6,font_size=44)],
                 color_mode='multi',color_text=text,color_runs=[dict(start=7,end=len(text)-6,color='#ff0000')])
        store,p=project_at(tmp_path,[r]);d=Presentation(export_pages(store.directory(p['id']),p,text_mode='editable'))
        boxes=textboxes(d.slides[0]);assert len(boxes)==1
        assert boxes[0].text=='Before '+plain+' after' and boxes[0].rotation==15
        scripts=[run for run in boxes[0].text_frame.paragraphs[0].runs if run._r.xpath('./a:rPr/@baseline')]
        assert len(scripts)==1 and scripts[0]._r.xpath('./a:rPr/@baseline')==[str(baseline)]
        assert str(scripts[0].font.color.rgb)=='FF0000'
        assert not d.slides[0]._element.xpath('.//a:custGeom')
        for run in boxes[0].text_frame.paragraphs[0].runs:
            if plain.rstrip('0123456789') in run.text:
                assert run.font.size==scripts[0].font.size  # Office shrinks scripts itself.
    finally:outline_layout.cache_clear()


@pytest.mark.parametrize('text,authored',[(r'\[\mathrm{EC}_{50}\]',True),
    (r'Before \[\frac{a}{b}\] after',True),(r'Before \[\mathrm{EC}_{50}^{2}\] after',True),
    (r'Before \[\mathrm{EC}_{50}\] after',False),
    (r'Before \[\mathrm{EC}_{50}\] and \[\sqrt{x}\]',True)])
def test_unsupported_or_standalone_math_keeps_vector_path(text,authored):
    from ai_text_sharpener.ppt_text import native_inline_label,character_styles
    r=region(text,text_format='inline_math' if authored else 'plain')
    assert native_inline_label(r,character_styles(r)) is None


@pytest.fixture
def inline_script_layout(monkeypatch):
    # Exercise Office's actual native-script layout independently of optional
    # TeX binaries. This vector placeholder is replaced by native runs at export.
    monkeypatch.setattr(formula, 'formula_layout', lambda *args: dict(
        body='<path d="M0 0H25V20H0Z"/>', width=25, height=20, baseline=16, left=0, advance=27))
    outline_layout.cache_clear()
    yield
    outline_layout.cache_clear()


def test_justified_inline_formula_keeps_its_shape_and_subscript(tmp_path, inline_script_layout):
    r = region(r'样品\[\mathrm{EC}_{50}\]浓度', text_format='inline_math')
    original = region_layout(r)
    r['justify_width'] = original['width'] + 40
    layout = region_layout(r)
    assert layout['width'] == pytest.approx(r['justify_width'])
    assert layout['segments'][1]['layout']['width'] == original['segments'][1]['layout']['width']
    assert len(layout['justify_gaps']) == 4
    store, project = project_at(tmp_path, [r])
    deck = Presentation(export_pages(store.directory(project['id']), project, text_mode='editable'))
    box, = textboxes(deck.slides[0])
    assert box.text == '样品EC50浓度'
    assert ''.join(run.text for run in box.text_frame.paragraphs[0].runs
                   if run._r.xpath('./a:rPr/@baseline') == ['-25000']) == '50'


@pytest.mark.skipif(not all(shutil.which(x) for x in ['libreoffice','pdftotext']), reason='Office renderer required')
def test_libreoffice_inline_subscript_has_no_overlap_with_neighbouring_text(tmp_path,inline_script_layout):
    from lxml import etree
    r=region(r'Before \[\mathrm{EC}_{50}\] after',text_format='inline_math')
    store,p=project_at(tmp_path/'data',[r]);p['pages']=p['pages'][:1]
    output=export_pages(store.directory(p['id']),p,text_mode='editable')
    target=tmp_path/'inline.pptx';target.write_bytes(output.read_bytes())
    result=subprocess.run(['libreoffice','-env:UserInstallation='+(tmp_path/'profile').as_uri(),
                           '--headless','--convert-to','pdf','--outdir',str(tmp_path),str(target)],capture_output=True,timeout=60)
    assert result.returncode==0 and target.with_suffix('.pdf').exists(),result.stderr
    xml=subprocess.check_output(['pdftotext','-bbox',str(target.with_suffix('.pdf')),'-'])
    words={''.join(w.itertext()):w.attrib for w in etree.fromstring(xml).xpath('//*[local-name()="word"]')}
    assert {'Before','EC','50','after'}<=words.keys(),words
    for left,right in [('Before','EC'),('EC','50'),('50','after')]:
        assert float(words[left]['xMax'])<=float(words[right]['xMin'])+1,words
    normal=words['EC'];sub=words['50']
    assert float(sub['yMin'])>float(normal['yMin'])
    ratio=(float(sub['yMax'])-float(sub['yMin']))/(float(normal['yMax'])-float(normal['yMin']))
    assert .5<ratio<.8,ratio


def test_replacement_face_spacing_offsets_advance_drift(monkeypatch):
    from ai_text_sharpener import ppt_text
    monkeypatch.setattr(ppt_text, 'editable_weight', lambda *args: 'heavy')
    def measure(fid, text, *args):
        return dict(cluster_count=len(text), advance=90 if fid == 'regular' else 94)
    monkeypatch.setattr(ppt_text, '_text_layout', measure)
    style = dict(font_id='regular', font_size=40, letter_spacing=2, stroke_width=1)
    value, _, fid, spacing = next(ppt_text._office_runs('ABCDE', [style]*5))
    assert (value, fid) == ('ABCDE', 'heavy')
    assert spacing == 1 and style['letter_spacing'] == 2


def test_office_font_readback_and_explicit_run_sizes(tmp_path):
    from ai_text_sharpener.ppt_text import editable_summary
    r = region('editable', font_size=37)
    store, project = project_at(tmp_path, [r])
    project['pages'] = project['pages'][:1]
    output = export_pages(store.directory(project['id']), project, text_mode='editable')
    doc = Presentation(output)
    assert editable_summary(output) == dict(textboxes=1, fonts=[font_info(r['font_id'])['family']])
    box = textboxes(doc.slides[0])[0]
    assert box.element.xpath('.//a:buNone')
    assert box.element.xpath('.//a:rPr/@sz') == [str(round(37*doc.slide_width/800/127))]
