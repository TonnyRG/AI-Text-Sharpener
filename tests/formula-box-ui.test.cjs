const {test} = require('node:test');
const assert = require('node:assert/strict');
const vm = require('node:vm');
const fs = require('node:fs');

const source = fs.readFileSync(require.resolve('../src/ai_text_sharpener/web/app.js'), 'utf8');
const code = source.slice(source.indexOf('function formulaFragments('), source.indexOf("$('applyFormulaBox').onclick"));
function editor() {
  const original = [
    {id:'subscript', bbox:[20, 30, 18, 12]},
    {id:'denominator', bbox:[40, 54, 28, 18]},
    {id:'adjacent', bbox:[160, 25, 40, 35]},
  ];
  const page = {regions:[...original]};
  const fields = {
    formulaSource:{value:String.raw`\[\frac{a}{b}\]`}, formulaFill:{value:'#ffeebb'},
    formulaBoxError:{}, applyFormulaBox:{}, formulaBoxDialog:{open:true,close(){this.open=false;}},
  };
  const events = [];
  const ctx = vm.createContext({
    $:id=>fields[id], page:()=>page, pageId:'page', project:{id:'workspace'}, fonts:[{id:'font'}],
    formulaDraft:{box:[10,20,140,75],page,mutation:1}, busy:false, mutation:1,
    crypto:{randomUUID:()=> 'abc-123'}, history:()=>events.push('history'),
    setBusy:b=>{ctx.busy=b;}, markDirty:()=>events.push('dirty'), setSelection(){}, drawOverlay(){},
    api:async(path,body)=>{
      assert.equal(path,'/api/preview');events.push('preview');
      return {regions:[{id:body.regions.at(-1).id,ink_width:280,ink_height:140}]};
    },
  });
  vm.runInContext(code,ctx);
  return {apply:()=>vm.runInContext('applyFormulaBox()',ctx),page,fields,ctx,events,original};
}
test('one authored formula replaces only selected fragments, centered and sized inside its cover',async()=>{
  const e=editor();await e.apply();
  assert.deepEqual(e.events,['preview','history','dirty']);
  assert.equal(e.page.regions.length,2);
  assert.equal(e.page.regions[0],e.original[2]);
  const r=e.page.regions[1];
  assert.equal(r.text,String.raw`\[\frac{a}{b}\]`);
  assert.equal(r.erase_color,'#ffeebb');assert.equal(r.erase_mode,'solid');
  assert.deepEqual([r.x,r.y,r.font_size],[10,22.5,32]);
});
test('crossing and locked OCR objects survive replacement without blocking the formula',async()=>{
  const e=editor();
  e.original[0].bbox=[0,28,45,20];e.original[1].locked=true;
  await e.apply();
  assert.deepEqual(e.page.regions.slice(0,3),e.original);
  assert.equal(e.page.regions.at(-1).formula_cover,true);
  assert.deepEqual(e.events,['preview','history','dirty']);
});
test('invalid input and cancellation during layout preserve the draft page',async()=>{
  for(const change of [
    e=>{e.fields.formulaSource.value='';},
    e=>{e.ctx.api=async()=>{throw new Error('invalid LaTeX');};},
    e=>{e.ctx.api=async()=>{e.fields.formulaBoxDialog.close();return {regions:[]};};},
  ]){
    const e=editor();change(e);await e.apply();
    assert.deepEqual(e.page.regions,e.original);assert.ok(!e.events.includes('history'));
    if(e.fields.formulaBoxDialog.open)assert.ok(e.fields.formulaBoxError.textContent);
  }
});
