const {test}=require('node:test');
const assert=require('node:assert/strict');
const fs=require('node:fs');
const vm=require('node:vm');
const TextStyles=require('../src/ai_text_sharpener/web/text-styles.js');
const app=fs.readFileSync(require('node:path').join(__dirname,'../src/ai_text_sharpener/web/app.js'),'utf8');
// Exercise the menu's real listeners with a controllable debounce clock and
// individually resolvable preview requests. No DOM, fonts or running Studio needed.
const body=app.slice(app.indexOf('function showCanvasLayers('),app.indexOf('function peekOriginal('))+
 app.slice(app.indexOf('const spanFields='),app.indexOf("$('applySpanStyle').onclick="));
const settle=()=>new Promise(resolve=>setImmediate(resolve));

function harness(){
 const r={id:'r',text:'HHH',font_id:'regular',font_size:32,letter_spacing:0,stroke_width:0,color:'#123456',enabled:true};
 const page={id:'p',regions:[r],retouch_strokes:[{radius:4,points:[[8,2]]}]},project={id:'project',pages:[page]};
 const elements={},calls={undo:[],dirty:0,fonts:[],requests:[]},timers=new Set(),urls=new Map();
 const $=id=>elements[id]??(elements[id]={
  hidden:true,style:{},classList:{toggle(){}},focus(){},setSelectionRange(){},setAttribute(){},
  removeAttribute(name){delete this[name];},
  addEventListener(event,fn){this['on'+event]=fn;},
 });
 const state={TextStyles,ColorRuns:require('../src/ai_text_sharpener/web/color-runs.js'),project,pageId:'p',busy:false,mutation:0,mode:'original',peeking:false,liveLayers:new Map(),
  textStyleContext:null,innerWidth:1280,innerHeight:720,
  page:()=>page,region:()=>r,clone:structuredClone,
  $,safeRun:fn=>fn,window:{addEventListener(){}},document:{addEventListener(){},importNode:node=>node},
  spanFonts:{close(){},populate(){}},singleFonts:{sync(){}},batchFonts:{sync(){}},rememberFont:id=>calls.fonts.push(id),
  setTimeout:fn=>{timers.add(fn);return fn;},clearTimeout:fn=>timers.delete(fn),
  Blob,URL:{createObjectURL:blob=>{const url='blob:'+calls.requests.length;urls.set(url,blob);return url;},
   revokeObjectURL:url=>urls.delete(url)},
  api:(url,data)=>new Promise((resolve,reject)=>calls.requests.push({url,body:structuredClone(data),resolve,reject})),
  setBusy:value=>state.busy=value,
  history:()=>calls.undo.push(structuredClone(r)),markDirty:()=>{state.mutation++;calls.dirty++;},
  renderRegions(){},renderColorControls(){},renderFitStatus(){},
 };
 vm.createContext(state);vm.runInContext(body,state);
 Object.assign($('textField'),{selectionStart:1,selectionEnd:2,getBoundingClientRect:()=>({left:100,bottom:200})});
 $('textField').oncontextmenu({preventDefault(){}});
 function input(id,value){$(id).value=value;$(id).oninput();}
 function tick(){for(const fn of [...timers]){timers.delete(fn);fn();}}
 return {state,r,page,calls,elements,$,tick,input,urls};
}
test('menu validates candidate then commits a single reversible change',async()=>{
 const h=harness(),before=structuredClone(h.r);
 h.input('spanSize','64');h.input('spanColor','#cc2233');
 const action=h.state.applyTextStyle();
 assert.deepEqual(h.r,before);assert.equal(h.calls.undo.length,0);
 assert.equal(h.calls.requests[0].body.regions[0].style_runs[0].font_size,64);
 h.calls.requests[0].resolve({svg:'<svg/>',regions:[]});await action;
 assert.equal(h.r.style_runs[0].font_size,64);assert.equal(h.calls.undo.length,1);
 assert.deepEqual(h.calls.undo[0],before);assert.equal(h.calls.dirty,1);assert.equal(h.state.busy,false);
 h.tick();assert.equal(h.calls.requests.length,1,'Apply stops pending draft previews');
});
test('missing font error leaves data and undo unchanged and keeps menu open',async()=>{
 const h=harness(),before=structuredClone(h.r);h.input('spanFont','missing');
 const action=h.state.applyTextStyle();
 h.calls.requests[0].reject(new Error('所选字体缺少字符'));await action;
 assert.deepEqual(h.r,before);assert.equal(h.calls.undo.length,0);assert.ok(h.state.textStyleContext);
 assert.equal(h.elements.spanError.textContent,'所选字体缺少字符');assert.equal(h.state.busy,false);
 assert.deepEqual(h.calls.fonts,[]);
});
for(const [name,change] of [
 ['menu closed',h=>h.state.textStyleContext=null],
 ['another edit',h=>h.state.mutation++],
 ['project replaced',h=>h.state.project={...h.state.project}],
 ['region locked',h=>h.r.locked=true],
])test(`late preview cannot apply after ${name}`,async()=>{
 const h=harness();h.input('spanSize','64');
 const action=h.state.applyTextStyle();change(h);const before=structuredClone(h.r);
 h.calls.requests[0].resolve({svg:'<svg/>',regions:[]});await action;
 assert.deepEqual(h.r,before);assert.equal(h.calls.undo.length,0);assert.equal(h.state.busy,false);
});

test('span inputs preview only the selection without persisting or recording font usage',async()=>{
 const h=harness(),before=structuredClone(h.page);
 h.input('spanSize','40');h.input('spanSize','48');h.input('spanSpacing','3');
 h.input('spanStroke','0.2');h.input('spanFont','bold');h.input('spanColorText','#ab1234');
 assert.equal(h.calls.requests.length,0);
 h.tick();assert.equal(h.calls.requests.length,1);assert.equal(h.state.busy,false);
 const {url,body,resolve}=h.calls.requests[0];
 assert.equal(url,'/api/preview');
 assert.deepEqual(body.retouch_strokes,h.page.retouch_strokes);
 assert.deepEqual(body.regions[0].style_runs,[
  {start:1,end:2,font_size:48,font_id:'bold',letter_spacing:3,stroke_width:.2},
 ]);
 const colors=[0,1,2].map(index=>TextStyles.common(body.regions[0],index,index+1,'color'));
 assert.deepEqual(colors,['#123456','#ab1234','#123456']);
 const result={svg:'<svg/>',regions:[{id:'r',ink_width:300}]};
 resolve(result);await settle();
 assert.equal(h.$('spanPreview').hidden,false);
 assert.equal(await h.urls.get(h.$('spanPreview').src).text(),result.svg);
 assert.deepEqual(h.page,before);
 assert.equal(h.calls.dirty,0);assert.deepEqual(h.calls.undo,[]);assert.deepEqual(h.calls.fonts,[]);
 await h.state.applyTextStyle();
 assert.equal(h.calls.requests.length,1,'An unchanged full preview is already validated');
 assert.deepEqual(h.r.style_runs,body.regions[0].style_runs);
 assert.deepEqual(h.calls.fonts,['bold']);assert.equal(h.calls.dirty,1);assert.deepEqual(h.calls.undo,before.regions);
 assert.equal(h.$('spanPreview').hidden,true);assert.equal(h.urls.size,0);
});

test('Escape restores the original canvas and a delayed response cannot re-open the preview',async()=>{
 const h=harness(),before=structuredClone(h.page);
 h.input('spanColor','#cc2233');h.tick();
 h.calls.requests[0].resolve({svg:'<svg/>',regions:[]});await settle();
 assert.equal(h.$('spanPreview').hidden,false);
 h.input('spanFont','medium');h.tick();
 h.$('textStyleMenu').onkeydown({key:'Escape',preventDefault(){},stopPropagation(){}});
 assert.equal(h.$('spanPreview').hidden,true);assert.equal(h.urls.size,0);
 h.calls.requests[1].resolve({svg:'<svg/>',regions:[]});await settle();
 assert.equal(h.$('spanPreview').hidden,true);assert.equal(h.urls.size,0);
 assert.equal(h.state.mode,'original');assert.deepEqual(h.page,before);
 assert.equal(h.calls.dirty,0);assert.deepEqual(h.calls.undo,[]);assert.deepEqual(h.calls.fonts,[]);
});

test('Apply during a full preview reuses its request and commits only once',async()=>{
 const h=harness(),before=structuredClone(h.r);
 h.input('spanFont','bold');h.tick();
 const action=h.state.applyTextStyle();
 assert.equal(h.calls.requests.length,1);assert.equal(h.state.busy,true);
 assert.deepEqual(h.r,before);assert.deepEqual(h.calls.fonts,[]);
 h.calls.requests[0].resolve({svg:'<svg/>',regions:[]});await action;await settle();
 assert.equal(h.r.style_runs[0].font_id,'bold');assert.deepEqual(h.calls.undo,[before]);
 assert.deepEqual(h.calls.fonts,['bold']);assert.equal(h.calls.dirty,1);
 assert.equal(h.$('spanPreview').hidden,true);assert.equal(h.urls.size,0);assert.equal(h.state.busy,false);
});

test('invalid input removes a previous preview and stale responses never repaint the draft',async()=>{
 const h=harness(),before=structuredClone(h.page);
 h.input('spanSize','50');h.tick();
 h.calls.requests[0].resolve({svg:'<svg/>',regions:[]});await settle();
 assert.equal(h.$('spanPreview').hidden,false);
 h.input('spanColorText','#ab');h.tick();await settle();
 assert.equal(h.calls.requests.length,1);assert.equal(h.$('spanPreview').hidden,true);
 h.input('spanColorText','#abcd12');h.tick();
 h.input('spanSize','70');
 h.calls.requests[1].resolve({svg:'<svg/>',regions:[]});await settle();
 assert.equal(h.$('spanPreview').hidden,true,'An older response cannot draw during the next debounce');
 h.tick();h.calls.requests[2].reject(new Error('预览失败'));await settle();
 assert.equal(h.$('spanError').textContent,'预览失败');
 assert.ok(h.state.textStyleContext);assert.deepEqual(h.page,before);assert.deepEqual(h.calls.undo,[]);
});

test('redrawn view previews just the selected layer, coalesces edits and restores on close',async()=>{
 const h=harness(),before=structuredClone(h.page);
 function layer(label){
  return {label,dataset:{regionId:h.r.id},localName:'g',replaceWith(next){visible=next;}};
 }
 const base=layer('original');
 let visible=base;
 h.state.mode='result';
 h.state.liveLayers.set(h.r.id,{node:base});
 h.state.DOMParser=class {
  parseFromString(svg){return {documentElement:{firstElementChild:layer(svg)}};}
 };
 h.input('spanSize','40');h.tick();
 const first=h.calls.requests[0];
 assert.equal(first.url,'/api/preview-region');assert.equal(first.body.region.style_runs[0].font_size,40);
 assert.ok(!('regions' in first.body));assert.equal(h.state.busy,false);
 h.input('spanSize','50');h.tick();h.input('spanSize','60');h.tick();
 assert.equal(h.calls.requests.length,1);
 first.resolve({svg:'obsolete'});await settle();assert.equal(visible,base);
 assert.equal(h.calls.requests.length,2);assert.equal(h.calls.requests[1].body.region.style_runs[0].font_size,60);
 h.calls.requests[1].resolve({svg:'current'});await settle();
 assert.equal(visible.label,'current');assert.equal(h.$('overlay').hidden,true);
 h.$('closeTextStyle').onclick();assert.equal(visible,base);assert.equal(h.$('overlay').hidden,false);
 assert.deepEqual(h.page,before);assert.deepEqual(h.calls.undo,[]);assert.equal(h.calls.dirty,0);
});

test('clear style validates the reset and does not commit the cached font draft',async()=>{
 const h=harness();
 Object.assign(h.r,TextStyles.apply(h.r,1,2,{font_size:48}));
 const before=structuredClone(h.r);
 h.input('spanFont','bold');h.tick();
 h.calls.requests[0].resolve({svg:'<svg/>',regions:[]});await settle();
 const reset=h.state.applyTextStyle(true);
 assert.deepEqual(h.calls.requests[1].body.regions[0].style_runs,[]);
 h.calls.requests[1].resolve({svg:'<svg/>',regions:[]});await reset;
 assert.deepEqual(h.r.style_runs,[]);assert.deepEqual(h.calls.undo,[before]);
 assert.equal(h.calls.dirty,1);assert.deepEqual(h.calls.fonts,[]);assert.equal(h.urls.size,0);
});


test('selection color picker previews without writing and uses the same validated result on apply',async()=>{
 const h=harness(),before=structuredClone(h.r);
 h.state.closeTextStyleMenu();
 h.input('selectionColor','#ee2200');h.tick();
 assert.deepEqual(h.r,before);
 const preview=h.calls.requests[0];
 assert.equal(preview.body.regions[0].color_runs[1].color,'#ee2200');
 preview.resolve({svg:'<svg/>',regions:[]});await settle();
 assert.equal(h.$('spanPreview').hidden,false);assert.equal(h.calls.undo.length,0);
 await h.$('applySelectionColor').onclick();
 assert.equal(h.calls.requests.length,1);assert.equal(h.r.color_runs[1].color,'#ee2200');
 assert.deepEqual(h.calls.undo,[before]);assert.equal(h.$('spanPreview').hidden,true);
});

test('edits made while validating Apply supersede it and get a fresh preview',async()=>{
 const h=harness(),before=structuredClone(h.r);
 h.input('spanSize','52');
 const action=h.state.applyTextStyle();
 h.input('spanSize','60');h.tick();
 h.calls.requests[0].resolve({svg:'<svg/>',regions:[]});await action;
 assert.deepEqual(h.r,before);assert.equal(h.calls.undo.length,0);
 h.tick();assert.equal(h.calls.requests[1].body.regions[0].style_runs[0].font_size,60);
 h.calls.requests[1].resolve({svg:'<svg/>',regions:[]});await settle();
 assert.equal(h.$('spanPreview').hidden,false);
});
