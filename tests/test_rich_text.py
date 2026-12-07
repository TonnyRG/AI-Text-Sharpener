"""Local typography must survive edits, persistence, and native-vector export."""
import io
import zipfile
from copy import deepcopy

import numpy as np
import pytest
import resvg_py
from PIL import Image

from ai_text_sharpener import formula
from ai_text_sharpener.colors import region_layout
from ai_text_sharpener.rich_text import validate_styles
from ai_text_sharpener.studio_project import StudioStore, compose_page, export_pages
from ai_text_sharpener.typography import candidate_fonts, outline_layout, svg_document
from pptx_assertions import assert_vector_page


@pytest.fixture
def region():
    return dict(id='text', text='HHH', original_text='HHH', enabled=True, kind='text',
                font_id=candidate_fonts('HHH', 1)[0], font_size=32, letter_spacing=0,
                stroke_width=0, color='#123456', x=20, y=25, bbox=[20,25,200,60],
                erase_mode='none', fit_status='edited')


def test_local_size_changes_only_selected_glyph_and_aligns_baselines(region):
    before=region_layout(region)
    region.update(style_text='HHH',style_runs=[dict(start=1,end=2,font_size=64,stroke_width=.4)])
    after=region_layout(region)
    a,b,c=[g['box'] for g in after['glyphs']]
    old=[g['box'] for g in before['glyphs']]
    assert a[2:] == pytest.approx(old[0][2:])
    assert c[2:] == pytest.approx(old[2][2:])
    assert b[3] == pytest.approx(old[1][3]*2)
    assert abs((a[1]+a[3])-(b[1]+b[3])) < .3
    assert a[0]+a[2] < b[0] < b[0]+b[2] < c[0]
    assert after['advance'] > before['advance']


def test_local_font_and_spacing_use_real_shapes_and_keep_whitespace(region):
    alternate=candidate_fonts('HHH', 3)[-1]
    region.update(text='H H',style_text='H H',style_runs=[dict(start=1,end=2,letter_spacing=4),
                                                      dict(start=2,end=3,font_id=alternate,font_size=45)])
    layout=region_layout(region)
    assert [g['start'] for g in layout['glyphs']] == [0,2]
    last=layout['glyphs'][-1]['box']
    reference=outline_layout(alternate,'H',45)
    assert last[2:] == pytest.approx(reference['glyphs'][0]['box'][2:])
    assert last[0] > layout['glyphs'][0]['box'][2]+4


def test_old_and_stale_style_ranges_do_not_change_layout(region):
    plain=region_layout(region)
    region.update(style_text='old text',style_runs=[dict(start=0,end=2,font_size=60)])
    assert region_layout(region)==plain
    region.update(style_text=region['text'],style_runs=[])
    assert region_layout(region)==plain


@pytest.mark.parametrize('run', [
    dict(start=True,end=2,font_size=40),dict(start=0,end=9,font_size=40),
    dict(start=2,end=1,font_size=40),dict(start=0,end=2,font_size=float('nan')),
    dict(start=0,end=2,font_size=1001),dict(start=0,end=2,stroke_width=-1),
    dict(start=0,end=2,font_id='missing'),dict(start=0,end=2,rotation=90),
])
def test_bad_local_styles_fail_validation(region,run):
    region.update(style_text=region['text'],style_runs=[run])
    with pytest.raises(ValueError):validate_styles(region)


def test_local_rounding_and_overlapping_range_validation(region):
    region.update(style_text=region['text'],style_runs=[dict(start=0,end=2,font_size=40.5,letter_spacing=-1.5)])
    validate_styles(region)
    assert region['style_runs'][0]['font_size']==41
    assert region['style_runs'][0]['letter_spacing']==-2
    region['style_runs'].append(dict(start=1,end=3,font_size=40))
    with pytest.raises(ValueError):validate_styles(region)


def test_local_math_size_color_and_fraction_survive_composition(region,monkeypatch):
    calls=[]
    def render(latex,size,stroke):
        calls.append((latex,size,stroke))
        return dict(body=f'<rect width="{size}" height="{size/8}"/>',width=size,height=size/8,
                    advance=size,left=0,baseline=size/8)
    monkeypatch.setattr(formula,'formula_layout',render)
    text=r'H \[\frac{1}{2}\] H'
    region.update(text=text,style_text=text,style_runs=[dict(start=2,end=len(text)-2,font_size=64,stroke_width=.5)],
                  color_mode='multi',color_text=text,color_runs=[dict(start=2,end=len(text)-2,color='#ff0000')])
    layout=region_layout(region)
    assert calls==[(r'\frac{1}{2}',64,.5)]
    assert 'fill="#ff0000"' in layout['body']
    assert len(layout['glyphs'])==3
    assert layout['glyphs'][1]['box'][2]==64


def test_save_reopen_preview_and_native_ppt_export_keep_local_styles(tmp_path,region):
    store=StudioStore(tmp_path);project=store.create('styles')
    store.add_images(project,[('page',Image.new('RGB',(320,150),'white'))])
    region.update(style_text=region['text'],style_runs=[dict(start=1,end=2,font_size=60,stroke_width=.5)],
                  color_mode='multi',color_text=region['text'],color_runs=[dict(start=1,end=2,color='#ff0000')])
    project['pages'][0]['regions']=[region];store.save(project)
    reopened=store.load(project['id']);saved=reopened['pages'][0]['regions'][0]
    assert saved['style_runs']==region['style_runs'] and saved['bbox']==region['bbox']
    directory=store.directory(project['id'])
    svg=compose_page(directory,reopened['pages'][0])
    png=export_pages(directory,reopened,format='png',scope='current',page_id=reopened['pages'][0]['id'])
    assert np.array_equal(np.asarray(Image.open(png)),np.asarray(Image.open(io.BytesIO(resvg_py.svg_to_bytes(svg_string=svg)))))
    ppt=export_pages(directory,reopened,format='pptx')
    with zipfile.ZipFile(ppt) as package:
        slide=assert_vector_page(package,1,svg)
        assert 'FF0000' in slide.xpath('//*[local-name()="srgbClr"]/@val')
        assert not any(n.startswith('ppt/notesSlides/') for n in package.namelist())
