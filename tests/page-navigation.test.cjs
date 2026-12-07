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
  $:id=>{if(!elements.has(id))elements.set(id,{value:'',hidden:false,open:false,removeAttribute(){}});return elements.get(id);},
  calls,token:'test',busy:false,pointer:null,dirty:false,previewRunning:false,newImport:false,previewAutoShow:false,
  pageId:'b',selectedId:'r',selectedIds:['r'],undo:[],redo:[],editGroup:null,
  project:{id:'p',revision:1,pages:['a','b','c'].map(id=>({id,regions:[{id:'r',text:id}],retouch_strokes:[],render_revision:1}))},
  clone:x=>JSON.parse(JSON.stringify(x)),
  pageHistories:new Map(),
  pushHistory:(stack,s)=>stack.push(s),
  renderPageList:()=>calls.push('render'),renderReviewList(){},renderRegions(){},renderInspector(){},showPanel(){},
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
  extract('async function upload(files)',"$('fileInput').onchange")+
  extract('async function undoRedo(',"$('undoBtn').onclick"),ctx);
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

test('partial import failure still opens successfully inserted pages',async()=>{
 const h=harness();let count=0;
 h.ctx.fetch=async()=>++count===1?{ok:true,json:async()=>({id:'p',revision:2,pages:['a','b','x','c'].map(id=>({id,regions:[]}))})}:
  {ok:false,json:async()=>({error:'unsupported file'})};
 await assert.rejects(h.run("upload([{name:'one.png'},{name:'bad.png'}])"),/unsupported file/);
 assert.equal(h.ctx.pageId,'x');assert.equal(h.ctx.busy,false);
 assert.deepEqual(h.json('project.pages.map(p=>p.id)'),['a','b','x','c']);
});
