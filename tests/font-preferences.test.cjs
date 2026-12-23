const {test}=require('node:test');
const assert=require('node:assert/strict');
const {create}=require('../src/ai_text_sharpener/web/font-preferences.js');
const fonts='ABCDEFGHIJK'.split('').map(id=>({id,label:'Face '+id}));
const choices=(prefs,group='frequent',catalog=fonts)=>prefs.choices(catalog,group).map(f=>f.id).join('');
const storage=()=>({getItem(){return this.value;},setItem(key,value){this.value=value;}});

test('recents deduplicate by face, keep six, and do not count a one-off as frequent',()=>{
  const prefs=create(storage());
  for(const id of 'ABCDEFGC')prefs.remember(id);
  assert.equal(choices(prefs,'recent'),'CGFEDB');
  assert.equal(choices(prefs),'C');
});
test('manual pins persist before frequent faces, exclude duplicates, and are independent of recents',()=>{
  const disk=storage(),prefs=create(disk);
  for(const id of 'ABAABCC')prefs.remember(id);
  prefs.toggle('F');prefs.toggle('B');
  const restored=create(disk);
  assert.equal(choices(restored),'FBAC');
  assert.equal(choices(restored,'recent'),'CBA');
  restored.toggle('B');restored.toggle('F');
  assert.equal(choices(create(disk)),'ACB');
  assert.equal(choices(restored,'frequent',fonts.slice(1)),'CB');
});
test('automatic choices adapt to the last 60 selections without expiring pins',()=>{
  const disk=storage(),prefs=create(disk);
  prefs.toggle('G');
  for(const id of 'AABBCDEFGHIJK')prefs.remember(id);
  for(let i=0;i<60;i++)prefs.remember('H');
  assert.equal(choices(prefs),'GH');assert.equal(choices(prefs,'recent'),'H');
  assert.equal(JSON.parse(disk.value).history.length,60);
});
test('unknown fonts and corrupt or blocked browser storage do not break the controls',()=>{
  for(const disk of [{value:'bad JSON',getItem(){return this.value;}},
      {getItem(){return '{"history":[null,7,"missing"],"pinned":"oops"}';}},
      {getItem(){throw Error();},setItem(){throw Error();}}]){
    const prefs=create(disk);
    assert.equal(choices(prefs,'recent'),'');assert.equal(choices(prefs),'');
    prefs.remember('A');prefs.toggle('B');
    assert.equal(choices(prefs,'recent'),'A');assert.equal(choices(prefs),'B');
  }
});
