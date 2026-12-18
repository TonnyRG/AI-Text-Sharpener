/* Exercise the actual app orchestration with an in-memory API, not a browser. */
const {test}=require('node:test');
const assert=require('node:assert/strict');
const fs=require('node:fs');
const vm=require('node:vm');
const PageOrder=require('../src/ai_text_sharpener/web/page-order.js');
const source=fs.readFileSync(require.resolve('../src/ai_text_sharpener/web/app.js'),'utf8');
const extract=(start,end)=>source.slice(source.indexOf(start),source.indexOf(end,source.indexOf(start)));
function harness(){
 const elements=new Map(),calls=[];
 const ctx=vm.createContext({PageOrder,URLSearchParams,Set,Map,console,
  $:id=>{if(!elements.has(id))elements.set(id,{value:'',hidden:false,open:false,removeAttribute(){},querySelector(){return null;}});return elements.get(id);},
  calls,token:'test',busy:false,pointer:null,dirty:false,previewRunning:false,previewAutoShow:false,
  pageId:'b',selectedId:'r',selectedIds:['r'],undo:[],redo:[],editGroup:null,historyProjectId:'p',drawingTool:null,editingBox:false,
  project:{id:'p',revision:1,pages:['a','b','c'].map(id=>({id,regions:[{id:'r',text:id}],retouch_strokes:[],render_revision:1}))},
  clone:x=>JSON.parse(JSON.stringify(x)),
  pageHistories:new Map(),
  pushHistory:(stack,s)=>stack.push(s),
  renderPageList:()=>calls.push('render'),renderProject(){},resetPreview(){},renderReviewList(){},renderRegions(){},renderInspector(){},showPanel(){},
  toast:(...args)=>calls.push(['toast',...args]),
 });
 vm.runInContext(`
 const page=()=>project.pages.find(p=>p.id===pageId);
 const selection=()=>selectedIds;
 const setBusy=value=>{busy=value;};
 const flush=async()=>{calls.push('flush');dirty=false;};
 const updatePreview=async()=>{calls.push('preview');};
 const markDirty=()=>{dirty=true;};
 const historySnapshot=()=>({regions:clone(page().regions),retouch_strokes:clone(page().retouch_strokes),selectedId,selectedIds:selection()});
 const refreshProjects=async()=>{calls.push('refresh');};
 const loadProject=async(id,page)=>{calls.push(['load',id,page]);pageId=page;};
 `,ctx);
 ctx.api=async(path,body)=>{calls.push(['api',path,body]);return {revision:body.revision+1,pages:body.page_ids.map(id=>({id}))};};
 vm.runInContext(extract('async function reorderPages(', 'async function movePageStep(')+
  extract('function bindHistory()', 'function historySnapshot()')+
  extract('function focusPage(', 'function labelThumbnail(')+
  extract('function openChangedPage(', "$('deletePageBtn').onclick")+
  extract('async function upload(files,', "$('welcomeImport').onclick")+
  extract('async function undoRedo(',"$('undoBtn').onclick"),ctx);
 ctx.pageHistories.set('b',{undo:ctx.undo,redo:ctx.redo});
 return {ctx,calls,run:code=>vm.runInContext(code,ctx),json:code=>JSON.parse(vm.runInContext('JSON.stringify('+code+')',ctx))};
}

test('sort saves first, retains page objects/current selection and can undo and redo',async()=>{
 const h=harness();
 h.ctx.dirty=true;
 await h.run("reorderPages(['c','a','b'])");
 assert.equal(h.calls[0],'flush');
 assert.deepEqual(h.json('project.pages.map(p=>p.id)'),['c','a','b']);
 assert.equal(h.ctx.pageId,'b');assert.equal(h.ctx.selectedId,'r');
 assert.equal(h.json('project.pages[2].regions[0].text'),'b');
 assert.equal(h.ctx.undo.length,1);assert.equal(h.ctx.busy,false);
 await h.run('undoRedo()');
 assert.deepEqual(h.json('project.pages.map(p=>p.id)'),['a','b','c']);
 assert.equal(h.ctx.undo.length,0);assert.equal(h.ctx.redo.length,1);
 await h.run('undoRedo(true)');
 assert.deepEqual(h.json('project.pages.map(p=>p.id)'),['c','a','b']);
 assert.equal(h.ctx.project.revision,4);
});

function deletionHarness(){
 const h=harness();
 h.ctx.api=async(path,body)=>{
  h.calls.push(['api',path,body]);
  const p=h.json('project');p.deleted_pages??={};
  if(path.endsWith('/delete')){
   const index=p.pages.findIndex(x=>x.id===body.page_id);
   assert.ok(index>=0);p.deleted_pages[body.page_id]={page:p.pages.splice(index,1)[0],index};
  }else{
   const removed=p.deleted_pages[body.page_id];assert.ok(removed);
   p.pages.splice(removed.index,0,removed.page);delete p.deleted_pages[body.page_id];
  }
  p.revision++;return p;
 };
 return h;
}

test('delete switches to adjacent page, undo restores edits, and redo deletes again',async()=>{
 const h=deletionHarness();
 h.run("pushHistory(undo,historySnapshot());page().regions[0].text='edited';dirty=true");
 await h.run("setPageDeleted('b',true)");
 assert.equal(h.calls[0],'flush');assert.equal(h.ctx.pageId,'c');
 assert.deepEqual(h.json('project.pages.map(p=>p.id)'),['a','c']);
 assert.equal(h.ctx.undo.at(-1).type,'page_delete');
 await h.run('undoRedo()');
 assert.equal(h.ctx.pageId,'b');assert.equal(h.json('page().regions[0].text'),'edited');
 assert.equal(h.ctx.redo.at(-1).deleted,true);
 await h.run('undoRedo(true)');assert.equal(h.ctx.pageId,'c');
 await h.run('undoRedo()');await h.run('undoRedo()');
 assert.equal(h.json('page().regions[0].text'),'b'); // Existing text history survives.
});

test('delete all pages and undo repeatedly, including the empty workspace',async()=>{
 const h=deletionHarness();
 for(const id of ['b','c','a'])await h.run(`setPageDeleted('${id}',true)`);
 assert.equal(h.ctx.project.pages.length,0);assert.equal(h.ctx.pageId,undefined);
 for(const id of ['a','c','b']){await h.run('undoRedo()');assert.equal(h.ctx.pageId,id);}
 assert.deepEqual(h.json('project.pages.map(p=>p.id)'),['a','b','c']);
 for(let i=0;i<3;i++)await h.run('undoRedo(true)');
 assert.equal(h.ctx.project.pages.length,0);assert.equal(h.ctx.busy,false);
});

test('failed deletion or restore does not change pages, selection or undo history',async()=>{
 const h=deletionHarness(),api=h.ctx.api;
 h.ctx.api=async()=>{throw new Error('busy');};
 await assert.rejects(h.run("setPageDeleted('b',true)"),/busy/);
 assert.equal(h.ctx.pageId,'b');assert.equal(h.ctx.undo.length,0);
 h.ctx.api=api;await h.run("setPageDeleted('b',true)");
 const before=h.json('project'),history=h.json('undo');
 h.ctx.api=async()=>{throw new Error('stale');};
 await assert.rejects(h.run('undoRedo()'),/stale/);
 assert.deepEqual(h.json('project'),before);assert.deepEqual(h.json('undo'),history);
 assert.equal(h.ctx.pageId,'c');assert.equal(h.ctx.busy,false);
});

test('failed sort and failed undo leave their history and page order intact',async()=>{
 const h=harness();await h.run("reorderPages(['b','a','c'])");
 const before=h.json('project'),history=h.json('undo');
 h.ctx.api=async()=>{throw new Error('stale revision');};
 await assert.rejects(h.run('undoRedo()'),/stale revision/);
 assert.deepEqual(h.json('project'),before);assert.deepEqual(h.json('undo'),history);
 assert.equal(h.ctx.redo.length,0);assert.equal(h.ctx.busy,false);
});

test('normal text undo still works between sort operations',async()=>{
 const h=harness();await h.run("reorderPages(['b','a','c'])");
 h.run("pushHistory(undo,historySnapshot());page().regions[0].text='edited'");
 await h.run('undoRedo()');
 assert.equal(h.json('page().regions[0].text'),'b');
 assert.deepEqual(h.json('project.pages.map(p=>p.id)'),['b','a','c']);
 await h.run('undoRedo()');
 assert.deepEqual(h.json('project.pages.map(p=>p.id)'),['a','b','c']);
});

test('multi-file import chains insertion anchors, selects first inserted page, and preserves text history',async()=>{
 const h=harness(),requests=[];
 h.ctx.pageHistories.set('b',{undo:[{type:'page_order',page_ids:['a','b','c']},{regions:[]}],redo:[]});
 let ids=['a','b','c'],revision=1;
 h.ctx.fetch=async(url,options)=>{
  const query=new URL(url,'http://localhost').searchParams;
  requests.push([query.get('after_page'),query.get('revision')]);
  const added=options.body.name==='deck.pptx'?['x','y']:['z'];
  ids.splice(ids.indexOf(query.get('after_page'))+1,0,...added);
  return {ok:true,json:async()=>({id:'p',revision:++revision,pages:ids.map(id=>({id,regions:[]}))})};
 };
 await h.run("upload([{name:'deck.pptx'},{name:'image.png'}])");
 assert.deepEqual(requests,[['b','1'],['y','2']]);
 assert.deepEqual(h.json('project.pages.map(p=>p.id)'),['a','b','x','y','z','c']);
 assert.equal(h.ctx.pageId,'x');assert.equal(h.ctx.busy,false);
 assert.equal(h.ctx.pageHistories.get('b').undo.length,1);
 assert.ok(h.calls.some(c=>Array.isArray(c)&&c[0]==='load'&&c[2]==='x'));
});

test('thumbnail insertion uses the clicked page even when a different slide is selected',async()=>{
 const h=harness(),anchors=[];
 let ids=['a','b','c'];
 h.ctx.fetch=async(url,options)=>{
  const anchor=new URL(url,'http://localhost').searchParams.get('after_page');
  anchors.push(anchor);ids.splice(ids.indexOf(anchor)+1,0,options.body.name);
  return {ok:true,json:async()=>({id:'p',revision:anchors.length+1,pages:ids.map(id=>({id,regions:[]}))})};
 };
 await h.run("upload([{name:'x'},{name:'y'}],{afterPage:'a'})");
 assert.deepEqual(anchors,['a','x']);
 assert.deepEqual(ids,['a','x','y','b','c']);
 assert.equal(h.ctx.pageId,'x');
});

test('partial import failure still opens successfully inserted pages',async()=>{
 const h=harness();let count=0;
 h.ctx.fetch=async()=>++count===1?{ok:true,json:async()=>({id:'p',revision:2,pages:['a','b','x','c'].map(id=>({id,regions:[]}))})}:
  {ok:false,json:async()=>({error:'unsupported file'})};
 await assert.rejects(h.run("upload([{name:'one.png'},{name:'bad.png'}])"),/unsupported file/);
 assert.equal(h.ctx.pageId,'x');assert.equal(h.ctx.busy,false);
 assert.deepEqual(h.json('project.pages.map(p=>p.id)'),['a','b','x','c']);
});

test('thumbnail Delete targets its page, blocks bubbling, and ignores held/composing keys',async()=>{
 const calls=[],ctx=vm.createContext({button:{},item:{id:'b'},safeRun:fn=>fn,
  setPageDeleted:async(id,deleted)=>calls.push([id,deleted])});
 vm.runInContext(extract('button.onkeydown=event=>{','button.ondragstart='),ctx);
 for(const extra of [{},{repeat:true},{isComposing:true}]){
  const event={key:'Delete',preventDefault(){this.prevented=true;},stopPropagation(){this.stopped=true;},...extra};
  ctx.button.onkeydown(event);assert.equal(event.prevented,true);assert.equal(event.stopped,true);
 }
 assert.deepEqual(calls,[['b',true]]);
});

for(const duplicate of [false,true])test('insert '+(duplicate?'duplicate':'blank')+' after current page and undo to the original', async()=>{
 const h=deletionHarness(),api=h.ctx.api;
 h.ctx.api=async(path,body)=>{
   if(path.endsWith('/duplicate')||path.endsWith('/blank')){
     assert.equal(path,duplicate?'/api/pages/duplicate':'/api/pages/blank');
     assert.equal(body.page_id,'b');
     const p=h.json('project');
     p.pages.splice(2,0,{id:'new',regions:[],render_revision:-1});p.revision++;return p;
   }
   return api(path,body);
 };
 h.ctx.dirty=true;
 await h.run('insertPage('+duplicate+')');
 assert.equal(h.calls[0],'flush');
 assert.equal(h.ctx.pageId,'new');
 assert.deepEqual(h.json('project.pages.map(p=>p.id)'),['a','b','new','c']);
 await h.run('undoRedo()');
 assert.equal(h.ctx.pageId,'b');
 assert.deepEqual(h.json('project.pages.map(p=>p.id)'),['a','b','c']);
 await h.run('undoRedo(true)');
 assert.equal(h.ctx.pageId,'new');
 assert.deepEqual(h.json('project.pages.map(p=>p.id)'),['a','b','new','c']);
});

test('ordinary keys stay native in inputs, dialogs and IME composition',()=>{
 const ctx=vm.createContext({busy:false,pointer:null,draggedPageId:null,project:{},page:()=>({regions:[]}),
   $:()=>null,selection:()=>['a'],selectedId:'a',textStyleContext:null,deleteSelection(){},duplicateSelection(){}});
 vm.runInContext(extract('function editorShortcut(', "document.addEventListener('keydown',e=>{"),ctx);
 const event=(key,scope)=>({key,ctrlKey:key==='d',target:{closest:selector=>selector.split(',').includes(scope)?{}:null}});
 for(const key of ['Delete','Backspace','d','PageDown','Home','ArrowRight','Tab']){
   for(const scope of ['textarea','input','select','dialog','#textStyleMenu','[contenteditable]'])
     assert.equal(ctx.editorShortcut(event(key,scope)),undefined);
   assert.equal(ctx.editorShortcut({...event(key),isComposing:true}),undefined);
 }
 assert.equal(ctx.editorShortcut(event('Delete')),ctx.deleteSelection);
 assert.equal(ctx.editorShortcut(event('d')),ctx.duplicateSelection);
 assert.equal(ctx.editorShortcut(event('Delete','#pagesPanel')),undefined);
});

test('duplicated regions do not erase a second source area or share local styling',()=>{
 const rows=[{id:'a',enabled:true,x:12,y:8,erase_mode:'solid',style_runs:[{font_size:20}]},
   {id:'b',enabled:true,locked:true},{id:'c',enabled:false}];
 const page={regions:rows,width:800,height:450};
 let selected,history=0;
 const ctx=vm.createContext({page:()=>page,selectedRegions:()=>rows,clone:structuredClone,
   crypto:{randomUUID:()=> 'new-id'},history(){history++},markDirty(){},focusCanvas(){},setSelection(ids){selected=ids}});
 vm.runInContext(extract('function duplicateSelection()', 'function moveSelection('),ctx);
 ctx.duplicateSelection();
 assert.equal(history,1);assert.equal(rows.length,4);
 assert.equal(rows[3].erase_mode,'none');assert.notEqual(rows[0].id,rows[3].id);
 assert.equal(selected[0],rows[3].id);assert.equal(rows[3].x,22);
 rows[3].style_runs[0].font_size=35;assert.equal(rows[0].style_runs[0].font_size,20);
});
