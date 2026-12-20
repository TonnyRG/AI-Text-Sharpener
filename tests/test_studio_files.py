"""Workspace lifecycle and explicit local export destination integration tests."""
import errno
import json
import threading
import urllib.error
import urllib.request
from pathlib import Path

import pytest
from PIL import Image

from ai_text_sharpener.studio import create_server
from ai_text_sharpener.studio_files import create_export_folder, directory_contents, export_destination, save_export


@pytest.fixture
def server(tmp_path):
    server = create_server(tmp_path/'data', 0)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    yield server
    server.shutdown();server.server_close();thread.join();server.app.executor.shutdown()


def post(server, path, data, authenticated=True):
    headers={'Content-Type':'application/json'}
    if authenticated:headers['X-Studio-Token']=server.app.token
    request=urllib.request.Request(f'http://127.0.0.1:{server.server_port}'+path,
                                   data=json.dumps(data).encode(),headers=headers)
    with urllib.request.urlopen(request) as response:
        return json.load(response)


def make_project(server):
    p=server.app.store.create('测试工作区')
    server.app.store.add_images(p,[('first',Image.new('RGB',(60,40),'red')),
                                    ('second',Image.new('RGB',(60,40),'blue'))])
    return p


def test_trash_restore_and_stale_save_cannot_resurrect(server):
    p=make_project(server)
    directory=server.app.store.directory(p['id'])
    contents={f.name:f.read_bytes() for f in directory.iterdir()}
    with pytest.raises(urllib.error.HTTPError) as error:
        post(server,'/api/workspace/trash',dict(id=p['id'],revision=p['revision']-1))
    assert error.value.code==409 and directory.exists()
    post(server,'/api/workspace/trash',dict(id=p['id'],revision=p['revision']))
    listing=post(server,'/api/workspaces',{})
    assert listing['projects']==[] and listing['trash'][0]['id']==p['id']
    assert not directory.exists()
    with pytest.raises(urllib.error.HTTPError):post(server,'/api/save',p)
    assert not directory.exists()
    post(server,'/api/workspace/restore',dict(id=p['id']))
    assert {f.name:f.read_bytes() for f in directory.iterdir()}==contents
    assert post(server,'/api/workspaces',{})['trash']==[]


@pytest.mark.parametrize('path,data', [('/api/workspace/trash',{}),('/api/workspace/restore',{}),
                                      ('/api/workspaces',{}),('/api/folders',{'path':'/'}),
                                      ('/api/folders/create',{'path':'/','name':'test'}),
                                      ('/api/folders/locations',{}),('/api/folders/mount',{'id':'disk'})])
def test_file_management_requires_session_token(server,path,data):
    with pytest.raises(urllib.error.HTTPError) as error:post(server,path,data,False)
    assert error.value.code==403


def test_delete_is_blocked_while_processing_and_ids_are_validated(server):
    p=make_project(server)
    server.app.job['active']=True
    try:
        with pytest.raises(urllib.error.HTTPError) as error:
            post(server,'/api/workspace/trash',dict(id=p['id'],revision=p['revision']))
        assert error.value.code==409
    finally:server.app.job['active']=False
    with pytest.raises(urllib.error.HTTPError) as error:
        post(server,'/api/workspace/restore',dict(id='../outside'))
    assert error.value.code==400
    assert server.app.store.directory(p['id']).exists()


@pytest.mark.parametrize('scope,format,extension', [('all','pptx','pptx'),('current','pptx','pptx'),
    ('all','svg','zip'),('current','svg','svg'),('all','png','zip'),('current','png','png'),('all','json','json')])
def test_export_to_chosen_directory_preserves_existing_file(server,tmp_path,scope,format,extension):
    p=make_project(server);output=tmp_path/'导出结果';output.mkdir()
    name=f'我的结果.{extension}';existing=output/name;existing.write_bytes(b'do not overwrite')
    job=post(server,'/api/job',dict(kind='export',project_id=p['id'],revision=p['revision'],
        page_id=p['pages'][1]['id'],scope=scope,format=format,destination={'directory':str(output),'filename':name}))
    server.app.executor.submit(lambda:None).result(timeout=20)
    result=server.app.job
    assert result['status']=='done',result
    assert result['download'] is None
    saved=Path(result['saved_path'])
    assert saved==output/f'我的结果 (1).{extension}'
    assert saved.stat().st_size>0 and existing.read_bytes()==b'do not overwrite'
    assert not list(output.glob('*.tmp'))
    preferences=json.loads((server.app.store.root/'preferences.json').read_text())
    assert preferences['export_directory']==str(output)
    if format=='json':
        assert json.loads(saved.read_text())==p
        assert all(page['render_revision']==-1 for page in server.app.store.load(p['id'])['pages'])


@pytest.mark.parametrize('name',['','../outside.pptx','a/b.pptx','x.png','x\x00.pptx'])
def test_export_filename_validation(tmp_path,name):
    with pytest.raises(ValueError):
        export_destination({'directory':str(tmp_path),'filename':name},'pptx',tmp_path/'data')


def test_directory_selection_and_protection(tmp_path):
    for name in ['B','a','文件夹','.hidden']:(tmp_path/name).mkdir()
    (tmp_path/'file.txt').write_text('test')
    listing=directory_contents(str(tmp_path))
    assert listing['folders']==['a','B','文件夹'] and listing['path']==str(tmp_path)
    root=tmp_path/'data';root.mkdir()
    alias=tmp_path/'alias';alias.symlink_to(root,target_is_directory=True)
    for path in [root,alias,Path('relative')]:
        with pytest.raises(ValueError):export_destination({'directory':str(path),'filename':'x.pptx'},'pptx',root)


def test_create_export_folder_and_reject_duplicates(server, tmp_path):
    request = {'path': str(tmp_path), 'name': '汇报 第 2 版'}
    result = post(server, '/api/folders/create', request)
    created = tmp_path/request['name']
    assert result == {'path': str(created)} and created.is_dir()
    assert post(server, '/api/folders', result)['folders'] == []
    child = created/'保留.txt'
    child.write_text('original')
    for data in [request, {**result, 'name': child.name}]:
        with pytest.raises(urllib.error.HTTPError) as error:
            post(server, '/api/folders/create', data)
        assert error.value.code == 400 and '同名' in json.load(error.value)['error']
    assert child.read_text() == 'original'


def test_create_export_folder_stays_in_chosen_parent(tmp_path):
    root = tmp_path/'data'
    root.mkdir()
    alias = tmp_path/'alias'
    alias.symlink_to(root, target_is_directory=True)
    for parent in [root, alias, 'relative', tmp_path/'missing', None]:
        with pytest.raises(ValueError):
            create_export_folder(str(parent) if parent else None, 'new', root)
    for name in [None, '', '  ', '.', '..', '../escape', 'a/b', 'a\\b', str(root/'new'), 'x\0y']:
        with pytest.raises(ValueError):
            create_export_folder(str(tmp_path), name, root)
    assert not list(root.iterdir()) and not (tmp_path/'missing').exists()


def test_folder_locations_and_explicit_mount(server, tmp_path, monkeypatch):
    from ai_text_sharpener import studio_files
    calls = []
    def volumes(*args):
        calls.append(args)
        if args:
            return {'path': str(tmp_path)} if args == ('offline',) else {'error': '磁盘已断开'}
        return [{'name': 'Data', 'id': 'offline', 'path': None},
                {'name': 'Work', 'id': 'online', 'path': str(tmp_path)}]
    monkeypatch.setattr(studio_files, '_desktop_volumes', volumes)
    monkeypatch.setattr(studio_files, '_mounted_paths', lambda: [str(tmp_path)])
    listing = post(server, '/api/folders/locations', {})
    assert [v['name'] for v in listing['volumes']] == ['Work', 'Data']
    assert calls == [()]
    selected = post(server, '/api/folders/mount', {'id': 'offline'})
    assert post(server, '/api/folders', selected)['writable']
    assert calls == [(), ('offline',)]
    with pytest.raises(urllib.error.HTTPError) as error:
        post(server, '/api/folders/mount', {'id': 'gone'})
    assert error.value.code == 400 and '磁盘已断开' in json.load(error.value)['error']


def test_mounted_volume_fallback_without_gnome(tmp_path, monkeypatch):
    from ai_text_sharpener import studio_files
    mount = tmp_path/'移动 硬盘'
    mount.mkdir()
    def unavailable():
        raise FileNotFoundError()
    monkeypatch.setattr(studio_files, '_desktop_volumes', unavailable)
    monkeypatch.setattr(studio_files, '_mounted_paths', lambda: [str(mount), str(tmp_path/'gone')])
    assert studio_files.folder_locations()['volumes'] == [
        {'name': mount.name, 'path': str(mount), 'id': None}]


def test_desktop_mount_only_uses_recognized_volume_ids():
    from unittest.mock import Mock
    from ai_text_sharpener.desktop_volumes import local_volumes, open_volume
    monitor, volume, glib = Mock(), Mock(), Mock()
    monitor.get_volumes.return_value = [volume]
    volume.get_identifier.return_value = 'device'
    volume.get_uuid.return_value = 'test-id'
    volume.get_name.return_value = 'Work'
    volume.get_mount.return_value = None
    assert list(local_volumes(monitor))[0][1]['path'] is None
    assert 'error' in open_volume(monitor, '/dev/sda1', glib)
    volume.mount.assert_not_called()
    def finish(flags, operation, cancellable, callback):
        mounted = Mock()
        mounted.get_root.return_value.get_path.return_value = '/media/Work'
        volume.get_mount.return_value = mounted
        callback(volume, 'result')
    volume.mount.side_effect = finish
    assert open_volume(monitor, 'test-id', glib)['path'] == '/media/Work'
    assert open_volume(monitor, 'test-id', glib)['path'] == '/media/Work'
    volume.mount.assert_called_once()
    volume.mount_finish.assert_called_once_with('result')


def test_save_on_filesystem_without_hardlinks_and_cancel(tmp_path,monkeypatch):
    source=tmp_path/'source';source.write_bytes(b'result')
    dest=tmp_path/'out.pptx';dest.write_bytes(b'original')
    def unsupported(*args):raise OSError(errno.EOPNOTSUPP,'hardlinks unavailable')
    monkeypatch.setattr('ai_text_sharpener.studio_files.os.link',unsupported)
    saved=save_export(source,dest)
    assert saved.name=='out (1).pptx' and saved.read_bytes()==b'result'
    assert dest.read_bytes()==b'original'
    def cancel(*args):raise InterruptedError()
    with pytest.raises(InterruptedError):save_export(source,tmp_path/'cancelled.pptx',cancel)
    assert not (tmp_path/'cancelled.pptx').exists()
    assert not list(tmp_path.glob('.sharpener-*'))


def test_permission_failure_reports_error_without_changing_project(server,tmp_path,monkeypatch):
    p=make_project(server)
    def denied(*args,**kwargs):raise PermissionError('read-only folder')
    monkeypatch.setattr('ai_text_sharpener.studio.save_export',denied)
    post(server,'/api/job',dict(kind='export',project_id=p['id'],revision=p['revision'],
        destination={'directory':str(tmp_path),'filename':'output.pptx'}))
    server.app.executor.submit(lambda:None).result(timeout=20)
    assert server.app.job['status']=='error' and '权限' in server.app.job['message']
    assert server.app.store.load(p['id'])==p
    assert not (tmp_path/'output.pptx').exists()


@pytest.mark.parametrize('scope', ['current', 'all'])
def test_editable_text_export_api_keeps_selected_scope_and_destination(server,tmp_path,scope):
    from pptx import Presentation
    from ai_text_sharpener.typography import candidate_fonts
    p=make_project(server)
    for i,page in enumerate(p['pages']):
        page['regions']=[dict(id='caption',kind='text',text=f'Page {i+1}',original_text='',
            bbox=[3,3,50,20],x=3,y=3,font_id=candidate_fonts('Page',1)[0],font_size=10,
            letter_spacing=0,stroke_width=0,color='#ffffff',enabled=True,erase_mode='none',fit_status='edited')]
    server.app.store.save(p)
    output=tmp_path/'editable';output.mkdir()
    post(server,'/api/job',dict(kind='export',project_id=p['id'],revision=p['revision'],
        page_id=p['pages'][1]['id'],scope=scope,format='pptx',text_mode='editable',
        destination={'directory':str(output),'filename':'editable.pptx'}))
    server.app.executor.submit(lambda:None).result(timeout=20)
    assert server.app.job['status']=='done',server.app.job
    deck=Presentation(server.app.job['saved_path'])
    texts=[''.join(s.text for s in slide.shapes if s.element.xpath('./p:txBody')) for slide in deck.slides]
    assert texts==(['Page 2'] if scope=='current' else ['Page 1','Page 2'])


def test_invalid_text_export_mode_is_rejected_before_starting(server):
    p=make_project(server)
    with pytest.raises(urllib.error.HTTPError) as error:
        post(server,'/api/job',dict(kind='export',project_id=p['id'],revision=p['revision'],text_mode='unknown'))
    assert error.value.code==400
    assert not server.app.job['active']


def test_repeated_portable_launch_opens_existing_studio(server, monkeypatch):
    import sys
    from ai_text_sharpener import studio
    opened = []
    monkeypatch.setattr(studio.webbrowser, 'open', opened.append)
    monkeypatch.setattr(sys, 'argv', ['studio', '--reuse', '--port', str(server.server_port)])
    studio.main()
    assert opened == [f'http://127.0.0.1:{server.server_port}']


def test_correction_export_is_explicit_scoped_and_does_not_change_project(server, tmp_path):
    import zipfile
    from ai_text_sharpener.corrections import capture
    from ai_text_sharpener.typography import candidate_fonts

    p = make_project(server)
    for page in p['pages']:
        page['regions'] = [dict(id='r', text='old', original_text='old', bbox=[3, 6, 42, 14],
            enabled=True, x=3, y=6, font_size=11, font_id=candidate_fonts('old')[0],
            color='#000000', fit_note='/private/path')]
        capture(page['regions'])
    server.app.store.save(p)
    job = dict(kind='export', project_id=p['id'], page_id=p['pages'][0]['id'],
               revision=p['revision'], format='samples', scope='current')
    with pytest.raises(urllib.error.HTTPError):
        post(server, '/api/job', job)
    job['destination'] = {'directory': str(tmp_path), 'filename': 'sample.zip'}
    post(server, '/api/job', job)
    server.app.executor.submit(lambda: None).result(timeout=20)
    assert server.app.job['status'] == 'error'
    assert not (tmp_path/'sample.zip').exists()
    p['pages'][0]['regions'][0].update(text='new', font_size=10, x=5)
    p['pages'][1]['regions'][0].update(text='private')
    p = post(server, '/api/save', p)
    job.update(revision=p['revision'])
    post(server, '/api/job', job)
    server.app.executor.submit(lambda: None).result(timeout=20)
    assert server.app.job['status'] == 'done'
    assert not server.app.job['download']
    assert server.app.job['samples'] == 1
    assert server.app.store.load(p['id']) == p
    assert not list(server.app.store.directory(p['id']).glob('*.zip'))
    with zipfile.ZipFile(tmp_path/'sample.zip') as z:
        assert len(z.namelist()) == 2
        raw = z.read('samples.json')
        assert b'private' not in raw and p['id'].encode() not in raw
        report = json.loads(raw)
        assert report['changes'] == {'text': 1, 'font_size': 1, 'x': 1}
        entry, = report['samples']
        assert entry['origin'] == [3, 6]
        assert (entry['before']['text'], entry['after']['text']) == ('old', 'new')
        with z.open(entry['image']) as f, Image.open(f) as im:
            assert im.size == (42, 14)
            assert im.getpixel((0, 0)) == (255, 0, 0)


def test_replay_position_correction_on_second_page(tmp_path):
    import runpy
    import zipfile
    import numpy as np
    from ai_text_sharpener.corrections import capture, export_samples
    from ai_text_sharpener.typography import candidate_fonts, render_mask

    font = candidate_fonts('Title')[0]
    mask, _ = render_mask(font, 'Title', 42)
    im = Image.fromarray((255 * (1 - np.pad(mask, 10))).astype('uint8')).convert('RGB')
    im.save(tmp_path / 'line.png')
    line = dict(text='Title', original_text='Title', bbox=[0, 0, im.width, im.height],
                font_size=42, font_id=font, x=11, y=10, enabled=True)
    capture([line])
    line['x'] = 10
    path = tmp_path / 'review.zip'
    export_samples(tmp_path, [dict(id='line', regions=[line])], path, None, page_offset=1)
    with zipfile.ZipFile(path) as archive:
        assert json.loads(archive.read('samples.json'))['samples'][0]['page'] == 2
    script = Path(__file__).parents[1] / 'scripts/evaluate-corrections.py'
    result = runpy.run_path(str(script))['evaluate'](path)
    assert result['paired'] == 1
    assert result['recorded']['position_error_px'] == 1
    assert np.isfinite(result['replayed']['position_error_px'])
