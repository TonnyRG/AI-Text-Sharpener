"""Import insertion, persisted slide ordering and original page identity."""
import io
import json
import urllib.error
import urllib.request
from copy import deepcopy

import pytest
from PIL import Image
from pptx import Presentation
from ai_text_sharpener.studio_project import StudioStore, image_inputs, export_pages
from test_studio_files import server, post, make_project


def upload(server, project=None, anchor=None, revision=None, filename='new.png', data=None):
    from urllib.parse import urlencode
    if data is None:
        stream=io.BytesIO();Image.new('RGB',(60,40),'green').save(stream,format='PNG');data=stream.getvalue()
    query={}
    if project is not None:query['project']=project
    if anchor is not None:query['after_page']=anchor
    if revision is not None:query['revision']=revision
    req=urllib.request.Request(f'http://127.0.0.1:{server.server_port}/api/import?'+urlencode(query),
        data=data,headers={'X-Studio-Token':server.app.token,'X-Filename':filename})
    with urllib.request.urlopen(req) as response:return json.load(response)


def test_import_after_current_then_continue_batch_without_reversing_files(server):
    p=make_project(server);a,b=[page['id'] for page in p['pages']]
    p=upload(server,p['id'],a,p['revision'],filename='one.png')
    assert [page['name'] for page in p['pages']]==['first','one','second']
    first=p['pages'][1]['id']
    p=upload(server,p['id'],first,p['revision'],filename='two.png')
    assert [page['name'] for page in p['pages']]==['first','one','two','second']
    assert p['pages'][0]['id']==a and p['pages'][-1]['id']==b
    assert server.app.store.load(p['id'])==p


def test_new_workspace_and_legacy_append_still_work(server):
    p=upload(server,filename='new.png')
    assert len(p['pages'])==1
    p=upload(server,p['id'],filename='last.png')
    assert [page['name'] for page in p['pages']]==['new','last']


def test_import_rejects_stale_revision_and_missing_anchor_without_changing_project(server):
    p=make_project(server);directory=server.app.store.directory(p['id'])
    before={f.name:f.read_bytes() for f in directory.iterdir()}
    for anchor,revision,code in [(p['pages'][0]['id'],p['revision']-1,409),('missing',p['revision'],400)]:
        with pytest.raises(urllib.error.HTTPError) as error:upload(server,p['id'],anchor,revision)
        assert error.value.code==code
        assert {f.name:f.read_bytes() for f in directory.iterdir()}==before
    previous=server.app.store.listing()
    with pytest.raises(urllib.error.HTTPError):upload(server,data=b'not an image')
    assert server.app.store.listing()==previous


def test_sort_keeps_page_edits_and_revisions_and_rejects_stale_save(server):
    p=make_project(server)
    page=p['pages'][0]
    page.update(status='review',render_revision=17,retouch_strokes=[dict(radius=4,points=[[8,8]])],source_slide=4)
    server.app.store.save(p)
    before=deepcopy(p)
    ids=[x['id'] for x in p['pages']][::-1]
    saved=post(server,'/api/pages/reorder',dict(project_id=p['id'],revision=p['revision'],page_ids=ids))
    assert saved['pages']==before['pages'][::-1]
    assert saved['revision']==before['revision']+1
    assert server.app.store.load(p['id'])==saved
    with pytest.raises(urllib.error.HTTPError) as error:post(server,'/api/save',before)
    assert error.value.code==409
    again=post(server,'/api/pages/reorder',dict(project_id=p['id'],revision=saved['revision'],page_ids=ids))
    assert again==saved
    reverted=post(server,'/api/pages/reorder',dict(project_id=p['id'],revision=saved['revision'],page_ids=ids[::-1]))
    assert reverted['pages']==before['pages']


@pytest.mark.parametrize('kind',['duplicate','missing','unknown','not_list','unhashable','stale','busy','unauthorized'])
def test_invalid_reorder_never_mutates_the_workspace(server,kind):
    p=make_project(server);ids=[x['id'] for x in p['pages']];before=server.app.store.load(p['id'])
    bad={'duplicate':[ids[0],ids[0]],'missing':ids[:1],'unknown':[ids[0],'unknown'],
         'not_list':'invalid','unhashable':[{},ids[0]]}.get(kind,ids[::-1])
    if kind=='busy':server.app.job['active']=True
    try:
        with pytest.raises(urllib.error.HTTPError) as error:
            post(server,'/api/pages/reorder',dict(project_id=p['id'],revision=p['revision']-(kind=='stale'),page_ids=bad),authenticated=kind!='unauthorized')
        assert error.value.code==(403 if kind=='unauthorized' else 409 if kind in ['stale','busy'] else 400)
    finally:server.app.job['active']=False
    assert server.app.store.load(p['id'])==before


def test_imported_deck_insertion_and_sort_export_keep_images_and_notes_together(tmp_path):
    deck=Presentation()
    for index,color in enumerate(['red','blue','green']):
        slide=deck.slides.add_slide(deck.slide_layouts[6]);b=io.BytesIO()
        Image.new('RGB',(160,90),color).save(b,format='PNG');b.seek(0)
        slide.shapes.add_picture(b,0,0,width=deck.slide_width,height=deck.slide_height)
        if index!=1:slide.notes_slide.notes_text_frame.text=f'Original note {index}'
    data=io.BytesIO();deck.save(data)
    store=StudioStore(tmp_path);p=store.create('mixed')
    store.add_images(p,[('before',Image.new('RGB',(160,90),'white')),('after',Image.new('RGB',(160,90),'black'))])
    a,b=[x['id'] for x in p['pages']]
    store.add_images(p,image_inputs(data.getvalue(),'import.pptx'),after_page_id=a)
    middle=p['pages'][1:4]
    assert p['pages'][-1]['id']==b and [x['source_slide'] for x in middle]==[0,1,2]
    order=[middle[2]['id'],b,middle[0]['id'],a,middle[1]['id']]
    p=store.reorder_pages(p['id'],order,p['revision'])
    exported=Presentation(export_pages(store.directory(p['id']),p))
    notes=[s.notes_slide.notes_text_frame.text if s.has_notes_slide else None for s in exported.slides]
    assert notes==['Original note 2',None,'Original note 0',None,None]
    pixels=[Image.open(io.BytesIO(s.shapes[0].image.blob)).convert('RGB').getpixel((0,0)) for s in exported.slides]
    assert pixels==[(0,128,0),(0,0,0),(255,0,0),(255,255,255),(0,0,255)]
