'use strict';
const $ = id => document.getElementById(id);
let token = '', fonts = [], project = null, pageId = null, selectedId = null;
let mode = 'original', dirty = false, busy = false, mutation = 0, saving = null;
let saveTimer, toastTimer, drawingTool = null, pointer = null;
let undo = [], redo = [], selectedIds = [];
let styleReferenceId = null;
const selection = () => [...new Set([selectedId,...selectedIds])].filter(Boolean);
const selectedRegions = () => {const ids=new Set(selection());return (page()?.regions||[]).filter(r=>ids.has(r.id));};
const pageHistories = new Map();
let historyProjectId = null, editGroup = null;
let previewTimer, previewRunning = false, previewVersion = 0, previewUrl = null, previewAutoShow = false;
let editingBox = false, peeking = false;
let exportNameProject=null, workspaceView='active', workspaceData={projects:[],trash:[]};
let folderState=null, folderRequest=0, exportPending=false;
let draggedPageId=null;
let formulaDraft=null;
const liveLayers = new Map();
const pendingFontChoices = new Map();
const fontPreferences=FontPreferences.create({getItem:key=>localStorage.getItem(key),setItem:(key,value)=>localStorage.setItem(key,value)});
const fontPicker=(field,search)=>FontPreferences.attach($(field),$(search),fontPreferences,()=>fonts);
const singleFonts=fontPicker('fontField','fontSearch');
const batchFonts=fontPicker('batchFontField','batchFontSearch');
const spanFonts=fontPicker('spanFont','spanFontSearch');
function rememberFont(id){
  if(fonts.some(f=>f.id===id))fontPreferences.remember(id);
}
const page = () => project?.pages.find(p => p.id === pageId);
const region = () => page()?.regions.find(r => r.id === selectedId);
const clone = value => JSON.parse(JSON.stringify(value));
const asset = (file, download = false) => `/asset?project=${project.id}&file=${file}${download ? '&download=1' : ''}&v=${project.revision}`;

// Navigation only: switching panels never edits a page or creates undo entries.
function showPanel(group, panelId) {
  const list=document.querySelector(`[data-tabs="${group}"]`);
  for(const button of list.querySelectorAll('[role="tab"]')){
    const selected=button.dataset.panel===panelId;
    button.setAttribute('aria-selected',String(selected));button.tabIndex=selected?0:-1;
    $(button.dataset.panel).hidden=!selected;
  }
  if(group==='inspector'){
    if(panelId==='sourceEditPanel')$('sourceSection').open=true;
    else if(editingBox){editingBox=false;updateBoxButton();drawOverlay();updateCanvasHint();}
  }
}
for(const list of document.querySelectorAll('[data-tabs]')){
  const tabs=Array.from(list.querySelectorAll('[role="tab"]'));
  for(const [index,button] of tabs.entries()){
    button.onclick=()=>showPanel(list.dataset.tabs,button.dataset.panel);
    button.onkeydown=evt=>{
      const next={ArrowLeft:(index+tabs.length-1)%tabs.length,ArrowRight:(index+1)%tabs.length,Home:0,End:tabs.length-1}[evt.key];
      if(next===undefined)return;evt.preventDefault();evt.stopPropagation();
      showPanel(list.dataset.tabs,tabs[next].dataset.panel);tabs[next].focus();
    };
  }
}

function updateCanvasTools(){
  document.body.classList.toggle('drawing-mode',!!drawingTool);
  $('brushOptions').hidden=drawingTool!=='brush';
  $('canvasOptions').hidden=drawingTool==='brush';
  for(const [id,active] of [['selectBtn',!drawingTool&&!editingBox],['drawBtn',drawingTool==='add'],['areaScanBtn',drawingTool==='scan'],['formulaBoxBtn',drawingTool==='formula'],['brushBtn',drawingTool==='brush']]){
    $(id).classList.toggle('active',active);
    $(id).setAttribute('aria-pressed',String(active));
  }
}

function toggleDrawingTool(tool){
  if(busy||!page())return;
  const next=drawingTool===tool?null:tool;
  cancelCanvasPointer();
  editingBox=false;drawingTool=next;
  updateBoxButton();
  if(next){previewAutoShow=false;setMode(next==='brush'?'result':'original');}
  else drawOverlay();
}

function canRescanText(r){
  return r&&r.kind!=='formula'&&!r.locked&&!r.preserve_original;
}

function toast(message, error = false) {
  clearTimeout(toastTimer); $('toast').textContent = message; $('toast').classList.toggle('error', error);
  $('toast').hidden = false; toastTimer = setTimeout(() => $('toast').hidden = true, error ? 9000 : 5000);
}
async function api(path, body) {
  const options = body === undefined ? {} : {method:'POST', headers:{'Content-Type':'application/json','X-Studio-Token':token},body:JSON.stringify(body)};
  const response = await fetch(path, options);
  const result = await response.json();
  if (!response.ok) throw new Error(result.error || '操作失败');
  return result;
}
function safeRun(fn) { return (...args) => Promise.resolve().then(() => fn(...args)).catch(e => toast(e.message, true)); }
function setBusy(value) {
  if(value&&drawingTool){cancelCanvasPointer();drawingTool=null;updateCanvasTools();}
  busy = value; document.body.classList.toggle('busy', value);
  for (const id of ['colorsBtn','reviewBtn','analyzeBtn','analyzeAllBtn','exportBtn','previewBtn','peekBtn','drawBtn','areaScanBtn','formulaBoxBtn','brushBtn','welcomeImport','manageWorkspacesBtn','projectSelect','demoBtn','fitBtn','fitFontBtn','confirmExport','jsonExport','samplesExport']) {
    $(id).disabled = value || (['colorsBtn','reviewBtn','analyzeBtn','analyzeAllBtn','exportBtn','previewBtn','peekBtn','drawBtn','areaScanBtn','formulaBoxBtn','brushBtn'].includes(id) && !page());
  }
  for(const button of $('workspaceList').querySelectorAll('button'))button.disabled=value;
  renderReviewActions();for(const id of ['recoverColorBtn','singleColorBtn','applySelectionColor'])$(id).disabled=value||!!region()?.locked; if($('reviewDialog').open)renderReviewList();
  $('undoBtn').disabled = value || !undo.length; $('redoBtn').disabled = value || !redo.length;
  updatePageOrderControls();
  for(const card of $('pages').querySelectorAll('.page-card')){card.disabled=value;card.draggable=!value;}
  for(const add of $('pages').querySelectorAll('.page-insert'))add.disabled=value;
  $('recognizeTextBtn').disabled=value||!canRescanText(region());
  $('selectBtn').disabled=value||!page();$('deleteSelected').disabled=value||!selectedRegions().some(r=>!r.locked);updateBatchAvailability();
}
function bindHistory() {
  if(historyProjectId!==project?.id){pageHistories.clear();historyProjectId=project?.id;}
  if(!pageHistories.has(pageId))pageHistories.set(pageId,{undo:[],redo:[]});
  ({undo,redo}=pageHistories.get(pageId));editGroup=null;
}
function historySnapshot() { return {regions:clone(page().regions),retouch_strokes:clone(page().retouch_strokes||[]),selectedId,selectedIds:selection()}; }
function pushHistory(stack,snapshot) {stack.push(snapshot);if(stack.length>80)stack.shift();}
function history(group=null) {
  if (!page()) return;
  const key=group?`${pageId}:${selectedId}:${group}`:null, now=Date.now();
  // Consecutive typing in one field is one edit; discrete actions remain separate.
  if(!key||editGroup?.key!==key||now-editGroup.time>1000)pushHistory(undo,historySnapshot());
  editGroup=key?{key,time:now}:null;redo.length=0;
  setBusy(busy);
}
function rememberJobChanges(before) {
  for(const p of project.pages){
    const previous=before.find(item=>item.id===p.id);
    if(!previous)continue;
    // Preview/export may refresh derived geometry without editing the region.
    const content=regions=>JSON.stringify(regions.map(({ink_width,ink_height,...r})=>r));
    if(content(previous.regions)===content(p.regions))continue;
    if(!pageHistories.has(p.id))pageHistories.set(p.id,{undo:[],redo:[]});
    const history=pageHistories.get(p.id);
    pushHistory(history.undo,{regions:previous.regions,retouch_strokes:clone(p.retouch_strokes||[]),selectedId:previous.selectedId,selectedIds:previous.selectedIds});history.redo.length=0;
  }
  bindHistory();setBusy(busy);
}
function markDirty(geometryReady=false,validatedPreview=null) {
  if(!geometryReady)liveLayers.clear();
  dirty = true; mutation++; $('saveState').textContent = '未保存';
  page().render_revision=-1;
  if(page().status==='partial'){
    const card=$('pages').querySelector('.page-card.selected');
    if(card)labelThumbnail(card,page(),project.pages.indexOf(page()));
  }
  $('canvasHint').textContent = '预览待更新…';
  clearTimeout(saveTimer); saveTimer = setTimeout(() => flush().catch(e => toast(e.message, true)), 650);
  if(validatedPreview){
    clearTimeout(previewTimer);previewVersion++;previewAutoShow=true;
    renderPreview(validatedPreview);
  }else queuePreview();
}
function resetPreview() {
  closeTextStyleMenu();pendingFontChoices.clear();
  clearTimeout(previewTimer); previewVersion++; previewAutoShow = false;
  if(previewUrl)URL.revokeObjectURL(previewUrl);previewUrl=null;
  selectedIds=[];editingBox=false;drawingTool=null;pointer=null;peeking=false;liveLayers.clear();$('liveResult').replaceChildren();$('liveResult').hidden=true;updateBoxButton();
}
function queuePreview() {
  previewVersion++; previewAutoShow=true; clearTimeout(previewTimer);
  previewTimer=setTimeout(()=>updatePreview().catch(e=>toast(e.message,true)),450);
}
function renderPreview(result) {
  const old=previewUrl;previewUrl=URL.createObjectURL(new Blob([result.svg],{type:'image/svg+xml'}));
  $('resultImage').src=previewUrl;if(old)URL.revokeObjectURL(old);
  for(const geometry of result.regions){const r=page().regions.find(r=>r.id===geometry.id);if(r)Object.assign(r,geometry);}
  installLiveResult(result.svg);
  // A pending page refresh may finish while an unsaved selection is visible.
  if(textStyleContext?.previewNode){
    const context=textStyleContext,base=liveLayers.get(context.region.id)?.node;
    if(base){
      context.baseNode=base;
      base.replaceWith(context.previewNode);
    }else queueSpanPreview();
  }
  if(previewAutoShow&&mode==='original'&&(!drawingTool||drawingTool==='brush'))setMode('result');else setMode(mode);
  drawOverlay();updateCanvasHint();renderReviewSummary();
  // Count only choices that survived a successful render, never OCR or browsing.
  for(const [r,id] of pendingFontChoices){
    if(page().regions.includes(r)&&r.enabled&&r.font_id===id&&liveLayers.has(r.id))rememberFont(id);
  }
  pendingFontChoices.clear();
}
async function updatePreview() {
  if(!page()||busy||pointer)return;
  if(previewRunning)return; // The active request will request the newest snapshot.
  clearTimeout(previewTimer);
  const version=previewVersion, pid=project.id, selectedPage=pageId;
  previewRunning=true;$('canvasHint').textContent='正在更新预览…';
  try {
    const result=await api('/api/preview',{project_id:pid,page_id:selectedPage,regions:clone(page().regions),retouch_strokes:clone(page().retouch_strokes||[])});
    if(version!==previewVersion||project?.id!==pid||pageId!==selectedPage||busy||pointer)return;
    renderPreview(result);
  } catch(e) {
    if(version===previewVersion){$('canvasHint').textContent='预览未更新：'+e.message;throw e;}
  } finally {
    previewRunning=false;
    if(version!==previewVersion&&page()&&!busy&&!pointer) {
      clearTimeout(previewTimer);previewTimer=setTimeout(()=>updatePreview().catch(e=>toast(e.message,true)),100);
    }
  }
}
async function flush() {
  clearTimeout(saveTimer);
  if (saving) { await saving; if (dirty) return flush(); return; }
  if (!dirty || !project) return;
  const stamp = mutation;
  $('saveState').textContent = '保存中…';
  saving = api('/api/save', clone(project));
  try {
    const saved = await saving;
    project.revision = saved.revision;
    if (stamp === mutation) dirty = false;
    $('saveState').textContent = dirty ? '未保存' : '已保存';
  } finally { saving = null; }
  if (dirty) return flush();
}
async function refreshProjects() {
  const boot = await api('/api/boot'); token = boot.token;
  fonts = boot.fonts;
  if(!$('exportDirectory').value)$('exportDirectory').value=boot.export_directory||'';
  $('dataPath').textContent = `项目保存位置：${boot.data_dir}`;
  $('projectSelect').replaceChildren(new Option('选择项目', ''));
  $('projectSelect').add(new Option('＋ 新建项目…','new'));
  for (const p of boot.projects) $('projectSelect').add(new Option(`${p.name} · ${p.pages} 页`, p.id));
  if (project) $('projectSelect').value = project.id;
  return boot;
}
async function loadProject(id, preferredPage) {
  resetPreview();
  project = await api(`/api/project?id=${encodeURIComponent(id)}`);
  pageId = project.pages.some(p => p.id === preferredPage) ? preferredPage : project.pages[0]?.id;
  selectedId = null; dirty = false; bindHistory();
  mode=page()?.render_revision>=0?'result':'original';previewAutoShow=!!(page()?.regions.length||page()?.retouch_strokes?.length);
  localStorage.setItem('sharpener-project', id);
  $('projectSelect').value = id; renderProject();
}
function pageIsProcessed(p){
  return !p.pending_rescan&&p.status!=='partial'&&(p.status==='review'||p.regions.length>0);
}
function pageStatusLabel(p){
  if(p.status==='error')return '处理失败';
  if(p.pending_rescan)return '待重新识别';
  if(p.status==='partial'&&p.regions.length)return '部分已识别';
  return pageIsProcessed(p)?'已处理':'未处理';
}
function updatePageOrderControls(){
  const index=project?.pages.findIndex(p=>p.id===pageId)??-1;
  $('pageUpBtn').disabled=busy||index<=0;
  $('pageDownBtn').disabled=busy||index<0||index===project.pages.length-1;
  $('deletePageBtn').disabled=$('duplicatePageBtn').disabled=busy||index<0;
  $('previousPage').disabled=busy||index<=0;
  $('nextPage').disabled=busy||index<0||index===project.pages.length-1;
  $('pageTitle').textContent=index<0?'':(index+1)+' / '+project.pages.length;
}
function focusPage(id=pageId){
  const card=$('pages').querySelector('[data-page-id="'+id+'"]');
  card?.focus({preventScroll:true});
  card?.scrollIntoView({block:'nearest',inline:'nearest'});
}
function labelThumbnail(card,item,index){
  const name=(index+1)+'. '+item.name+' · '+pageStatusLabel(item);
  card.setAttribute('aria-label',name);
  card.title=item.error||name;
  card.dataset.status=item.status;
}
async function selectPage(id){
  if(busy||!project?.pages.some(p=>p.id===id))return;
  await flush();if(busy)return;
  resetPreview();pageId=id;selectedId=null;bindHistory();
  mode=page()?.render_revision>=0?'result':'original';
  previewAutoShow=!!(page()?.regions.length||page()?.retouch_strokes?.length);renderProject();
  if(!$('pagesPanel').hidden)focusPage();
  else $('viewport').focus({preventScroll:true});
}
function clearPageDrop(){
  for(const card of $('pages').querySelectorAll('.drop-before,.drop-after'))card.classList.remove('drop-before','drop-after');
}
function scrollPageDrag(event){
  const list=$('pages'),rect=list.getBoundingClientRect();
  if(event.clientY<rect.top+35)list.scrollTop-=18;
  else if(event.clientY>rect.bottom-35)list.scrollTop+=18;
}
function renderPageList(){
  const scroll=$('pages').scrollTop;
  $('pages').replaceChildren();
  for(const [index,item] of (project?.pages||[]).entries()){
    const button=document.createElement('button');button.className=`page-card ${item.id===pageId?'selected':''}`;
    button.dataset.pageId=item.id;button.draggable=!busy;button.disabled=busy;
    button.setAttribute('aria-current',String(item.id===pageId));
    labelThumbnail(button,item,index);
    const img=document.createElement('img');img.src=asset(`${item.id}.png`);img.alt=item.name;img.draggable=false;
    const label=document.createElement('span');label.textContent=index+1;
    button.append(label,img);button.onclick=safeRun(()=>selectPage(item.id));
    button.onkeydown=event=>{
      if(['Delete','Backspace'].includes(event.key)&&!event.ctrlKey&&!event.metaKey&&!event.altKey){
        event.preventDefault();event.stopPropagation();
        if(!event.repeat&&!event.isComposing)safeRun(()=>setPageDeleted(item.id,true))();
        return;
      }
      if(event.altKey||event.isComposing||!['ArrowUp','ArrowDown','Home','End'].includes(event.key))return;
      event.preventDefault();event.stopPropagation();
      const at=event.key==='Home'?0:event.key==='End'?project.pages.length-1:index+(event.key==='ArrowUp'?-1:1);
      const to=project.pages[at];
      if(!to||to===item)return;
      if(event.ctrlKey||event.metaKey){
        safeRun(async()=>{
          await reorderPages(PageOrder.move(project.pages.map(p=>p.id),item.id,to.id,at>index));
          focusPage(item.id);
        })();
      }else safeRun(()=>selectPage(to.id))();
    };
    button.ondragstart=event=>{
      if(busy||pointer){event.preventDefault();return;}
      draggedPageId=item.id;event.dataTransfer.effectAllowed='move';
      event.dataTransfer.setData('application/x-sharpener-page',item.id);
      button.classList.add('dragging');
    };
    button.ondragend=()=>{draggedPageId=null;clearPageDrop();button.classList.remove('dragging');};
    button.ondragover=event=>{
      if(!draggedPageId||busy)return;
      event.preventDefault();event.stopPropagation();event.dataTransfer.dropEffect='move';
      clearPageDrop();scrollPageDrag(event);
      if(item.id!==draggedPageId)button.classList.add(event.clientY<button.getBoundingClientRect().top+button.offsetHeight/2?'drop-before':'drop-after');
    };
    button.ondrop=event=>{
      if(!draggedPageId)return;
      event.preventDefault();event.stopPropagation();
      const source=draggedPageId,after=event.clientY>=button.getBoundingClientRect().top+button.offsetHeight/2;
      draggedPageId=null;clearPageDrop();
      safeRun(()=>reorderPages(PageOrder.move(project.pages.map(p=>p.id),source,item.id,after)))();
    };
    const row=document.createElement('div');row.className='page-entry';
    const add=document.createElement('button');add.className='page-insert';add.disabled=busy;
    add.title=`在第 ${index+1} 页后插入图片、PDF 或 PPTX`;
    add.setAttribute('aria-label',add.title);
    add.innerHTML='<svg class="ui-icon" aria-hidden="true"><use href="#i-plus"/></svg>';
    add.onclick=()=>pickFiles({afterPage:item.id});
    row.append(button,add);$('pages').append(row);
  }
  $('pages').scrollTop=scroll;updatePageOrderControls();
}
async function reorderPages(ids,{record=true}={}){
  if(busy||pointer||!project)return false;
  const before=project.pages.map(p=>p.id);
  if(JSON.stringify(before)===JSON.stringify(ids))return false;
  const resumePreview=dirty||previewRunning;
  setBusy(true);
  try{
    await flush();
    const saved=await api('/api/pages/reorder',{project_id:project.id,revision:project.revision,page_ids:ids});
    const pages=new Map(project.pages.map(p=>[p.id,p]));
    project.pages=saved.pages.map(p=>pages.get(p.id));project.revision=saved.revision;
    if(record){pushHistory(undo,{type:'page_order',page_ids:before});redo.length=0;editGroup=null;}
    renderPageList();$('saveState').textContent='已保存';
    if($('reviewDialog').open)renderReviewList();
    return true;
  }finally{
    setBusy(false);
    if(resumePreview&&page())updatePreview().catch(e=>toast(e.message,true));
  }
}
async function movePageStep(id,direction){
  if(!project||busy)return;
  if(await reorderPages(PageOrder.step(project.pages.map(p=>p.id),id,direction)))focusPage(id);
}
function openChangedPage(saved,id){
  resetPreview();project=saved;pageId=id;selectedId=null;selectedIds=[];
  drawingTool=null;editingBox=false;bindHistory();
  // Ordering snapshots contain the old page set. Keep text and structural history.
  for(const h of pageHistories.values())for(const stack of [h.undo,h.redo]){
    const keep=stack.filter(entry=>entry.type!=='page_order');stack.splice(0,stack.length,...keep);
  }
  mode=page()?.render_revision>=0?'result':'original';
  previewAutoShow=!!(page()?.regions.length||page()?.retouch_strokes?.length);
  showPanel('library','pagesPanel');
  renderProject();$('saveState').textContent='已保存';
  const option=$('projectSelect').selectedOptions?.[0];
  if(option)option.textContent=project.name+' · '+project.pages.length+' 页';
  if($('reviewDialog').open)renderReviewList();
}
async function insertPage(duplicate,id=pageId){
  if(!project||busy||pointer||(duplicate&&!id))return;
  const index=project.pages.findIndex(p=>p.id===id);
  if(id&&index<0)return;
  setBusy(true);
  try{
    await flush();
    const saved=await api(duplicate?'/api/pages/duplicate':'/api/pages/blank',
      {project_id:project.id,page_id:id,revision:project.revision});
    const inserted=saved.pages[index+1];
    openChangedPage(saved,inserted.id);
    pushHistory(undo,{type:'page_delete',page_id:inserted.id,deleted:true,returnTo:id});
    redo.length=0;
  }finally{setBusy(false);focusPage();}
}
async function setPageDeleted(id,deleted,{record=true,returnTo}={}){
  if(busy||pointer||!project)return false;
  const index=project.pages.findIndex(p=>p.id===id);
  if(deleted&&index<0)return false;
  setBusy(true);
  try{
    await flush();
    const saved=await api('/api/pages/'+(deleted?'delete':'restore'),{project_id:project.id,page_id:id,revision:project.revision});
    const adjacent=saved.pages[Math.min(index,saved.pages.length-1)]?.id;
    const next=saved.pages.some(p=>p.id===returnTo)?returnTo:pageId===id?adjacent:pageId;
    openChangedPage(saved,deleted?next:id);
    if(record){pushHistory(undo,{type:'page_delete',page_id:id,deleted:!deleted});redo.length=0;}
    return true;
  }finally{setBusy(false);focusPage();}
}
$('deletePageBtn').onclick=safeRun(async()=>{if(await setPageDeleted(pageId,true))toast('已删除页面，可按 Ctrl+Z 撤销');});
$('duplicatePageBtn').onclick=safeRun(()=>insertPage(true));
$('previousPage').onclick=safeRun(()=>changePage(-1));
$('nextPage').onclick=safeRun(()=>changePage(1));
$('pageUpBtn').onclick=safeRun(()=>movePageStep(pageId,-1));
$('pageDownBtn').onclick=safeRun(()=>movePageStep(pageId,1));
function pageGapTarget(event){
  const cards=[...$('pages').querySelectorAll('.page-card')];
  const next=cards.find(card=>event.clientY<card.getBoundingClientRect().top+card.offsetHeight/2);
  return {card:next||cards.at(-1),after:!next};
}
$('pages').ondragover=event=>{
  if(!draggedPageId||busy)return;
  event.preventDefault();event.dataTransfer.dropEffect='move';clearPageDrop();scrollPageDrag(event);
  const target=pageGapTarget(event);
  target.card?.classList.add(target.after?'drop-after':'drop-before');
};
$('pages').ondragleave=event=>{if(!$('pages').contains(event.relatedTarget))clearPageDrop();};
$('pages').ondrop=event=>{
  if(!draggedPageId)return;
  event.preventDefault();event.stopPropagation();const source=draggedPageId,target=pageGapTarget(event);draggedPageId=null;clearPageDrop();
  if(target.card)safeRun(()=>reorderPages(PageOrder.move(project.pages.map(p=>p.id),source,target.card.dataset.pageId,target.after)))();
};

function renderProject() {
  const p = page();
  $('welcome').hidden = !!p; $('editor').hidden = !p;
  $('pageCount').textContent = project?.pages.length || 0;
  const allPages=project?.pages||[], processed=allPages.filter(pageIsProcessed).length;
  $('pageTitle').title=p?p.name+' · '+p.width+' × '+p.height+' px':'';
  $('analyzeAllBtn').title='批量识别 · '+processed+' / '+allPages.length+' 页已处理';
  renderPageList();
  if (p) {
    $('sourceImage').src = asset(`${p.id}.png`);
    const hasResult = p.render_revision >= 0;
    if (hasResult) $('resultImage').src = asset(`${p.id}-result.svg`);
    else { $('resultImage').removeAttribute('src'); mode = 'original'; }
    $('overlay').setAttribute('viewBox', `0 0 ${p.width} ${p.height}`);
    $('sheet').style.aspectRatio = `${p.width}/${p.height}`;
    $('canvasHint').textContent = '';
  }
  renderRegions(); renderInspector(); setMode(mode); setBusy(busy);
  requestAnimationFrame(()=>{resize();if(page()?.regions.length||page()?.retouch_strokes?.length)updatePreview().catch(e=>toast(e.message,true));});
}
function renderRegions() {
  const chosen=new Set(selection());
  $('regions').replaceChildren(); $('regionCount').textContent = page()?.regions.length || 0;
  for (const [idx, r] of (page()?.regions || []).entries()) {
    const button = document.createElement('button'); button.className=`region-row ${chosen.has(r.id)?'selected':''}`;
    const dot=document.createElement('i'); dot.className=`dot ${!r.enabled?'off':RegionReview.pending(page(),r)?'warning':''}`;
    const label=document.createElement('span'); label.className='label'; label.textContent=`${String(idx+1).padStart(2,'0')}  ${r.text || '空文字'}`;
    button.append(dot,label); button.title=r.text; button.onclick=evt=>{if(!busy)select(r.id,evt.shiftKey||evt.ctrlKey||evt.metaKey);}; $('regions').append(button);
  }
  drawOverlay();renderReviewSummary();
}
function select(id, additive=false) {
  const ids=additive?selection():[];
  if(additive&&ids.includes(id))ids.splice(ids.indexOf(id),1);else if(id)ids.push(id);
  setSelection(ids);
}
function setSelection(ids){
  editGroup=null;selectedIds=[...new Set(ids)];selectedId=selectedIds[0]||null;
  styleReferenceId=selectedId;
  $('batchRotationField').value='0';
  if(selectedIds.length!==1){editingBox=false;updateBoxButton();}
  renderRegions();renderInspector();updateCanvasHint();
}
function fontOptions() {
  singleFonts.populate(region()?.font_id);
}
const batchFields=[['batchSizeField','font_size'],['batchSpacingField','letter_spacing'],['batchStrokeField','stroke_width']];
function batchFontOptions(){
  const state=BatchStyle.common(selectedRegions(),'font_id');
  batchFonts.populate(state.mixed?'':state.value,state.mixed?'多种字体':state.count?'选择字体':'无可编辑的普通文字');
}
function referenceStyleFields(){
  return [...$('referenceStyleOptions').querySelectorAll('input:checked')].map(input=>input.value);
}
function withTextBaseline(r){
  const layer=liveLayers.get(r.id);
  const baseline=layer&&Number.isFinite(layer.baseline)&&!r.rotation&&TextStyles.hasProse(r)
    ?layer.baseline*r.ink_height/layer.height:undefined;
  return {...r,baseline};
}
function alignmentRegions(regions,action){
  if(action==='baseline')return CanvasGeometry.baselineTargets(regions.map(withTextBaseline));
  if(action==='justify')return CanvasGeometry.paragraphLines(regions.filter(TextStyles.hasProse));
  return CanvasGeometry.alignmentTargets(regions);
}
function updateBatchAvailability(){
  const regions=selectedRegions();
  $('selectSimilarStyleBtn').disabled=busy||!BatchStyle.referenceable(region());
  const reference=regions.find(r=>r.id===styleReferenceId);
  $('styleReferenceField').disabled=busy||!regions.some(BatchStyle.referenceable);
  for(const input of $('referenceStyleOptions').querySelectorAll('input'))input.disabled=busy;
  const fields=referenceStyleFields();
  const labels={font_id:'字体 / 字重',font_size:'字号',letter_spacing:'字距',stroke_width:'笔画加粗'};
  $('styleOptionSummary').textContent='统一属性 · '+(fields.length===4?'全部':fields.map(f=>labels[f]).join('、')||'未选择');
  $('unifyStyleBtn').disabled=busy||!fields.length||!BatchStyle.referenceable(reference)||!regions.some(r=>r.id!==reference.id&&!r.locked&&BatchStyle.referenceable(r));
  const count=RegionReview.preservable(page(),regions).length;
  $('preserveSelectedBtn').disabled=busy||!count;
  $('preserveSelectedBtn').textContent=count?`保留选中原图 · ${count}`:'保留选中原图';
  $('preserveSelectedBtn').title=regions.some(r=>r.locked)?'锁定区域不参与修改':'';
  for(const id of ['batchRotationField','applyBatchRotationBtn'])
    $(id).disabled=busy||selection().length<2||!BatchStyle.targets(regions,'rotation').length;
  for(const button of $('batchAlignment').querySelectorAll('button')){
    const action=button.dataset.align;
    const targets=alignmentRegions(regions,action);
    button.disabled=busy||mode==='original'||targets.length<(button.dataset.align.startsWith('distribute')?3:2)||
      targets.some(r=>!liveLayers.has(r.id));
    button.title=mode==='original'?'请切换到重绘视图':
      action==='baseline'?'以最左侧文字为准，对齐同一行水平文字的基线':
      action==='justify'?'选择同一段的多行水平文字，末行左对齐 Ctrl+J':'按所选区域对齐，跳过锁定及保留原图区域';
  }
  for(const [id,key] of [...batchFields,['batchFontField','font_id'],['batchFontSearch','font_id'],['batchColorField','color'],['batchColorText','color']])
    $(id).disabled=busy||!BatchStyle.targets(regions,key).length;
}
function renderBatchStyles(){
  const regions=selectedRegions(),editable=BatchStyle.targets(regions,'font_size').length;
  const references=regions.filter(BatchStyle.referenceable);
  if(!references.some(r=>r.id===styleReferenceId))styleReferenceId=references.find(r=>r.id===selectedId)?.id||references[0]?.id||null;
  $('styleReferenceField').replaceChildren(...references.map(r=>new Option(`${r.text.slice(0,22)} · ${r.font_size} px`,r.id)));
  $('styleReferenceField').value=styleReferenceId||'';
  const locked=regions.filter(r=>r.locked).length,preserved=regions.filter(r=>!r.locked&&!r.enabled).length;
  $('batchScope').textContent=locked||preserved?`可编辑 ${editable}`+(locked?` · 锁定 ${locked}`:'')+(preserved?` · 保留原图 ${preserved}`:''):'';
  for(const [id,key] of batchFields){
    const state=BatchStyle.common(regions,key);$(id).value=state.count&&!state.mixed?state.value:'';
    $(id).placeholder=state.count?'多种':'无可编辑区域';
  }
  const color=BatchStyle.common(regions,'color');
  $('batchColorField').value=color.count&&!color.mixed?color.value:'#182029';
  $('batchColorField').classList.toggle('mixed-color',color.mixed);
  $('batchColorText').value=color.count&&!color.mixed?color.value:'';
  $('batchColorText').placeholder=color.count?'多种颜色':'无可编辑区域';
  batchFontOptions();updateBatchAvailability();
}
async function applyBatchStyle(key,raw,group){
  if(busy||selection().length<2)return;
  const originalProject=project,originalPage=page(),originalMutation=mutation;
  const regions=selectedRegions(),font=key==='font_id'?fonts.find(f=>f.id===raw):null;
  const result=BatchStyle.plan(regions,key,raw,font);
  if(!result.changes.length){renderBatchStyles();return;}
  if(key==='font_id'){
    // Validate the whole batch before altering any region (e.g. missing CJK glyphs).
    setBusy(true);
    try{
      const candidate=clone(page().regions);
      for(const {id,patch} of result.changes)Object.assign(candidate.find(r=>r.id===id),patch);
      await api('/api/preview',{project_id:project.id,page_id:pageId,regions:candidate});
    }catch(e){renderBatchStyles();throw e;}finally{setBusy(false);}
  }
  if(project!==originalProject||page()!==originalPage||mutation!==originalMutation){toast('页面已变化，请重新应用样式');return;}
  history(group);
  for(const {id,patch} of result.changes)Object.assign(originalPage.regions.find(r=>r.id===id),patch);
  if(key==='font_id')rememberFont(raw);
  markDirty();renderRegions();renderBatchStyles();
}
$('selectSimilarStyleBtn').onclick=()=>{
  if(busy)return;
  const ids=BatchStyle.similar(page()?.regions||[],region());
  if(ids.length<2){toast('本页没有其他相近字号的文字');return;}
  setSelection(ids);
};
$('styleReferenceField').onchange=()=>{styleReferenceId=$('styleReferenceField').value;updateBatchAvailability();};
$('referenceStyleOptions').onchange=updateBatchAvailability;
$('unifyStyleBtn').onclick=safeRun(async()=>{
  if(busy)return;
  const originalProject=project,originalPage=page(),originalMutation=mutation;
  const reference=selectedRegions().find(r=>r.id===styleReferenceId);
  const fields=referenceStyleFields();
  if(!fields.length)return;
  const result=BatchStyle.fromReference(selectedRegions(),reference,fonts.find(f=>f.id===reference?.font_id),fields);
  if(!result.changes.length){toast('所选属性已一致');return;}
  const candidate=clone(originalPage.regions);
  for(const {id,patch} of result.changes)Object.assign(candidate.find(r=>r.id===id),patch);
  setBusy(true);
  try{await api('/api/preview',{project_id:project.id,page_id:pageId,regions:candidate});}
  finally{setBusy(false);}
  if(project!==originalProject||page()!==originalPage||mutation!==originalMutation){toast('页面已变化，请重新应用样式');return;}
  history();
  for(const {id,patch} of result.changes)Object.assign(originalPage.regions.find(r=>r.id===id),patch);
  if(result.changes.some(({patch})=>'font_id' in patch))rememberFont(reference.font_id);
  markDirty();renderRegions();renderInspector();toast(`已统一 ${result.changes.length} 处文字`);
});
for(const [id,key] of batchFields)$(id).addEventListener('input',safeRun(async()=>{
  const field=$(id);if(field.value===''||field.validity.badInput||field.validity.rangeUnderflow||field.validity.rangeOverflow)return;
  await applyBatchStyle(key,field.value,id);
}));
$('batchFontSearch').oninput=batchFontOptions;
$('batchFontField').onchange=safeRun(async()=>{if($('batchFontField').value)await applyBatchStyle('font_id',$('batchFontField').value,null);});
$('batchColorField').oninput=safeRun(()=>applyBatchStyle('color',$('batchColorField').value,'batchColor'));
$('batchColorText').oninput=safeRun(()=>{const color=$('batchColorText').value.trim();if(/^#[0-9a-f]{6}$/i.test(color))return applyBatchStyle('color',color,'batchColor');});
$('batchColorText').onchange=safeRun(()=>{const color=$('batchColorText').value.trim();if(color)return applyBatchStyle('color',color,'batchColor');});
$('batchColorText').onkeydown=e=>{if(e.key==='Enter')e.currentTarget.blur();};
$('applyBatchRotationBtn').onclick=safeRun(()=>applyBatchStyle('rotation',$('batchRotationField').value,null));
$('batchRotationField').onkeydown=e=>{
  if(e.key==='Enter'&&!e.ctrlKey&&!e.metaKey&&!e.isComposing){e.preventDefault();$('applyBatchRotationBtn').click();}
};
for(const button of $('batchAlignment').querySelectorAll('button'))button.onclick=safeRun(()=>{
  if(busy||mode==='original')return;
  const targets=alignmentRegions(selectedRegions(),button.dataset.align);
  const changes=CanvasGeometry.alignSelection(targets,button.dataset.align);
  if(!changes.length)return;
  const reflow=changes.some(patch=>'justify_width' in patch);
  history();
  for(const patch of changes){
    const r=page().regions.find(r=>r.id===patch.id);
    Object.assign(r,patch,{score:null,fit_status:'edited',alternatives:[]});
    delete r.reviewed_signature;delete r.alignment_adjustment;
    if(!reflow)transformLiveRegion(r);
  }
  markDirty(!reflow);renderRegions();renderInspector();setBusy(busy);
});
function renderGeometryFields(r) {
  const rounded=v=>Math.round(v*1000)/1000;
  for(const [id,key] of [['sizeField','font_size'],['spacingField','letter_spacing'],['strokeField','stroke_width'],['xField','x'],['yField','y'],['rotationField','rotation'],['sourceRotationField','source_rotation']])
    $(id).value=['font_size','letter_spacing'].includes(key)?Math.round((r[key]||0)*100)/100:rounded(r[key]||0);
}
function renderInspector() {
  closeTextStyleMenu();
  const r=region(),count=selection().length;
  $('noSelection').hidden=!!r;$('properties').hidden=!r||count>1;
  $('multiSelection').hidden=count<2;$('selectionCount').textContent=`已选中 ${count} 个文字区域`;
  $('deleteSelected').disabled=busy||!selectedRegions().some(r=>!r.locked);
  updateBatchAvailability();
  if(count>1){renderBatchStyles();return;}
  if(!r)return;
  $('recognizeTextBtn').disabled=busy||!canRescanText(r);
  $('regionName').textContent=`区域 ${page().regions.indexOf(r)+1}`;
  renderFitStatus(r);renderReviewActions();renderColorControls();
  $('textField').value=r.text; $('originalText').textContent=`原识别：${r.original_text||'手动添加'}`;
  $('lockedField').checked=!!r.locked;
  renderGeometryFields(r);$('colorField').value=r.color;
  renderBoxFields();
  $('colorValue').textContent=r.color.toUpperCase(); $('eraseField').value=r.erase_mode||'gradient';
  $('eraseColorLabel').hidden=r.erase_mode!=='solid';$('eraseColorField').value=r.erase_color||'#ffffff';
  $('scoreText').textContent=r.score==null?'':`相似度 ${(r.score*100).toFixed(1)}`;
  $('fitNote').textContent=r.fit_note||'';
  fontOptions(); $('alternatives').replaceChildren();
  $('alternativesPanel').hidden=!r.alternatives?.length;
  for(const c of r.alternatives||[]) {
    const btn=document.createElement('button');btn.className='alternative';
    const label=document.createElement('span'); label.textContent=c.font_label;
    const value=document.createElement('small');value.textContent=c.score==null?'待重新匹配':(c.score*100).toFixed(1);btn.append(label,value);
    btn.onclick=safeRun(async()=>{if(busy)return;history();if(c.font_id!==r.font_id)pendingFontChoices.set(r,c.font_id);Object.assign(r,c);markDirty();renderInspector();drawOverlay();});
    $('alternatives').append(btn);
  }
}
function renderFitStatus(r) {
  const pending=RegionReview.pending(page(),r);
  $('fitBadge').textContent=!r.enabled?'保留原图':pending?'建议复核':r.locked?'已锁定':r.fit_status==='edited'?'已手动调整':r.score==null?'待匹配':r.score<.65?'建议复核':'已匹配';
  $('fitBadge').classList.toggle('warning',pending);
  $('scoreText').textContent=r.score==null?'':`相似度 ${(r.score*100).toFixed(1)}`;
}
function changeField(id,key,convert=v=>v) {
  $(id).addEventListener('input',()=>{
    const r=region();if(!r||busy)return; closeTextStyleMenu();const raw=$(id).type==='checkbox'?$(id).checked:$(id).value;
    const integerStyle=['font_size','letter_spacing'].includes(key);
    if($(id).type==='number'&&(raw===''||!$(id).checkValidity()&&!(integerStyle&&$(id).validity.stepMismatch&&!$(id).validity.rangeUnderflow&&!$(id).validity.rangeOverflow)))return;
    const value=convert(raw); if(typeof value==='number'&&!Number.isFinite(value))return;
    if(integerStyle)$(id).value=value;
    if(r[key]===value&&(key!=='text'||r.text_format==='inline_math')&&!(r.style_text===r.text&&r.style_runs?.some(run=>key in run)))return;
    const localStylePatch=key==='text'?TextStyles.edit(r,String(value)):
      TextStyles.clearKeys(r,[key]);
    history(['text','latex','font_size','letter_spacing','stroke_width','x','y','rotation','source_rotation'].includes(key)?id:null);r[key]=value;Object.assign(r,localStylePatch);
    if(['text','latex','font_id','font_size','letter_spacing','stroke_width','x','y','rotation','source_rotation'].includes(key)){r.score=null;r.fit_status='edited';r.alternatives=[];$('alternatives').replaceChildren();$('alternativesPanel').hidden=true;}
    if(key==='font_id'){
      r.font_label=fonts.find(f=>f.id===value)?.label||'';
      pendingFontChoices.set(r,value);
    }
    if(key==='erase_mode')$('eraseColorLabel').hidden=value!=='solid';
    if(key==='text'){
      r.text_format='inline_math';
      renderColorControls();
    }
    if(key==='color'){$('colorValue').textContent=value.toUpperCase();r.color_mode='single';r.color_source='manual';r.color_note='已统一整行颜色。';renderColorControls();}
    $('recognizeTextBtn').disabled=busy||!canRescanText(r);
    markDirty();renderRegions();renderFitStatus(r);
  });
}
changeField('textField','text',TextStyles.normalizeInput);changeField('fontField','font_id');changeField('sizeField','font_size',v=>CanvasGeometry.roundStyle(Number(v)));
changeField('spacingField','letter_spacing',v=>CanvasGeometry.roundStyle(Number(v)));changeField('xField','x',Number);changeField('yField','y',Number);
changeField('rotationField','rotation',Number);changeField('sourceRotationField','source_rotation',Number);
changeField('strokeField','stroke_width',Number);
changeField('colorField','color');changeField('lockedField','locked');changeField('eraseField','erase_mode');changeField('eraseColorField','erase_color');
$('fontSearch').oninput=fontOptions;
$('recognizeTextBtn').onclick=safeRun(async()=>{
  const r=region();
  if(busy||selection().length!==1||!canRescanText(r))return;
  await runJob('analyze_area',{region_id:r.id});
});

const boxFields=['boxXField','boxYField','boxWField','boxHField'];
function renderBoxFields(){const r=region();if(r)boxFields.forEach((id,i)=>$(id).value=Math.round(r.bbox[i]*100)/100);}
function updateBox(bbox){
  const r=region();r.bbox=bbox;delete r.source_quad;r.score=null;r.fit_status='edited';r.alternatives=[];
  $('alternatives').replaceChildren();$('alternativesPanel').hidden=true;renderFitStatus(r);renderBoxFields();
}
boxFields.forEach((id,index)=>$(id).addEventListener('input',()=>{
  if(!region()||busy||$(id).value===''||!$(id).checkValidity())return;
  const box=region().bbox.slice();box[index]=Number($(id).value);
  if(box[0]<0||box[1]<0||box[2]<3||box[3]<3||box[0]+box[2]>page().width||box[1]+box[3]>page().height)return;
  history(id);updateBox(box);markDirty();drawOverlay();
}));
function updateBoxButton() {
  updateCanvasTools();
  $('editBoxBtn').classList.toggle('primary',editingBox);
  $('editBoxBtn').setAttribute('aria-pressed',String(editingBox));
  $('editBoxBtn').textContent=editingBox?'完成擦除范围调整':'调整原字擦除范围';
}
$('sourceSection').addEventListener('toggle',()=>{
  if(!$('sourceSection').open&&editingBox){editingBox=false;updateBoxButton();drawOverlay();}
});
$('editBoxBtn').onclick=()=>{if(busy)return;cancelCanvasPointer();editingBox=!editingBox;drawingTool=null;updateBoxButton();$('boxesChk').checked=true;drawOverlay();updateCanvasHint();};

function updateCanvasHint() {
  $('canvasHint').textContent='';
}

function installLiveResult(svg) {
  const root=new DOMParser().parseFromString(svg,'image/svg+xml').documentElement;
  if(root.localName!=='svg')throw new Error('预览格式无效');
  const imported=document.importNode(root,true);
  $('liveResult').replaceChildren(imported);liveLayers.clear();
  for(const node of imported.querySelectorAll('[data-region-id]')){
    const r=page().regions.find(r=>r.id===node.dataset.regionId);
    if(r)liveLayers.set(r.id,{node,width:r.ink_width,height:r.ink_height,baseline:Number(node.dataset.baseline)});
  }
}
function transformLiveRegion(r) {
  const layer=liveLayers.get(r.id);if(!layer)return;
  layer.node.setAttribute('transform',`translate(${r.x} ${r.y}) rotate(${r.rotation||0} ${r.ink_width/2} ${r.ink_height/2}) scale(${r.ink_width/layer.width} ${r.ink_height/layer.height})`);
}
function showCanvasLayers() {
  const original=mode==='original'||peeking;
  $('sourceImage').hidden=false;
  $('liveResult').hidden=original||!$('liveResult').firstChild;
  $('resultImage').hidden=original||!!$('liveResult').firstChild;
  $('overlay').hidden=peeking||!!(textStyleContext?.previewNode||textStyleContext?.previewUrl);
  $('peekBtn').classList.toggle('active',peeking);
  // Reserve the comparison button's width so view changes never resize the canvas.
  $('peekBtn').style.visibility=mode==='original'?'hidden':'visible';
  $('peekBtn').setAttribute('aria-pressed',String(peeking));
}
function peekOriginal(value) {
  if(!page()||pointer)return;
  peeking=value;showCanvasLayers();updateCanvasHint();
}
$('peekBtn').addEventListener('pointerdown',evt=>{
  if(evt.button!==0)return;evt.preventDefault();$('peekBtn').setPointerCapture(evt.pointerId);peekOriginal(true);
});
for(const event of ['pointerup','pointercancel','lostpointercapture'])$('peekBtn').addEventListener(event,()=>peekOriginal(false));
$('peekBtn').addEventListener('keydown',evt=>{if([' ','Enter'].includes(evt.key)){evt.preventDefault();peekOriginal(true);}});
$('peekBtn').addEventListener('keyup',evt=>{if([' ','Enter'].includes(evt.key)){evt.preventDefault();peekOriginal(false);}});
$('peekBtn').addEventListener('blur',()=>peekOriginal(false));
window.addEventListener('blur',()=>{cancelCanvasPointer();peekOriginal(false);});

function rect(x,y,w,h,classes) {
  const el=document.createElementNS('http://www.w3.org/2000/svg','rect');
  for(const [key,value]of Object.entries({x,y,width:w,height:h,class:classes}))el.setAttribute(key,value);
  return el;
}
function drawOverlay() {
  const overlay=$('overlay'),chosen=new Set(selection());overlay.replaceChildren();
  if(formulaDraft&&page()===formulaDraft.page){
    const cover=rect(...formulaDraft.box,'drawing');
    cover.style.fill=$('formulaFill').value;overlay.append(cover);
    return;
  }
  if(!$('boxesChk').checked&&!drawingTool&&pointer?.type!=='marquee')return;
  const size=10*(page()?.width||1)/Math.max(1,$('sheet').getBoundingClientRect().width);
  const turn=r=>`rotate(${r.rotation||0} ${r.x+r.ink_width/2} ${r.y+r.ink_height/2})`;
  function handles(r,x,y,w,h,source=false){
    const points=source?[['nw',0,0],['n',.5,0],['ne',1,0],['e',1,.5],['se',1,1],['s',.5,1],['sw',0,1],['w',0,.5]]:
      [['nw',0,0],['ne',1,0],['se',1,1],['sw',0,1]];
    for(const [handle,fx,fy] of points){
      const dot=rect(x+w*fx-size/2,y+h*fy-size/2,size,size,source?'box-handle':'text-handle');
      dot.dataset.id=r.id;dot.dataset.handle=handle;dot.dataset.target=source?'source':'text';
      if(!source)dot.setAttribute('transform',turn(r));
      dot.style.cursor=handle+'-resize';overlay.append(dot);
    }
  }
  for(const r of page()?.regions||[]) {
    const [bx,by,bw,bh]=r.bbox,original=mode==='original'||!r.enabled;
    const box=rect(original?bx:r.x,original?by:r.y,original?bw:(r.ink_width||bw),original?bh:(r.ink_height||bh),
      `${chosen.has(r.id)?'selected':''} ${!r.enabled?'off':''} ${mode==='original'||r.locked?'read-only':''}`);
    if(!original&&r.ink_width&&r.ink_height)box.setAttribute('transform',turn(r));
    box.dataset.id=r.id;overlay.append(box);
  }
  if(pointer?.type==='brush'){
    const path=document.createElementNS('http://www.w3.org/2000/svg','polyline');
    for(const [key,value] of Object.entries({points:pointer.points.map(p=>p.join(',')).join(' '),fill:'none',stroke:'#ed945a','stroke-width':pointer.radius*2,'stroke-linecap':'round','stroke-linejoin':'round',opacity:'.6'}))path.setAttribute(key,value);
    overlay.append(path);
  }
  const r=region();
  if(editingBox&&r){
    const [x,y,w,h]=r.bbox,box=rect(x,y,w,h,'erase editable');box.dataset.id=r.id;box.dataset.handle='move';box.dataset.target='source';overlay.append(box);
    handles(r,x,y,w,h,true);
  }else if(selection().length===1&&r?.enabled&&!r.locked&&mode!=='original'&&liveLayers.has(r.id)&&r.ink_width>0&&r.ink_height>0){
    // Put the selected frame above overlapping regions, as in a slide editor.
    const box=rect(r.x,r.y,r.ink_width,r.ink_height,'selected');box.dataset.id=r.id;box.setAttribute('transform',turn(r));overlay.append(box);
    handles(r,r.x,r.y,r.ink_width,r.ink_height);
    const cx=r.x+r.ink_width/2,cy=r.y-size*2.8;
    const stem=document.createElementNS('http://www.w3.org/2000/svg','line');
    for(const [key,value]of Object.entries({x1:cx,x2:cx,y1:r.y,y2:cy,class:'rotation-stem',transform:turn(r)}))stem.setAttribute(key,value);
    const knob=document.createElementNS('http://www.w3.org/2000/svg','circle');
    for(const [key,value]of Object.entries({cx,cy,r:size*.55,class:'rotation-handle',transform:turn(r),'aria-label':'旋转文字'}))knob.setAttribute(key,value);
    knob.dataset.id=r.id;knob.dataset.handle='rotate';overlay.append(stem,knob);
  }
  if(pointer?.type==='draw')overlay.append(rect(...drawBounds(pointer,page()),'drawing'));
  if(pointer?.type==='marquee')overlay.append(rect(Math.min(pointer.sx,pointer.ex),Math.min(pointer.sy,pointer.ey),Math.abs(pointer.ex-pointer.sx),Math.abs(pointer.ey-pointer.sy),'drawing'));
  for(const guide of pointer?.guides||[]){
    const line=document.createElementNS('http://www.w3.org/2000/svg','line'),vertical=guide.axis==='x';
    for(const [key,value]of Object.entries({x1:vertical?guide.position:guide.from,y1:vertical?guide.from:guide.position,
      x2:vertical?guide.position:guide.to,y2:vertical?guide.to:guide.position,class:'snap-guide','aria-hidden':'true'}))line.setAttribute(key,value);
    overlay.append(line);
  }
  if(pointer?.type==='text-rotate'&&pointer.moved&&r){
    const cx=r.x+r.ink_width/2,cy=r.y+r.ink_height/2;
    if(pointer.rotationSnapped){
      const a=r.rotation*Math.PI/180,length=r.ink_width/2+size*3;
      const line=document.createElementNS('http://www.w3.org/2000/svg','line');
      for(const [key,value]of Object.entries({x1:cx-Math.cos(a)*length,y1:cy-Math.sin(a)*length,
        x2:cx+Math.cos(a)*length,y2:cy+Math.sin(a)*length,class:'snap-guide','aria-hidden':'true'}))line.setAttribute(key,value);
      overlay.append(line);
    }
    const label=document.createElementNS('http://www.w3.org/2000/svg','text');
    for(const [key,value]of Object.entries({x:cx+size*2,y:cy-size*4,'font-size':size*1.4,
      'stroke-width':size*.35,class:`rotation-angle ${pointer.rotationSnapped?'snapped':''}`,'aria-hidden':'true'}))label.setAttribute(key,value);
    label.textContent=`${Math.round(r.rotation*10)/10}°`;overlay.append(label);
  }
}

const zoomLevels=[.1,.25,.5,.75,1,1.25,1.5,2,3,4,6,8];
for(const factor of zoomLevels)$('zoom').add(new Option(Math.round(factor*100)+'%',String(factor)));
function stepZoom(direction){
  if(!page())return;
  const current=$('sheet').getBoundingClientRect().width/page().width;
  const target=direction>0?zoomLevels.find(v=>v>current+.001):zoomLevels.slice().reverse().find(v=>v<current-.001);
  if(target){$('zoom').value=String(target);resize();}
}
$('zoomIn').onclick=()=>stepZoom(1);
$('zoomOut').onclick=()=>stepZoom(-1);
function resize() {
  const p=page();if(!p)return;
  const viewport=$('viewport'), zoom=$('zoom').value;
  const pad=parseFloat(getComputedStyle(viewport).paddingLeft)*2;
  const scale=zoom==='fit'?Math.max(.005,Math.min((viewport.clientWidth-pad)/p.width,(viewport.clientHeight-pad)/p.height)):Number(zoom);
  $('zoomValue').textContent=Math.round(scale*100)+'%';
  $('zoomOut').disabled=scale<=zoomLevels[0];$('zoomIn').disabled=scale>=zoomLevels.at(-1);
  $('sheet').style.width=`${p.width*scale}px`;$('sheet').style.height=`${p.height*scale}px`;drawOverlay();
}
function setMode(next) {
  const p=page();
  if(next!=='original'&&(!p||(p.render_revision<0&&!previewUrl))){next='original';}
  mode=next;
  for(const b of $('viewModes').children)b.classList.toggle('active',b.dataset.mode===mode);
  showCanvasLayers();drawOverlay();updateCanvasHint();updateCanvasTools();updateBatchAvailability();
}
function position(evt) {const b=$('sheet').getBoundingClientRect();const p=page();return{x:(evt.clientX-b.left)*p.width/b.width,y:(evt.clientY-b.top)*p.height/b.height};}
$('viewport').addEventListener('pointerdown',evt=>{
  if(busy||!page()||pointer||evt.isPrimary===false||evt.button!==0||peeking)return;const pos=position(evt);
  if(drawingTool==='brush'){
    const p=page();
    if(pos.x<0||pos.y<0||pos.x>p.width||pos.y>p.height)return;
    if(!$('brushSize').checkValidity()||!$('brushSize').value)return;
    pointer={type:'brush',radius:Number($('brushSize').value)/2,points:[[pos.x,pos.y]]};
  }
  else if(drawingTool)pointer={type:'draw',tool:drawingTool,sx:pos.x,sy:pos.y,ex:pos.x,ey:pos.y};
  else if(evt.target.dataset.id){
    const {handle,target,id}=evt.target.dataset;
    if(!handle&&(evt.shiftKey||evt.ctrlKey||evt.metaKey)){select(id,true);focusCanvas();evt.preventDefault();return;}
    if(!selection().includes(id)||handle)select(id);
    const r=page().regions.find(r=>r.id===id);
    if(selection().length>1){
      const moving=selectedRegions().filter(r=>r.enabled&&!r.locked&&liveLayers.has(r.id));
      if(mode!=='original'&&moving.length){
        const boxes=moving.map(r=>CanvasGeometry.bounds(r));
        const x=Math.min(...boxes.map(b=>b.x)),y=Math.min(...boxes.map(b=>b.y));
        pointer={type:'group-move',sx:pos.x,sy:pos.y,start:{x,y,ink_width:Math.max(...boxes.map(b=>b.x+b.ink_width))-x,ink_height:Math.max(...boxes.map(b=>b.y+b.ink_height))-y},
          members:moving.map(r=>clone(r)),targets:page().regions.filter(r=>!selection().includes(r.id)&&liveLayers.has(r.id)),guides:[],moved:false};
      }
    }else if(target==='source')pointer={type:'box',handle,sx:pos.x,sy:pos.y,bbox:r.bbox.slice(),moved:false};
    else if(r.enabled&&!r.locked&&mode!=='original'){
      if(!liveLayers.has(r.id)){
        updatePreview().catch(e=>toast(e.message,true));toast('正在准备文字预览，请稍后拖动。');return;
      }
      pointer={type:handle==='rotate'?'text-rotate':handle?'text-resize':'move',handle,sx:pos.x,sy:pos.y,x:r.x,y:r.y,start:handle?clone(r):withTextBaseline(r),moved:false,
        targets:page().regions.filter(other=>liveLayers.has(other.id)).map(withTextBaseline),guides:[]};
    }
  }
  else {
    const base=(evt.shiftKey||evt.ctrlKey||evt.metaKey)?selection():[];
    setSelection(base);pointer={type:'marquee',sx:pos.x,sy:pos.y,ex:pos.x,ey:pos.y,base};
  }
  // Move keyboard focus out of the inspector so arrows/Delete act on the selection.
  focusCanvas();
  if(pointer){pointer.pointerId=evt.pointerId;clearTimeout(previewTimer);previewVersion++;$('overlay').setPointerCapture(evt.pointerId);evt.preventDefault();}
});
function moveCanvasPointer(evt) {
  if(!pointer||pointer.pointerId!==evt.pointerId)return;const pos=position(evt);
  pointer.lastEvent={pointerId:evt.pointerId,clientX:evt.clientX,clientY:evt.clientY,altKey:evt.altKey,shiftKey:evt.shiftKey};
  if(pointer.type==='brush'){
    const p=page();
    const point=[Math.max(0,Math.min(p.width,pos.x)),Math.max(0,Math.min(p.height,pos.y))];
    const last=pointer.points.at(-1);
    if(Math.hypot(point[0]-last[0],point[1]-last[1])>=1&&pointer.points.length<10000)pointer.points.push(point);
  }else if(['draw','marquee'].includes(pointer.type)){
    pointer.ex=pos.x;pointer.ey=pos.y;
    if(pointer.type==='marquee'){
      const scale=$('sheet').getBoundingClientRect().width/page().width;
      if(Math.hypot(pos.x-pointer.sx,pos.y-pointer.sy)*scale>=3)
        setSelection([...pointer.base,...CanvasGeometry.marqueeIds(page().regions,{x:pointer.sx,y:pointer.sy},pos,mode==='original')]);
    }
  }else {
    const dx=pos.x-pointer.sx,dy=pos.y-pointer.sy;if(!pointer.moved&&Math.abs(dx)+Math.abs(dy)<.5)return;
    if(!pointer.moved){history();pointer.moved=true;}
    if(pointer.type==='group-move'){
      const snapped=CanvasGeometry.snapMove(pointer.start,pointer.start.x+dx,pointer.start.y+dy,page(),
        {enabled:$('snapChk').checked&&!evt.altKey,scale:$('sheet').getBoundingClientRect().width/page().width,regions:pointer.targets});
      let mx=snapped.x-pointer.start.x,my=snapped.y-pointer.start.y;
      mx=Math.max(...pointer.members.map(r=>-page().width-r.x),Math.min(mx,...pointer.members.map(r=>page().width*2-r.x)));
      my=Math.max(...pointer.members.map(r=>-page().height-r.y),Math.min(my,...pointer.members.map(r=>page().height*2-r.y)));
      for(const start of pointer.members){const r=page().regions.find(r=>r.id===start.id);Object.assign(r,{x:start.x+mx,y:start.y+my,score:null,fit_status:'edited',alternatives:[]});transformLiveRegion(r);}
      pointer.guides=snapped.guides;
    }else if(pointer.type==='box'){
      const [x,y,w,h]=pointer.bbox,k=pointer.handle;let left=x,top=y,right=x+w,bottom=y+h;
      if(k==='move'){left=Math.max(0,Math.min(page().width-w,x+dx));top=Math.max(0,Math.min(page().height-h,y+dy));right=left+w;bottom=top+h;}
      else{if(k.includes('w'))left=Math.max(0,Math.min(right-3,x+dx));if(k.includes('e'))right=Math.min(page().width,Math.max(left+3,x+w+dx));if(k.includes('n'))top=Math.max(0,Math.min(bottom-3,y+dy));if(k.includes('s'))bottom=Math.min(page().height,Math.max(top+3,y+h+dy));}
      updateBox([left,top,right-left,bottom-top]);
    }else{
      const r=region();
      if(pointer.type==='text-rotate'){
        const result=CanvasGeometry.snapRotation(pointer.start,{x:pointer.sx,y:pointer.sy},pos,
          {enabled:$('snapChk').checked&&!evt.altKey,step:evt.shiftKey&&!evt.altKey,regions:pointer.targets});
        r.rotation=result.rotation;pointer.rotationSnapped=result.snapped;
      }
      else if(pointer.type==='text-resize')Object.assign(r,CanvasGeometry.resizeText(pointer.start,pointer.handle,dx,dy));
      else{
        const p=page(),snapped=CanvasGeometry.snapMove(pointer.start,
          Math.max(-p.width,Math.min(p.width*2,Math.round((pointer.x+dx)*2)/2)),
          Math.max(-p.height,Math.min(p.height*2,Math.round((pointer.y+dy)*2)/2)),p,
          {enabled:$('snapChk').checked&&!evt.altKey,scale:$('sheet').getBoundingClientRect().width/p.width,regions:pointer.targets});
        r.x=snapped.x;r.y=snapped.y;pointer.guides=snapped.guides;
      }
      r.x=Math.max(-page().width,Math.min(page().width*2,r.x));r.y=Math.max(-page().height,Math.min(page().height*2,r.y));
      r.fit_status='edited';r.score=null;r.alternatives=[];
      transformLiveRegion(r);renderGeometryFields(r);renderFitStatus(r);
      $('alternativesPanel').hidden=true;
    }
  }
  drawOverlay();
}
$('overlay').addEventListener('pointermove',moveCanvasPointer);
function drawBounds(drag,p){
  const clamp=(v,max)=>Math.max(0,Math.min(max,v));
  const x=clamp(Math.min(drag.sx,drag.ex),p.width),y=clamp(Math.min(drag.sy,drag.ey),p.height);
  return [x,y,clamp(Math.max(drag.sx,drag.ex),p.width)-x,clamp(Math.max(drag.sy,drag.ey),p.height)-y];
}
$('overlay').addEventListener('pointerup',evt=>{
  if(!pointer||pointer.pointerId!==evt.pointerId)return;
  let scanBounds=null,formulaBounds=null;
  if(pointer.type==='brush'){
    history();(page().retouch_strokes??=[]).push({radius:pointer.radius,points:pointer.points});markDirty();
  }else if(pointer.type==='draw') {
    const pos=position(evt);pointer.ex=pos.x;pointer.ey=pos.y;
    const box=drawBounds(pointer,page()),[x,y,w,h]=box;
    if(w>=10&&h>=8){
      if(pointer.tool==='scan')scanBounds=box;
      else if(pointer.tool==='formula')formulaBounds=box;
      else{
        history();const r={id:crypto.randomUUID().replaceAll('-','').slice(0,12),text:'请输入文字',original_text:'',bbox:box,x,y,font_id:fonts.find(f=>f.family==='Microsoft YaHei'&&f.style==='Regular')?.id||fonts[0].id,font_size:Math.max(4,Math.min(1000,CanvasGeometry.roundStyle(h))),letter_spacing:0,color:'#182029',enabled:true,locked:false,erase_mode:'gradient',score:null};
        page().regions.push(r);selectedId=r.id;selectedIds=[r.id];markDirty();renderRegions();renderInspector();$('textField').focus();$('textField').select();
      }
      drawingTool=null;showPanel('inspector','textEditPanel');
    }else if(['scan','formula'].includes(pointer.tool))toast('范围太小，请重新框选');
    else drawingTool=null;
    updateCanvasTools();
  }else if(pointer.moved)markDirty(['move','group-move','text-resize','text-rotate'].includes(pointer.type));
  pointer=null;drawOverlay();try{$('overlay').releasePointerCapture(evt.pointerId);}catch{}
  if(formulaBounds){openFormulaBox(formulaBounds);return;}
  if(scanBounds){runJob('analyze_area',{bbox:scanBounds}).catch(e=>toast(e.message,true));return;}
  if(!drawingTool&&!dirty&&page()?.regions.length)updatePreview().catch(e=>toast(e.message,true));
});
// The source cover is only an overlay until valid LaTeX and its layout are ready.
function openFormulaBox(box){
  formulaDraft={box,page:page(),mutation};
  $('formulaSource').value='';$('formulaFill').value='#ffffff';
  $('formulaBoxError').hidden=true;$('applyFormulaBox').disabled=false;
  setMode('original');$('formulaBoxDialog').showModal();$('formulaSource').focus();
}
$('formulaFill').oninput=drawOverlay;
$('cancelFormulaBox').onclick=()=>$('formulaBoxDialog').close();
$('formulaBoxDialog').addEventListener('close',()=>{formulaDraft=null;drawOverlay();});

function formulaFragments(box,regions){
  const [x,y,w,h]=box;
  return regions.filter(r=>{
    const [rx,ry,rw,rh]=r.bbox;
    return !r.locked&&rx>=x&&ry>=y&&rx+rw<=x+w&&ry+rh<=y+h;
  });
}

async function applyFormulaBox(){
  const draft=formulaDraft;
  if(!draft||busy)return;
  const error=$('formulaBoxError');
  error.hidden=true;
  try{
    let latex=$('formulaSource').value.trim();
    for(const [open,close] of [['\\[','\\]'],['\\(','\\)'],['$$','$$'],['$','$']]){
      if(latex.startsWith(open)&&latex.endsWith(close)&&latex.length>=open.length+close.length){
        latex=latex.slice(open.length,-close.length).trim();break;
      }
    }
    if(!latex)throw new Error('请输入 LaTeX 公式。');
    if(draft.page!==page()||draft.mutation!==mutation)throw new Error('页面已变化，请重新框选公式。');
    const replaced=new Set(formulaFragments(draft.box,page().regions));
    const [x,y,w,h]=draft.box;
    const r={id:crypto.randomUUID().replaceAll('-','').slice(0,12),text:'\\['+latex+'\\]',original_text:'',
      text_format:'inline_math',bbox:draft.box,x,y,font_id:fonts[0].id,font_size:64,letter_spacing:0,
      color:'#182029',enabled:true,locked:false,formula_cover:true,erase_mode:'solid',erase_color:$('formulaFill').value,
      score:null,fit_status:'edited'};
    const candidate=page().regions.filter(item=>!replaced.has(item)).concat(r);
    $('formulaSource').readOnly=true;$('formulaFill').disabled=true;
    $('applyFormulaBox').disabled=true;setBusy(true);
    try{
      const preview=await api('/api/preview',{project_id:project.id,page_id:pageId,regions:candidate,
        retouch_strokes:page().retouch_strokes||[]});
      if(!$('formulaBoxDialog').open||formulaDraft!==draft||page()!==draft.page||mutation!==draft.mutation)return;
      const ink=preview.regions.find(item=>item.id===r.id);
      if(!ink?.ink_width||!ink.ink_height)throw new Error('无法在选区内排版该公式。');
      const size=Math.min(1000,Math.floor(64*Math.min(w/ink.ink_width,h/ink.ink_height)));
      if(size<4)throw new Error('选区太小，无法容纳公式，请扩大选区。');
      r.font_size=size;
      r.x=x+(w-ink.ink_width*size/64)/2;r.y=y+(h-ink.ink_height*size/64)/2;
    }finally{
      setBusy(false);$('applyFormulaBox').disabled=false;
      $('formulaSource').readOnly=false;$('formulaFill').disabled=false;
    }
    history();page().regions=candidate;formulaDraft=null;$('formulaBoxDialog').close();
    markDirty();setSelection([r.id]);drawOverlay();
  }catch(e){if(formulaDraft===draft){error.textContent=e.message;error.hidden=false;}}
}
$('applyFormulaBox').onclick=safeRun(applyFormulaBox);

function cancelCanvasPointer(evt){
  if(!pointer||(evt&&evt.pointerId!==pointer.pointerId))return;
  const pointerId=pointer.pointerId;
  if(pointer.moved)markDirty(['move','group-move','text-resize','text-rotate'].includes(pointer.type));
  if(pointer.type==='draw'){drawingTool=null;updateCanvasTools();}
  pointer=null;drawOverlay();
  if($('overlay').hasPointerCapture(pointerId))$('overlay').releasePointerCapture(pointerId);
}
for(const event of ['pointercancel','lostpointercapture'])$('overlay').addEventListener(event,cancelCanvasPointer);
for(const event of ['keydown','keyup'])window.addEventListener(event,evt=>{
  if(['Alt','Shift'].includes(evt.key)&&['move','group-move','text-rotate'].includes(pointer?.type)&&pointer.lastEvent)
    moveCanvasPointer({...pointer.lastEvent,[evt.key==='Alt'?'altKey':'shiftKey']:evt.type==='keydown'});
});

async function runJob(kind, extra={}) {
  if(busy||!project)return;
  clearTimeout(previewTimer);previewVersion++;setBusy(true);
  try {
    await flush();
    const result=await api('/api/job',{kind,project_id:project.id,page_id:pageId,revision:project.revision,...extra});
    const before=project.pages.map(p=>({id:p.id,regions:clone(p.regions),selectedId:p.id===pageId?selectedId:null,selectedIds:p.id===pageId?selection():[]}));
    await watchJob(result.id,before);
  }catch(e){setBusy(false);$('jobBar').hidden=true;throw e;}
}
async function watchJob(id, before=null) {
  setBusy(true);$('jobBar').hidden=false;
  for(;;){
    const job=await api('/api/job');
    if(id&&job.id!==id)throw new Error('后台任务已变化，请刷新。');
    $('jobMessage').textContent=job.message;$('progress').value=job.progress||0;
    if(!job.active){
      $('jobBar').hidden=true;
      const oldSelection=selection();
      await loadProject(job.project_id,job.page_id||pageId);
      if(before)rememberJobChanges(before);
      const ids=new Set(page()?.regions.map(r=>r.id));
      const requested=job.kind==='analyze_area'&&job.status==='done'?job.result_region_ids:oldSelection;
      const chosen=(requested||[]).filter(id=>ids.has(id));
      if(!chosen.length&&job.kind!=='analyze_area'&&page()?.regions.length)chosen.push(page().regions[0].id);
      setBusy(false);setSelection(chosen);setMode('result');
      if(job.status==='error')throw new Error(job.message);
      if(job.status==='cancelled'){toast(job.message);return;}
      $('saveState').textContent='已保存';
      if(job.download)download(job.download);
      $('savedFonts').hidden=!job.editable;
      $('savedFonts').open=false;
      if(job.editable){
        const {textboxes,fonts:used}=job.editable;
        $('savedBoxCount').textContent=textboxes?`${textboxes} 个文本框 · ${used.length} 种字体`:'未导出可编辑文本框';
        $('savedFontNames').textContent=textboxes?used.join('、'):'请检查页面是否已识别，或文字是否保留了原图。';
      }
      if(job.kind==='analyze_all'&&job.completed&&$('reviewAfterBatch').checked&&RegionReview.collect(project).length){
        $('reviewScope').value='all';$('reviewCategory').value='all';
        renderReviewList();$('reviewDialog').showModal();
      }
      if(job.saved_path){$('savedPath').value=job.saved_path;$('exportDirectory').value=job.saved_directory||$('exportDirectory').value;$('savedDialog').showModal();}
      toast(['analyze_all','export','colors'].includes(job.kind)?job.message:job.warnings?.length?job.warnings.slice(0,2).join('；'):'已完成');
      return;
    }
    await new Promise(resolve=>setTimeout(resolve,450));
  }
}
function download(url){const a=document.createElement('a');a.href=url;a.download='';document.body.append(a);a.click();a.remove();}
document.addEventListener('paste', event=>{
  if(busy||pointer||event.defaultPrevented||event.target.isContentEditable||
     event.target.closest?.('input,textarea,select,dialog')||document.querySelector('dialog[open]'))return;
  const files=Array.from(event.clipboardData?.files||[]).filter(f=>/^image\/(png|jpeg|webp)$/.test(f.type));
  if(!files.length)return;
  event.preventDefault();
  upload(files).catch(e=>toast(e.message,true));
});
function pickFiles(options={}){
  if(busy||pointer)return;
  const input=$('fileInput');
  input.onchange=safeRun(()=>upload([...input.files],options));
  input.click();
}
async function upload(files,{afterPage=pageId,newProject=false}={}){
  if(!files.length||busy)return;
  let pid=newProject?null:project?.id,anchor=pid?afterPage:null,firstNew=null,imported=false;
  setBusy(true);
  $('jobBar').hidden=false;$('cancelBtn').hidden=true;$('progress').removeAttribute('value');
  try{
    await flush();
    for(const file of files){
      $('jobMessage').textContent=`正在导入 ${file.name}…`;
      const before=pid&&project?project.pages.map(p=>p.id):[];
      const query=new URLSearchParams();
      if(pid){query.set('project',pid);query.set('revision',project.revision);if(anchor)query.set('after_page',anchor);}
      const response=await fetch('/api/import'+(query.size?'?'+query.toString():''),{method:'POST',headers:{'X-Studio-Token':token,'X-Filename':encodeURIComponent(file.name)},body:file});
      const data=await response.json();if(!response.ok)throw new Error(data.error);
      const added=PageOrder.additions(before,data.pages.map(p=>p.id));
      project=data;pid=data.id;firstNew??=added[0];anchor=added.at(-1)||anchor;imported=true;
      // An old order snapshot cannot remove or reorder newly imported pages.
      // Retain all existing text-edit undo entries.
      for(const h of pageHistories.values())for(const stack of [h.undo,h.redo]){
        const keep=stack.filter(entry=>entry.type!=='page_order');stack.splice(0,stack.length,...keep);
      }
    }
    toast('导入完成');
  }finally{
    try{if(imported){await refreshProjects();await loadProject(pid,firstNew);showPanel('library','pagesPanel');}}
    finally{
      $('jobBar').hidden=true;$('cancelBtn').hidden=false;$('progress').value=0;setBusy(false);$('fileInput').value='';
      if(imported&&pageId===firstNew)focusPage();
    }
  }
}
$('welcomeImport').onclick=()=>pickFiles();
$('demoBtn').onclick=safeRun(async()=>{if(busy)return;await flush();setBusy(true);try{project=await api('/api/demo',{});await refreshProjects();await loadProject(project.id);toast('示例已加载');}finally{setBusy(false);}});
$('projectSelect').onchange=safeRun(async()=>{
  const id=$('projectSelect').value;
  if(!id||id==='new'){
    $('projectSelect').value=project?.id||'';
    if(id==='new')pickFiles({newProject:true});
    return;
  }
  if(busy)return;await flush();if(!busy)await loadProject(id);
});
$('analyzeBtn').onclick=safeRun(async()=>{const reset=!!page()?.regions.length;if(reset&&!confirm('重新识别将替换本页现有文字区域和手动修改。是否继续？'))return;await runJob('analyze',{reset});});
$('analyzeAllBtn').onclick=()=>{
  if(busy||!project)return;
  const pages=project.pages, remaining=pages.filter(p=>!pageIsProcessed(p)).length;
  $('batchDialogSummary').textContent=`共 ${pages.length} 页，${remaining} 页未完成。请选择处理方式。`;
  $('resumeBatchBtn').disabled=remaining===0;
  $('batchDialog').showModal();
};
$('closeBatch').onclick=()=>$('batchDialog').close();
$('rescanAllBtn').onclick=safeRun(async()=>{$('batchDialog').close();await runJob('analyze_all',{reset:true});});
$('resumeBatchBtn').onclick=safeRun(async()=>{$('batchDialog').close();await runJob('analyze_all');});
$('fitBtn').onclick=safeRun(async()=>{const r=region();if(r?.locked)throw new Error('请先取消「锁定样式」。');if(r&&!r.enabled)throw new Error('请先勾选「重绘此区域」。');await runJob('fit',{region_id:selectedId});});
$('fitFontBtn').onclick=safeRun(async()=>{const r=region();if(!r||r.locked||!r.enabled)throw new Error('请启用此区域并取消锁定。');await runJob('fit',{region_id:selectedId,font_ids:[r.font_id]});});
$('previewBtn').onclick=safeRun(()=>{previewAutoShow=true;return updatePreview();});
$('cancelBtn').onclick=safeRun(async()=>{await api('/api/cancel',{});$('jobMessage').textContent='正在取消，请等待当前步骤结束…';});
$('brushBtn').onclick=()=>toggleDrawingTool('brush');
$('drawBtn').onclick=()=>toggleDrawingTool('add');
$('areaScanBtn').onclick=()=>toggleDrawingTool('scan');
$('formulaBoxBtn').onclick=()=>toggleDrawingTool('formula');
$('selectBtn').onclick=()=>{if(busy)return;cancelCanvasPointer();drawingTool=null;editingBox=false;showPanel('inspector','textEditPanel');updateBoxButton();drawOverlay();updateCanvasHint();};
$('boxesChk').onchange=drawOverlay;$('zoom').onchange=resize;$('sourceImage').onload=resize;
new ResizeObserver(resize).observe($('viewport'));
for(const b of $('viewModes').children)b.onclick=safeRun(async()=>{if(busy)return;previewAutoShow=false;if(drawingTool&&b.dataset.mode!=='original'){cancelCanvasPointer();drawingTool=null;updateCanvasTools();}if(b.dataset.mode!=='original'&&!previewUrl)await updatePreview();setMode(b.dataset.mode);});
function deleteSelection(){
  const ids=selectedRegions().filter(r=>!r.locked).map(r=>r.id);if(!ids.length||busy)return;
  history();page().regions=page().regions.filter(r=>!ids.includes(r.id));markDirty();setSelection([]);
}
$('deleteRegion').onclick=deleteSelection;$('deleteSelected').onclick=deleteSelection;
async function undoRedo(reverse=false){
  if(!project||busy||pointer)return;
  editGroup=null;
  const from=reverse?redo:undo,to=reverse?undo:redo;if(!from.length)return;
  if(from.at(-1).type==='page_delete'){
    const snapshot=from.at(-1);
    if(!await setPageDeleted(snapshot.page_id,snapshot.deleted,{record:false,returnTo:snapshot.returnTo}))return;
    from.pop();pushHistory(reverse?undo:redo,{...snapshot,deleted:!snapshot.deleted});setBusy(false);return;
  }
  if(from.at(-1).type==='page_order'){
    const current=project.pages.map(p=>p.id),snapshot=from.at(-1);
    await reorderPages(snapshot.page_ids,{record:false});
    from.pop();pushHistory(to,{type:'page_order',page_ids:current});setBusy(false);focusPage();return;
  }
  if(!page())return;
  pushHistory(to,historySnapshot());const snapshot=from.pop();
  page().regions=clone(snapshot.regions);
  page().retouch_strokes=clone(snapshot.retouch_strokes||[]);
  selectedId=page().regions.some(r=>r.id===snapshot.selectedId)?snapshot.selectedId:null;
  selectedIds=(snapshot.selectedIds||[selectedId]).filter(id=>page().regions.some(r=>r.id===id));
  markDirty();renderRegions();renderInspector();setBusy(false);
}
$('undoBtn').onclick=safeRun(()=>undoRedo());$('redoBtn').onclick=safeRun(()=>undoRedo(true));
function exportOptions() {
  return {scope:document.querySelector('input[name="exportScope"]:checked').value,
          format:document.querySelector('input[name="exportFormat"]:checked').value,
          text_mode:document.querySelector('input[name="exportTextMode"]:checked').value};
}
function renderExportOptions() {
  if(!page())return;
  const {scope,format}=exportOptions(), count=scope==='all'?project.pages.length:1;
  $('exportTextOptions').hidden=format!=='pptx';
  const packed=scope==='all'&&format!=='pptx';
  const ext=packed?'zip':format;
  if(exportNameProject!==project.id){$('exportFilename').value=Array.from(project.name.replace(/[\/\\\r\n]/g,'_')).slice(0,45).join('')+'-重绘.'+ext;exportNameProject=project.id;}
  else $('exportFilename').value=$('exportFilename').value.replace(/\.(pptx|svg|png|zip|json)$/i,'')+'.'+ext;
  $('exportCurrentLabel').textContent=`第 ${project.pages.indexOf(page())+1} 页`;
  $('exportAllLabel').textContent=`共 ${project.pages.length} 页`;
  $('exportSummary').textContent=packed?`${count} 页 → ${count} 个 ${format.toUpperCase()} 文件，按页码打包为 ZIP。`:
    `${count} 页 → 1 个 ${format.toUpperCase()} 文件。`;
  $('confirmExport').textContent=`导出 ${packed?'ZIP':format.toUpperCase()}`;
}
$('exportBtn').onclick=()=>{if(busy||!page())return;renderExportOptions();$('exportError').hidden=true;$('exportDialog').showModal();};
for(const id of ['closeExport','cancelExport'])$(id).onclick=()=>$('exportDialog').close();
for(const input of document.querySelectorAll('#exportDialog input[type="radio"]'))input.onchange=renderExportOptions;
$('confirmExport').onclick=()=>submitExport();
function exportDestination(extraFormat) {
  const directory=$('exportDirectory').value.trim(),name=$('exportFilename').value.trim();
  if(!directory||!name)throw new Error('请填写保存文件夹和文件名。');
  const {scope,format}=exportOptions(),ext=extraFormat==='samples'?'zip':extraFormat==='json'?'json':scope==='all'&&['svg','png'].includes(format)?'zip':format;
  const stem=name.replace(/\.(pptx|svg|png|zip|json)$/i,'');
  const filename=stem+(extraFormat==='samples'?'-校正样本':'')+'.'+ext;
  if(!extraFormat)$('exportFilename').value=filename;
  return {directory,filename};
}
async function submitExport(extraFormat) {
  if(busy||!project||exportPending)return;exportPending=true;$('exportError').hidden=true;
  $('confirmExport').disabled=$('jsonExport').disabled=$('samplesExport').disabled=true;
  try{
    const options=exportOptions();
    if(extraFormat==='json')options.scope='all';
    if(extraFormat)options.format=extraFormat;
    options.destination=exportDestination(extraFormat);
    if(extraFormat==='samples'&&!confirm(`导出${options.scope==='all'?'全部页面':'当前页'}的校正样本？ZIP 包含改动区域的原图裁剪、文字和样式，可能含敏感信息。仅保存在所选文件夹。`))return;
    await flush();$('exportDialog').close();await runJob('export',options);
  }catch(e){
    if(!$('exportDialog').open)$('exportDialog').showModal();
    $('exportError').textContent=e.message;$('exportError').hidden=false;
  }finally{exportPending=false;$('confirmExport').disabled=$('jsonExport').disabled=$('samplesExport').disabled=busy;}
}
$('jsonExport').onclick=()=>submitExport('json');
$('samplesExport').onclick=()=>submitExport('samples');
for(const id of ['doneSaved','closeSaved'])$(id).onclick=()=>$('savedDialog').close();
$('savedPath').onclick=()=>$('savedPath').select();

let locationsRequest=0;
function highlightLocation(){
  const normalize=p=>folderState?.separator==='\\'?p?.replaceAll('\\','/').toLowerCase():p;
  const currentPath=normalize(folderState?.path);
  let current;
  for(const button of $('folderPlaces').querySelectorAll('[data-path]')){
    button.removeAttribute('aria-current');
    const target=normalize(button.dataset.path);
    if(currentPath===target||(currentPath?.startsWith(target.endsWith('/')?target:target+'/')&&button.parentNode===$('folderVolumes'))){
      if(!current||current.dataset.path.length<target.length)current=button;
    }
  }
  current?.setAttribute('aria-current','location');
}
async function refreshVolumes(){
  const request=++locationsRequest;
  $('refreshVolumes').disabled=true;
  try{
    const places=await api('/api/folders/locations',{});
    if(request!==locationsRequest)return;
    $('folderHome').dataset.path=places.home;
    $('folderDownloads').dataset.path=places.downloads;
    $('folderRoot').dataset.path=places.root||'/';
    $('folderVolumes').replaceChildren();
    for(const volume of places.volumes){
      const button=document.createElement('button');
      button.innerHTML='<svg class="ui-icon" aria-hidden="true"><use href="#i-drive"/></svg><span></span>';
      button.querySelector('span').textContent=volume.name;
      button.title=volume.path||('挂载 '+volume.name);
      if(volume.path)button.dataset.path=volume.path;
      else{
        const mount=document.createElement('small');mount.textContent='挂载';button.append(mount);
      }
      button.onclick=()=>loadFolders(volume.path,volume);
      $('folderVolumes').append(button);
    }
    highlightLocation();
  }catch(e){
    if(request===locationsRequest){$('folderError').textContent=e.message;$('folderError').hidden=false;}
  }finally{if(request===locationsRequest)$('refreshVolumes').disabled=false;}
}
async function loadFolders(path,volume) {
  const request=++folderRequest;
  for(const id of ['folderUp','folderGo','newFolder','chooseFolder'])$(id).disabled=true;
  $('folderPath').value=path||'';
  $('folderList').replaceChildren();$('folderError').hidden=true;
  try{
    if(volume&&!path){
      $('folderPlaces').inert=true;
      $('folderPath').disabled=true;
      $('folderList').textContent='正在挂载 '+volume.name+'…';
      const mounted=await api('/api/folders/mount',{id:volume.id});
      if(request!==folderRequest)return false;
      path=mounted.path;
      refreshVolumes();
    }
    const result=await api('/api/folders',{path});if(request!==folderRequest)return false;
    folderState=result;$('folderPath').value=result.path;
    $('folderList').replaceChildren();$('folderList').scrollTop=0;
    highlightLocation();
    for(const name of result.folders){
      const button=document.createElement('button');button.textContent=name;
      const sep=result.separator||'/';
      button.onclick=()=>loadFolders(result.path+(result.path.endsWith(sep)?'':sep)+name);
      $('folderList').append(button);
    }
    if(!result.folders.length){const empty=document.createElement('p');empty.className='workspace-empty';empty.textContent='无子文件夹';$('folderList').append(empty);}
    if(result.writable===false){
      $('folderError').textContent='此文件夹不可写，请选择其他文件夹。';$('folderError').hidden=false;
      return false;
    }
    $('newFolder').disabled=$('chooseFolder').disabled=false;return true;
  }catch(e){
    if(request===folderRequest){
      $('folderList').replaceChildren();$('folderError').textContent=e.message;$('folderError').hidden=false;
      if(volume)refreshVolumes();
    }
    return false;
  }finally{
    if(request===folderRequest){
      $('folderPlaces').inert=false;$('folderPath').disabled=false;$('folderGo').disabled=false;
      $('folderUp').disabled=folderState?.path===folderState?.parent;
    }
  }
}
function editFolderName(editing){
  $('folderNavigation').inert=editing;
  $('folderActions').hidden=editing;
  $('newFolderForm').hidden=!editing;
  $('folderError').hidden=true;
  if(editing){
    $('newFolderName').value='';
    $('newFolderName').focus();
  }else $('newFolder').focus();
}
$('newFolder').onclick=()=>editFolderName(true);
$('cancelNewFolder').onclick=()=>editFolderName(false);
$('folderDialog').onkeydown=e=>{
  if(e.key!=='Escape'||e.isComposing||$('newFolderForm').hidden)return;
  e.preventDefault();
  if(!$('createFolder').disabled)editFolderName(false);
};
$('newFolderForm').onsubmit=async e=>{
  e.preventDefault();
  if($('createFolder').disabled||!folderState)return;
  const field=$('newFolderName'),name=field.value.trim();
  if(!name){
    $('folderError').textContent='请输入文件夹名称。';$('folderError').hidden=false;
    field.focus();return;
  }
  const controls=[field,$('cancelNewFolder'),$('createFolder'),$('closeFolder')];
  for(const control of controls)control.disabled=true;
  try{
    const created=await api('/api/folders/create',{path:folderState.path,name});
    editFolderName(false);
    if(await loadFolders(created.path))$('chooseFolder').focus();
  }catch(error){
    $('folderError').textContent=error.message;$('folderError').hidden=false;
  }finally{
    for(const control of controls)control.disabled=false;
    if(!$('newFolderForm').hidden){field.focus();field.select();}
  }
};
$('folderPath').oninput=()=>{
  $('newFolder').disabled=$('chooseFolder').disabled||$('folderPath').value!==folderState?.path;
};
$('browseExportDir').onclick=()=>{
  editFolderName(false);
  folderState=null;$('folderVolumes').replaceChildren();$('folderDialog').showModal();
  refreshVolumes();loadFolders($('exportDirectory').value);
};
$('folderDialog').onclose=()=>{
  folderRequest++;locationsRequest++;$('folderPlaces').inert=false;$('folderPath').disabled=false;
};
$('refreshVolumes').onclick=refreshVolumes;
for(const id of ['closeFolder','cancelFolder'])$(id).onclick=()=>$('folderDialog').close();
$('folderGo').onclick=()=>loadFolders($('folderPath').value);
$('folderPath').onkeydown=e=>{if(e.key==='Enter'){e.preventDefault();loadFolders($('folderPath').value);}};
$('folderHome').onclick=()=>loadFolders('~');
$('folderDownloads').onclick=()=>loadFolders($('folderDownloads').dataset.path||'~');
$('folderRoot').onclick=()=>loadFolders($('folderRoot').dataset.path||'/');
$('folderUp').onclick=()=>loadFolders(folderState?.parent||'~');
$('chooseFolder').onclick=async()=>{if(await loadFolders($('folderPath').value)){$('exportDirectory').value=folderState.path;$('folderDialog').close();}};

function clearProject() {
  clearTimeout(saveTimer);resetPreview();dirty=false;project=null;pageId=null;selectedId=null;
  pageHistories.clear();undo=[];redo=[];historyProjectId=null;localStorage.removeItem('sharpener-project');
  $('saveState').textContent='';renderProject();
}
function renderWorkspaceList() {
  $('workspaceList').replaceChildren();
  for(const tab of $('workspaceTabs').children)tab.classList.toggle('active',tab.dataset.list===workspaceView);
  const items=workspaceView==='trash'?workspaceData.trash:workspaceData.projects;
  if(!items.length){const empty=document.createElement('p');empty.className='workspace-empty';empty.textContent=workspaceView==='trash'?'回收站为空':'没有工作区';$('workspaceList').append(empty);}
  for(const item of items){
    const row=document.createElement('div');row.className='workspace-item';
    const info=document.createElement('div'),name=document.createElement('strong'),meta=document.createElement('small');
    name.textContent=item.name;meta.textContent=`${item.pages} 页${item.id===project?.id?' · 当前打开':''}`;info.append(name,meta);
    const button=document.createElement('button');button.textContent=workspaceView==='trash'?'恢复':'删除';button.className=workspaceView==='trash'?'':'danger';button.disabled=busy;
    button.onclick=safeRun(async()=>{
      if(busy)return;const restoring=workspaceView==='trash';
      if(!restoring&&!confirm(`将工作区「${item.name}」（${item.pages} 页）移入回收站？之后可以恢复。`))return;
      await flush();setBusy(true);previewVersion++;$('workspaceError').hidden=true;
      try{
        await api(restoring?'/api/workspace/restore':'/api/workspace/trash',{id:item.id,revision:item.id===project?.id?project.revision:item.revision});
        if(!restoring&&project?.id===item.id)clearProject();
        const boot=await refreshProjects();
        if(!project&&boot.projects.length)await loadProject(restoring?item.id:boot.projects[0].id);
        workspaceData=await api('/api/workspaces',{});renderWorkspaceList();toast(restoring?'工作区已恢复':'工作区已移入回收站');
      }catch(e){$('workspaceError').textContent=e.message;$('workspaceError').hidden=false;}finally{setBusy(false);if(page()?.regions.length||page()?.retouch_strokes?.length)updatePreview().catch(e=>toast(e.message,true));}
    });
    row.append(info,button);$('workspaceList').append(row);
  }
}
$('manageWorkspacesBtn').onclick=safeRun(async()=>{
  if(busy)return;await flush();$('workspaceError').hidden=true;workspaceData=await api('/api/workspaces',{});renderWorkspaceList();$('workspaceDialog').showModal();
});
$('closeWorkspaces').onclick=()=>$('workspaceDialog').close();
for(const tab of $('workspaceTabs').children)tab.onclick=()=>{workspaceView=tab.dataset.list;renderWorkspaceList();};
$('helpBtn').onclick=()=>$('helpDialog').showModal();$('closeHelp').onclick=()=>$('helpDialog').close();
// Handle history synchronously, before the browser's native input undo.
// Search boxes and dialogs retain their ordinary browser editing behavior.
document.addEventListener('focusin',()=>{editGroup=null;});
document.addEventListener('keydown',e=>{
  const command=e.ctrlKey||e.metaKey,key=e.key.toLowerCase();
  if(textStyleContext||!command||e.altKey||e.isComposing||!['z','y'].includes(key))return;
  const target=e.target;
  if((target.closest?.('dialog')&&!target.closest?.('#reviewDialog'))||(['INPUT','TEXTAREA','SELECT'].includes(target.tagName)&&
     (!target.closest('#properties, #multiSelection')||['fontSearch','batchFontSearch'].includes(target.id))))return;
  if(!project)return;
  e.preventDefault();safeRun(()=>undoRedo(key==='y'||e.shiftKey))();
});
$('shortcutsBtn').onclick=()=>$('shortcutsDialog').showModal();
$('closeShortcuts').onclick=()=>$('shortcutsDialog').close();

function changePage(step){
  if(!page()||busy||pointer)return;
  const next=project.pages[project.pages.indexOf(page())+step];
  if(next)return selectPage(next.id);
}
function focusCanvas(){
  $('viewport').focus({preventScroll:true});
}
function cycleRegion(direction){
  const rows=page().regions;
  if(!rows.length)return;
  let index=rows.indexOf(region());
  if(index<0&&direction<0)index=0;
  const next=rows[(index+direction+rows.length)%rows.length];
  setSelection([next.id]);focusCanvas();
  $('regions').querySelector('.selected')?.scrollIntoView({block:'nearest'});
}
function editSelectedText(){
  if(selection().length!==1||!region())return;
  showPanel('inspector','textEditPanel');
  $('textField').closest('details').open=true;
  $('textField').focus();$('textField').select();
}
function duplicateSelection(){
  const rows=selectedRegions().filter(r=>r.enabled&&!r.locked);
  if(!rows.length)return;
  if(rows.length+page().regions.length>500)throw new Error('每页最多 500 个文字区域。');
  const offset=Math.max(4,Math.round(page().width/80));
  // A copy adds new ink only. Never erase or cover the source a second time.
  const copies=rows.map(r=>{
    const copy=clone(r);
    Object.assign(copy,{id:crypto.randomUUID().replaceAll('-','').slice(0,12),
      x:Math.min(page().width*2,r.x+offset),y:Math.min(page().height*2,r.y+offset),
      erase_mode:'none',score:null,fit_status:'edited',alternatives:[]});
    delete copy.initial_fit;delete copy.reviewed_signature;delete copy.alignment_adjustment;
    return copy;
  });
  history();page().regions.push(...copies);markDirty();
  setSelection(copies.map(r=>r.id));focusCanvas();
}
function moveSelection(direction,step){
  const moving=selectedRegions().filter(r=>r.enabled&&!r.locked);
  if(!moving.length||mode==='original'||peeking)return;
  history();
  for(const r of moving){
    r.fit_status='edited';r.score=null;r.alternatives=[];
    r.x=Math.max(-page().width,Math.min(page().width*2,r.x+direction[0]*step));
    r.y=Math.max(-page().height,Math.min(page().height*2,r.y+direction[1]*step));
    transformLiveRegion(r);
  }
  markDirty(true);renderInspector();drawOverlay();
}
// Resolve scope before preventing browser defaults. Native fields keep text
// selection, deletion and cursor movement, even with a slide selected.
function editorShortcut(e){
  if(e.defaultPrevented||e.isComposing||e.target.closest('dialog,#textStyleMenu')||textStyleContext)return;
  const key=e.key.toLowerCase(),command=e.ctrlKey||e.metaKey;
  if(key==='escape'&&e.target===$('textField'))return focusCanvas;
  if(key==='escape'&&pointer)return cancelCanvasPointer;
  if(busy||pointer||draggedPageId)return;
  if(command&&!e.altKey&&key==='s'){
    if(e.shiftKey)return ()=>$('exportBtn').click();
    return async()=>{if(project){await flush();toast('已保存到本机');}};
  }
  if(key==='f1')return ()=>$('shortcutsBtn').click();
  if(command&&!e.altKey&&key==='enter')return ()=>$('previewBtn').click();
  if(e.target.closest('input,textarea,select,[contenteditable]'))return;
  if(command&&e.altKey&&key==='o')return ()=>{$('zoom').value='fit';resize();};
  if(e.altKey||!project)return;
  if(command&&!e.shiftKey&&key==='m')return ()=>insertPage(false);
  if(!page())return;
  const card=e.target.closest('.page-card');
  if(command){
    if(key==='d'){
      if(card||e.shiftKey)return ()=>insertPage(true,card?.dataset.pageId||pageId);
      if(selection().length)return duplicateSelection;
    }
    if(key==='a'&&!e.shiftKey)return ()=>{
      $('boxesChk').checked=true;setSelection(page().regions.map(r=>r.id));focusCanvas();
    };
    if(key==='j'&&selection().length>1&&!e.shiftKey)return ()=>$('batchAlignment').querySelector('[data-align="justify"]').click();
    if(['+','=','-'].includes(key))return ()=>stepZoom(key==='-'?-1:1);
    return;
  }
  if(key==='pageup'||key==='pagedown')return ()=>changePage(key==='pageup'?-1:1);
  if(key==='home'||key==='end')return ()=>selectPage(project.pages.at(key==='home'?0:-1).id);
  if(e.target.closest('#pagesPanel'))return;
  if(key==='escape')return ()=>{
    peekOriginal(false);cancelCanvasPointer();drawingTool=null;editingBox=false;
    updateBoxButton();setSelection([]);focusCanvas();
  };
  if(key==='f2'||(key==='enter'&&e.target===$('viewport')))return editSelectedText;
  if(key==='tab'&&selectedId&&(e.target===$('viewport')||e.target===document.body)&&page().regions.length)
    return ()=>cycleRegion(e.shiftKey?-1:1);
  if((key==='delete'||key==='backspace')&&selection().length)return deleteSelection;
  const direction={arrowleft:[-1,0],arrowright:[1,0],arrowup:[0,-1],arrowdown:[0,1]}[key];
  if(direction&&selection().length)return ()=>moveSelection(direction,e.shiftKey?10:1);
}
document.addEventListener('keydown',e=>{
  const action=editorShortcut(e);
  if(!action)return;
  e.preventDefault();
  if(e.repeat&&!/^(Arrow|Page|Tab|[+=-])/.test(e.key))return;
  safeRun(action)();
});
window.addEventListener('beforeunload',e=>{if(dirty||saving){e.preventDefault();e.returnValue='';}});
document.addEventListener('dragover',e=>{e.preventDefault();});
document.addEventListener('drop',e=>{
  e.preventDefault();
  const files=[...e.dataTransfer.files];
  const afterPage=e.target.closest('.page-entry')?.querySelector('.page-card').dataset.pageId;
  if(files.length)safeRun(()=>upload(files,{afterPage}))();
});
safeRun(async()=>{
  const boot=await refreshProjects();const last=localStorage.getItem('sharpener-project');
  if(last&&boot.projects.some(p=>p.id===last))await loadProject(last);
  const job=await api('/api/job');if(job.active){await loadProject(job.project_id,job.page_id);await watchJob(job.id);}
})();

// Review hints are computed from current regions, including older workspaces.
function renderReviewSummary(){
  const items=RegionReview.collect(project);
  $('reviewLabel').textContent=items.length?`集中复核 · ${items.length}`:'集中复核';
  renderReviewActions();if(region())renderFitStatus(region());
  if($('reviewDialog').open)renderReviewList();
}
function renderReviewActions(){
  const r=region();if(!r)return;
  const hints=RegionReview.reasons(page(),r),pending=RegionReview.pending(page(),r);
  $('regionReviewHint').textContent=pending?hints.join(' · '):'';
  $('preserveBtn').textContent=r.enabled?'保留原图':'恢复重绘';
  $('preserveBtn').disabled=busy||!!r.locked;
  $('preserveBtn').title=r.locked?'请先取消锁定样式':'';
}
function preserveRegion(id){
  const r=page()?.regions.find(r=>r.id===id);if(!r||busy||r.locked)return;
  history();RegionReview.preserve(r);
  markDirty();renderRegions();renderInspector();setBusy(busy);
}
async function locateReview(pid,rid){
  if(busy)return;await flush();$('reviewDialog').close();
  if(pageId!==pid){resetPreview();pageId=pid;selectedId=rid;bindHistory();mode='result';renderProject();}
  else select(rid);
  showPanel('library','regionsPanel');showPanel('inspector','textEditPanel');
  $('boxesChk').checked=true;previewAutoShow=false;await updatePreview();setMode('result');
  const box=$('overlay').querySelector(`[data-id="${CSS.escape(rid)}"]`);box?.scrollIntoView({block:'center',inline:'center'});
}
function renderReviewList(){
  const items=RegionReview.queue(project,$('reviewScope').value==='all'?null:pageId,$('reviewCategory').value);
  $('reviewCount').textContent=`${items.length} 处待复核`;
  $('reviewList').replaceChildren();
  for(const item of items){
    const card=document.createElement('div');card.className='review-card';
    const title=document.createElement('strong');title.textContent=`第 ${item.pageIndex+1} 页 · ${item.region.text||item.region.latex||'公式'}`;
    const hint=document.createElement('p');hint.textContent=item.reasons.join(' · ');
    const actions=document.createElement('div');actions.className='review-actions';
    for(const [label,action] of [['定位文字','locate'],['保留原图','preserve']]){
      const button=document.createElement('button');button.textContent=label;button.disabled=busy||(action==='preserve'&&!!item.region.locked);
      button.onclick=safeRun(async()=>{
        if(action==='locate'){await locateReview(item.page.id,item.region.id);return;}
        // Keep history page-local, including actions performed from the queue.
        if(item.page.id!==pageId){await locateReview(item.page.id,item.region.id);$('reviewDialog').showModal();}
        preserveRegion(item.region.id);
      });actions.append(button);
    }
    card.append(title,hint,actions);$('reviewList').append(card);
  }
  if(!items.length){const empty=document.createElement('p');empty.className='workspace-empty';empty.textContent='暂无待复核区域';$('reviewList').append(empty);}
  const current=items.filter(item=>item.page.id===pageId&&!item.region.locked);
  $('preserveReviewPage').disabled=busy||!current.length;
  $('preserveReviewPage').textContent=`第 ${project.pages.indexOf(page())+1} 页 · ${current.length} 处保留原图`;
}
$('reviewBtn').onclick=()=>{if(busy||!project)return;renderReviewList();$('reviewDialog').showModal();};
$('reviewCategory').onchange=$('reviewScope').onchange=renderReviewList;
for(const id of ['closeReview','doneReview'])$(id).onclick=()=>$('reviewDialog').close();
$('preserveBtn').onclick=()=>{
  const r=region();if(!r||busy||r.locked)return;
  if(r.enabled)return preserveRegion(r.id);
  history();Object.assign(r,{enabled:true,preserve_original:false,fit_status:'edited'});
  delete r.reviewed_signature;
  markDirty();renderRegions();renderInspector();setBusy(busy);
};
$('preserveSelectedBtn').onclick=()=>{
  if(busy||!page())return;
  const regions=selectedRegions(),targets=RegionReview.preservable(page(),regions);
  if(!targets.length)return;
  history();targets.forEach(RegionReview.preserve);
  markDirty();renderRegions();renderInspector();setBusy(busy);
  const locked=regions.filter(r=>r.locked).length;
  toast(`已保留 ${targets.length} 处原图`+(locked?`，跳过 ${locked} 处锁定区域`:''));
};
$('preserveReviewPage').onclick=()=>{
  if(busy||!page())return;const selected=RegionReview.queue(project,pageId,$('reviewCategory').value).map(item=>item.region).filter(r=>!r.locked);if(!selected.length)return;
  history();selected.forEach(RegionReview.preserve);markDirty();renderRegions();renderInspector();toast(`本页 ${selected.length} 处已保留原图，可撤销。`);
};

function renderColorControls(){
  const r=region();if(!r)return;$('multiColorPanel').hidden=false;
  $('colorNote').textContent=r.color_note||(r.color_mode==='multi'?'已使用片段颜色。':'当前为统一颜色，可从原图提取强调色。');
  $('colorRuns').replaceChildren();
  if(r.color_mode==='multi'&&r.color_text===r.text){
    for(const [index,run] of (r.color_runs||[]).entries()){
      const label=document.createElement('label'),input=document.createElement('input'),text=document.createElement('span');
      input.type='color';input.value=run.color;input.disabled=busy||!!r.locked;
      text.textContent=Array.from(r.text).slice(run.start,run.end).join('');input.setAttribute('aria-label',`片段颜色：${text.textContent}`);
      input.oninput=()=>{if(busy||r.locked)return;history(`color-run-${index}`);run.color=input.value;r.color_source='manual';r.color_note='已手动设置片段颜色。';markDirty();renderReviewSummary();};
      label.append(input,text);$('colorRuns').append(label);
    }
  }
}
$('colorsBtn').onclick=()=>{if(!busy&&project)$('colorsDialog').showModal();};
$('closeColors').onclick=()=>$('colorsDialog').close();
for(const [id,scope] of [['colorsCurrent','current'],['colorsAll','all']])$(id).onclick=safeRun(async()=>{$('colorsDialog').close();await runJob('colors',{scope});});
$('recoverColorBtn').onclick=safeRun(async()=>{const r=region();if(!r||r.locked||!r.enabled)throw new Error('请先开启重绘并取消锁定。');await runJob('colors',{scope:'current',region_id:r.id});toast(region()?.color_note||'颜色提取完成。');});
$('singleColorBtn').onclick=()=>{const r=region();if(!r||busy||r.locked)return;history();r.color_mode='single';r.color_source='manual';r.color_note='已统一整行颜色。';markDirty();renderInspector();renderRegions();};

// Selection is captured before the context menu takes focus. Draft controls do
// not mutate the project; successful validation commits one reversible change.
let textStyleContext=null;
const spanFields={spanFont:'font_id',spanSize:'font_size',spanSpacing:'letter_spacing',spanStroke:'stroke_width'};
function closeTextStyleMenu(restore=false){
  const context=textStyleContext;textStyleContext=null;$('textStyleMenu').hidden=true;
  if(!context)return;
  clearTimeout(context.timer);
  clearSpanPreview(context);spanFonts.close();singleFonts.sync();batchFonts.sync();
  if(restore&&region()===context.region){
    $('textField').focus();$('textField').setSelectionRange(context.start16,context.end16);
  }
}
function spanFontOptions(){
  if(!textStyleContext)return;
  const r=textStyleContext.region,value=textStyleContext.draft.font_id??TextStyles.common(r,textStyleContext.start,textStyleContext.end,'font_id');
  spanFonts.populate(value,value===null?'多种':'选择字体');
}
function beginTextStyle(r,field,quickColor=false){
  const selected=TextStyles.selection(r,field.selectionStart,field.selectionEnd);
  closeTextStyleMenu();
  textStyleContext={...selected,region:r,project,page:page(),mutation,text:r.text,draft:{},version:0,quickColor};
  field.setSelectionRange(selected.start16,selected.end16);
  return textStyleContext;
}
function selectionColorDraft(){
  const r=region(),field=$('textField');
  if(!r||busy||r.locked||!r.enabled||field.selectionStart===field.selectionEnd)return false;
  const context=textStyleContext;
  if(!context?.quickColor||context.start16!==field.selectionStart||context.end16!==field.selectionEnd)
    beginTextStyle(r,field,true);
  textStyleContext.draft.color=$('selectionColor').value;
  return true;
}
$('selectionColor').oninput=()=>{if(selectionColorDraft())queueSpanPreview();};
$('applySelectionColor').onclick=safeRun(()=>{
  if(!selectionColorDraft())throw new Error('请先在文字内容中选中要着色的字。');
  return applyTextStyle();
});
function openTextStyleMenu(evt){
  const r=region(),field=$('textField');
  if(!r||busy||r.locked||!r.enabled||field.selectionStart===field.selectionEnd)return;
  evt.preventDefault();
  const selected=beginTextStyle(r,field);
  $('textStyleTitle').textContent=Array.from(r.text).slice(selected.start,selected.end).join('');
  $('spanFontSearch').value='';spanFontOptions();
  for(const [id,key] of Object.entries(spanFields))if(key!=='font_id'){
    const value=TextStyles.common(r,selected.start,selected.end,key);
    $(id).value=value??'';$(id).placeholder=value===null?'多种':'';
  }
  const color=TextStyles.common(r,selected.start,selected.end,'color');
  $('spanColor').value=color||r.color;$('spanColorText').value=color||'';$('spanColorText').placeholder=color?'#RRGGBB':'多种';
  $('spanError').hidden=true;$('textStyleMenu').hidden=false;
  const rect=field.getBoundingClientRect(),menu=$('textStyleMenu');
  const x=evt.clientX||rect.left+8,y=evt.clientY||rect.bottom;
  menu.style.left=Math.max(8,Math.min(x,innerWidth-menu.offsetWidth-8))+'px';
  menu.style.top=Math.max(8,Math.min(y,innerHeight-menu.offsetHeight-8))+'px';
  $('spanSize').focus();
}
$('textField').addEventListener('contextmenu',safeRun(openTextStyleMenu));
$('spanFontSearch').oninput=spanFontOptions;
for(const [id,key] of Object.entries(spanFields))$(id).addEventListener('input',()=>{
  if(!textStyleContext)return;
  textStyleContext.draft[key]=$(id).value;queueSpanPreview();
});
$('spanColor').oninput=()=>{if(textStyleContext){textStyleContext.draft.color=$('spanColor').value;$('spanColorText').value=$('spanColor').value;queueSpanPreview();}};
$('spanColorText').oninput=()=>{if(textStyleContext){const value=$('spanColorText').value.trim();textStyleContext.draft.color=value;if(/^#[0-9a-f]{6}$/i.test(value))$('spanColor').value=value;queueSpanPreview();}};
$('closeTextStyle').onclick=()=>closeTextStyleMenu(true);
function dismissOutsideTextStyle(evt){
  if(!textStyleContext)return;
  const inside=textStyleContext.quickColor?evt.target.closest('.selection-color'):$('textStyleMenu').contains(evt.target);
  if(!inside)closeTextStyleMenu();
}
document.addEventListener('pointerdown',dismissOutsideTextStyle,true);
document.addEventListener('focusin',dismissOutsideTextStyle);
document.addEventListener('keydown',evt=>{
  if(textStyleContext?.quickColor&&evt.key==='Escape'){evt.preventDefault();closeTextStyleMenu(true);}
});
window.addEventListener('resize',()=>closeTextStyleMenu());
$('textStyleMenu').addEventListener('keydown',evt=>{
  if(evt.key==='Escape'){evt.preventDefault();evt.stopPropagation();closeTextStyleMenu(true);}
  if(evt.key==='Enter'&&evt.target.tagName!=='SELECT'&&evt.target.tagName!=='BUTTON'){evt.preventDefault();$('applySpanStyle').click();}
});
function spanIsCurrent(context,version){
  return textStyleContext===context&&context.version===version&&project===context.project&&
    page()===context.page&&region()===context.region&&mutation===context.mutation&&
    region().text===context.text&&!region().locked;
}
function spanPatch(context,reset=false){
  const {region:r,start,end,draft}=context;
  const styles=context.quickColor?ColorRuns.apply(r,start,end,draft.color):TextStyles.apply(r,start,end,draft,{reset});
  return {...styles,
    score:null,fit_status:'edited',alternatives:[],reviewed_signature:null};
}
function clearSpanPreview(context){
  if(context.previewNode){
    context.previewNode.replaceWith(context.baseNode);
    context.previewNode=context.baseNode=null;
  }
  if(context.previewUrl){
    $('spanPreview').hidden=true;$('spanPreview').removeAttribute('src');
    URL.revokeObjectURL(context.previewUrl);context.previewUrl=null;
  }
  showCanvasLayers();
}
function spanPagePreview(context,patch,reset=false){
  // Reuse an in-flight or completed full validation for this exact draft.
  if(!reset&&context.cached?.version===context.version)return context.cached.result;
  const regions=clone(context.page.regions);
  Object.assign(regions.find(r=>r.id===context.region.id),patch);
  const result=api('/api/preview',{project_id:project.id,page_id:pageId,regions,
    retouch_strokes:clone(context.page.retouch_strokes||[])});
  if(!reset)context.cached={version:context.version,result};
  return result;
}
function spanError(context,error){
  context.cached=null;
  clearSpanPreview(context);
  if(context.quickColor){toast(error.message,true);return;}
  $('spanError').textContent=error.message;$('spanError').hidden=false;
}
function queueSpanPreview(){
  const context=textStyleContext,version=++context.version;
  clearTimeout(context.timer);context.queued=false;context.cached=null;$('spanError').hidden=true;
  context.timer=setTimeout(()=>previewTextStyle(context,version),120);
}
async function previewTextStyle(context,version){
  if(!spanIsCurrent(context,version)||context.applying)return;
  if(context.running){context.queued=true;return;}
  context.running=true;
  try{
    const patch=spanPatch(context);
    const layer=mode==='result'&&liveLayers.get(context.region.id);
    if(layer){
      const result=await api('/api/preview-region',{project_id:project.id,page_id:pageId,region:{...context.region,...patch}});
      if(!spanIsCurrent(context,version)||context.applying)return;
      const group=new DOMParser().parseFromString(result.svg,'image/svg+xml').documentElement.firstElementChild;
      if(group?.localName!=='g'||group.dataset.regionId!==context.region.id)throw new Error('局部预览格式无效');
      clearSpanPreview(context);
      context.baseNode=liveLayers.get(context.region.id)?.node;
      if(!context.baseNode)return;
      context.previewNode=document.importNode(group,true);
      context.baseNode.replaceWith(context.previewNode);
    }else{
      // Original view or a missing text layer needs the full background repair.
      const result=await spanPagePreview(context,patch);
      if(!spanIsCurrent(context,version)||context.applying)return;
      clearSpanPreview(context);
      context.previewUrl=URL.createObjectURL(new Blob([result.svg],{type:'image/svg+xml'}));
      $('spanPreview').src=context.previewUrl;$('spanPreview').hidden=false;
    }
    showCanvasLayers();
  }catch(error){
    if(spanIsCurrent(context,version)&&!context.applying)spanError(context,error);
  }finally{
    context.running=false;
    if(context.queued&&textStyleContext===context){
      context.queued=false;
      previewTextStyle(context,context.version);
    }
  }
}
async function applyTextStyle(reset=false){
  const context=textStyleContext;
  if(!context||busy)return;
  const version=context.version;
  if(!spanIsCurrent(context,version)){closeTextStyleMenu();return;}
  const r=context.region;
  clearTimeout(context.timer);
  if(!reset&&!Object.keys(context.draft).length){closeTextStyleMenu(true);return;}
  let patch,result;
  try{
    patch=spanPatch(context,reset);
    $('spanError').hidden=true;context.applying=true;setBusy(true);
    $('applySpanStyle').disabled=true;$('resetSpanStyle').disabled=true;
    result=await spanPagePreview(context,patch,reset);
  }catch(error){
    if(spanIsCurrent(context,version))spanError(context,error);
    return;
  }finally{
    if(context.applying){
      context.applying=false;setBusy(false);
      $('applySpanStyle').disabled=false;$('resetSpanStyle').disabled=false;
      if(context.version!==version&&spanIsCurrent(context,context.version))queueSpanPreview();
    }
  }
  if(!spanIsCurrent(context,version))return;
  const font=context.draft.font_id;
  if(!reset&&font&&font!==TextStyles.common(r,context.start,context.end,'font_id'))rememberFont(font);
  history();Object.assign(r,patch);closeTextStyleMenu(!context.quickColor);
  markDirty(false,result);renderRegions();renderColorControls();renderFitStatus(r);
}
$('applySpanStyle').onclick=safeRun(()=>applyTextStyle());
$('resetSpanStyle').onclick=safeRun(()=>applyTextStyle(true));
