const {test}=require('node:test');
const assert=require('node:assert/strict');
const fs=require('node:fs');
const vm=require('node:vm');
const TextStyles=require('../src/ai_text_sharpener/web/text-styles.js');
const app=fs.readFileSync(require('node:path').join(__dirname,'../src/ai_text_sharpener/web/app.js'),'utf8');
const body=app.slice(app.indexOf('async function applyTextStyle('),app.indexOf("$('applySpanStyle').onclick="));

function harness(){
 const r={id:'r',text:'HHH',font_id:'regular',font_size:32,letter_spacing:0,stroke_width:0,color:'#123456',enabled:true};
 const page={id:'p',regions:[r]},project={id:'project',pages:[page]};
 const elements={},calls={undo:[],dirty:0};let resolve,reject;
 const pending=new Promise((yes,no)=>{resolve=yes;reject=no;});
 const state={TextStyles,project,pageId:'p',busy:false,mutation:0,
  textStyleContext:{region:r,project,page,mutation:0,text:r.text,start:1,end:2,draft:{font_size:64,color:'#cc2233'}},
  page:()=>page,region:()=>r,clone:structuredClone,
  $:id=>elements[id]??(elements[id]={hidden:true}),
  api:async(url,data)=>{calls.request=structuredClone(data);return pending;},
  setBusy:value=>state.busy=value,
  history:()=>calls.undo.push(structuredClone(r)),markDirty:()=>calls.dirty++,
  closeTextStyleMenu:()=>state.textStyleContext=null,
  renderRegions(){},renderColorControls(){},renderFitStatus(){},
 };
 vm.createContext(state);vm.runInContext(body,state);
 return {state,r,page,calls,elements,resolve,reject};
}
test('menu validates candidate then commits a single reversible change',async()=>{
 const h=harness(),before=structuredClone(h.r),action=h.state.applyTextStyle();
 assert.deepEqual(h.r,before);assert.equal(h.calls.undo.length,0);
 assert.equal(h.calls.request.regions[0].style_runs[0].font_size,64);
 h.resolve({});await action;
 assert.equal(h.r.style_runs[0].font_size,64);assert.equal(h.calls.undo.length,1);
 assert.deepEqual(h.calls.undo[0],before);assert.equal(h.calls.dirty,1);assert.equal(h.state.busy,false);
});
test('missing font error leaves data and undo unchanged and keeps menu open',async()=>{
 const h=harness(),before=structuredClone(h.r),action=h.state.applyTextStyle();
 h.reject(new Error('所选字体缺少字符'));await action;
 assert.deepEqual(h.r,before);assert.equal(h.calls.undo.length,0);assert.ok(h.state.textStyleContext);
 assert.equal(h.elements.spanError.textContent,'所选字体缺少字符');assert.equal(h.state.busy,false);
});
for(const [name,change] of [
 ['menu closed',h=>h.state.textStyleContext=null],
 ['another edit',h=>h.state.mutation++],
 ['project replaced',h=>h.state.project={...h.state.project}],
 ['region locked',h=>h.r.locked=true],
])test(`late preview cannot apply after ${name}`,async()=>{
 const h=harness(),action=h.state.applyTextStyle();change(h);const before=structuredClone(h.r);
 h.resolve({});await action;assert.deepEqual(h.r,before);assert.equal(h.calls.undo.length,0);assert.equal(h.state.busy,false);
});
