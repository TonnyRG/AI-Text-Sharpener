"""Page deletion is revision-checked, reversible and excludes pages from exports."""
import io
import urllib.error
from copy import deepcopy

import pytest
from PIL import Image
from pptx import Presentation
from ai_text_sharpener.studio_project import export_pages
from test_studio_files import server, post, make_project


def change(server, p, page_id, action='delete', **overrides):
    data=dict(project_id=p['id'], page_id=page_id, revision=p['revision'])
    data.update(overrides)
    return post(server, '/api/pages/'+action, data)


def test_delete_restore_preserves_all_page_data_assets_and_export_order(server):
    p=make_project(server)
    first=deepcopy(p['pages'][0]); pid=first['id']
    first.update(retouch_strokes=[{'radius':4,'points':[[8,8]]}],source_slide=3)
    p['pages'][0]=first
    server.app.store.save(p)
    folder=server.app.store.directory(p['id'])
    before={f.name:f.read_bytes() for f in folder.iterdir() if f.name!='project.json'}
    p=change(server,p,pid)
    assert len(p['pages'])==1 and p['pages'][0]['name']=='second'
    assert p['deleted_pages'][pid]['page']==first
    assert server.app.store.load(p['id'])==p
    assert {f.name:f.read_bytes() for f in folder.iterdir() if f.name!='project.json'}==before
    deck=Presentation(export_pages(folder,p))
    assert len(deck.slides)==1
    source=Image.open(folder/(p['pages'][0]['id']+'.png')).convert('RGB')
    exported=Image.open(io.BytesIO(deck.slides[0].shapes[0].image.blob)).convert('RGB')
    assert exported.tobytes()==source.tobytes()
    p=change(server,p,pid,'restore')
    assert p['pages'][0]==first and not p['deleted_pages']


def test_delete_all_then_restore_and_import_while_empty(server):
    p=make_project(server); ids=[x['id'] for x in p['pages']]
    for pid in ids:p=change(server,p,pid)
    assert not p['pages']
    assert server.app.store.listing()[0]['pages']==0
    server.app.store.add_images(p,[('new',Image.new('RGB',(40,40),'white'))])
    for pid in reversed(ids):p=change(server,p,pid,'restore')
    assert [x['id'] for x in p['pages'][:2]]==ids
    assert p['pages'][-1]['name']=='new'


@pytest.mark.parametrize('action',['delete','restore','blank','duplicate'])
@pytest.mark.parametrize('failure',['stale','unknown','invalid','busy','unauthorized'])
def test_invalid_delete_restore_is_atomic(server,action,failure):
    p=make_project(server);pid=p['pages'][0]['id']
    if action=='restore':p=change(server,p,pid)
    before=server.app.store.load(p['id'])
    data=dict(project_id=p['id'],revision=p['revision'],page_id=pid)
    if failure=='stale':data['revision']-=1
    if failure=='unknown':data['page_id']='missing'
    if failure=='invalid':data['page_id']={}
    if failure=='busy':server.app.job['active']=True
    try:
        with pytest.raises(urllib.error.HTTPError) as error:
            post(server,'/api/pages/'+action,data,authenticated=failure!='unauthorized')
        assert error.value.code==(403 if failure=='unauthorized' else 409 if failure in ['stale','busy'] else 400)
    finally:server.app.job['active']=False
    assert server.app.store.load(p['id'])==before


def test_stale_save_cannot_resurrect_page_and_valid_save_preserves_restore_data(server):
    p=make_project(server);before=deepcopy(p);pid=p['pages'][0]['id']
    p=change(server,p,pid)
    with pytest.raises(urllib.error.HTTPError) as error:post(server,'/api/save',before)
    assert error.value.code==409
    removed=deepcopy(p['deleted_pages'])
    p.pop('deleted_pages')  # Ordinary saves cannot erase server-owned recovery data.
    p=post(server,'/api/save',p)
    assert p['deleted_pages']==removed
    p=change(server,p,pid,'restore')
    assert p['pages'][0]==before['pages'][0]
    assert p['pages'][1]=={**before['pages'][1], 'retouch_strokes': []}


def test_deleted_imported_slide_notes_return_unchanged_on_restore(server):
    from ai_text_sharpener.studio_project import image_inputs
    deck=Presentation()
    for i in range(2):
        slide=deck.slides.add_slide(deck.slide_layouts[6])
        stream=io.BytesIO();Image.new('RGB',(160,90),'white').save(stream,format='PNG');stream.seek(0)
        slide.shapes.add_picture(stream,0,0,width=deck.slide_width,height=deck.slide_height)
        if i==0:slide.notes_slide.notes_text_frame.text='Original speaker notes 原备注'
    stream=io.BytesIO();deck.save(stream)
    store=server.app.store;p=store.create('notes')
    store.add_images(p,image_inputs(stream.getvalue(),'original.pptx'))
    pid=p['pages'][0]['id'];directory=store.directory(p['id'])
    p=change(server,p,pid)
    result=Presentation(export_pages(directory,p))
    assert len(result.slides)==1 and not result.slides[0].has_notes_slide
    p=change(server,p,pid,'restore')
    result=Presentation(export_pages(directory,p))
    assert result.slides[0].notes_slide.notes_text_frame.text=='Original speaker notes 原备注'
    assert not result.slides[1].has_notes_slide


def test_duplicate_and_blank_keep_notes_and_edits_independent(server):
    from ai_text_sharpener.studio_project import image_inputs
    deck = Presentation()
    slide = deck.slides.add_slide(deck.slide_layouts[6])
    stream = io.BytesIO()
    Image.new('RGB', (160, 90), 'blue').save(stream, format='PNG')
    slide.shapes.add_picture(stream, 0, 0, width=deck.slide_width, height=deck.slide_height)
    slide.notes_slide.notes_text_frame.text = 'Original speaker notes 原备注'
    stream = io.BytesIO()
    deck.save(stream)
    store = server.app.store
    p = store.create('Page clones')
    store.add_images(p, image_inputs(stream.getvalue(), 'slides.pptx'))
    first = p['pages'][0]
    first['retouch_strokes'] = [{'radius': 4, 'points': [[8, 8]]}]
    first['regions'] = [dict(id='r', text='Test', x=5, y=5, bbox=[5,5,95,40], font_size=24,
                             enabled=False, color='#123456', font_id='')]
    store.save(p)
    p = change(server, p, first['id'], 'duplicate')
    copied = p['pages'][1]
    assert copied['id'] != first['id']
    assert copied['regions'] == first['regions']
    assert copied['retouch_strokes'] == first['retouch_strokes']
    assert copied['render_revision'] == -1
    copied['regions'][0]['text'] = 'Copy'
    p = post(server, '/api/save', p)
    assert p['pages'][0]['regions'][0]['text'] == 'Test'
    p = change(server, p, first['id'], 'blank')
    assert [page['id'] for page in p['pages'][::2]] == [first['id'], copied['id']]
    blank = p['pages'][1]
    assert blank['regions'] == [] and 'source_pptx' not in blank
    directory = store.directory(p['id'])
    with Image.open(directory / (blank['id'] + '.png')) as image:
        assert image.size == (first['width'], first['height'])
        assert image.getpixel((0,0)) == (255,255,255)
    result = Presentation(export_pages(directory, p))
    assert not result.slides[1].has_notes_slide
    for i in (0, 2):
        assert result.slides[i].notes_slide.notes_text_frame.text == 'Original speaker notes 原备注'


def test_blank_after_deleting_last_page(server):
    p = server.app.store.create('Empty')
    p = change(server, p, None, 'blank')
    assert len(p['pages']) == 1
    assert (p['pages'][0]['width'], p['pages'][0]['height']) == (1600, 900)
