const {test}=require('node:test');
const assert=require('node:assert/strict');
const Styles=require('../src/ai_text_sharpener/web/text-styles.js');
const Batch=require('../src/ai_text_sharpener/web/batch-style.js');
const Geometry=require('../src/ai_text_sharpener/web/canvas-geometry.js');
test('paragraph alignment skips authored math-only rows but retains literal OCR and inline prose',()=>{
  const text=' \\[x\\]  \\(y\\) ';
  assert.equal(Styles.hasProse({text,text_format:'inline_math'}),false);
  assert.equal(Styles.hasProse({text,original_text:text}),true);
  assert.equal(Styles.hasProse({text:'值为'+text,original_text:text}),true);
});
const base=()=>({id:'r',text:'中文 Hello',font_id:'regular',font_size:32,letter_spacing:0,stroke_width:0,color:'#123456',enabled:true});

test('overlapping edits merge without altering other attributes or characters',()=>{
 const r=base(),before=structuredClone(r);
 Object.assign(r,Styles.apply(r,0,2,{font_size:40.5,color:'#ff0000'}));
 Object.assign(r,Styles.apply(r,1,4,{stroke_width:.4,font_id:'medium'}));
 assert.equal(Styles.common(r,0,1,'font_size'),41);
 assert.equal(Styles.common(r,1,2,'font_size'),41);
 assert.equal(Styles.common(r,2,4,'font_size'),32);
 assert.equal(Styles.common(r,1,4,'font_id'),'medium');
 assert.equal(Styles.common(r,4,8,'font_id'),'regular');
 assert.equal(Styles.common(r,0,2,'color'),'#ff0000');
 assert.equal(r.font_size,before.font_size);assert.equal(r.text,before.text);
 const reset=Styles.apply(r,1,2,{font_size:80}, {reset:true});Object.assign(r,reset);
 assert.equal(Styles.common(r,0,1,'font_size'),41);
 assert.equal(Styles.common(r,1,2,'font_size'),32);
 assert.equal(Styles.common(r,1,2,'color'),r.color);
});
test('edits preserve unaffected ranges and inherit the replaced style',()=>{
 const r=base();Object.assign(r,Styles.apply(r,3,8,{font_size:50,color:'#ff0000'}));
 const text='中文 Hi';Object.assign(r,Styles.edit(r,text),{text});
 assert.equal(Styles.common(r,3,5,'font_size'),50);
 assert.equal(Styles.common(r,3,5,'color'),'#ff0000');
 assert.equal(Styles.common(r,0,2,'font_size'),32);
 const next='新'+r.text;Object.assign(r,Styles.edit(r,next),{text:next});
 assert.equal(Styles.common(r,4,6,'font_size'),50);
 assert.equal(Styles.common(r,0,1,'font_size'),32);
});
test('Unicode selections use code points and protect complete graphemes and formulas',()=>{
 let r={...base(),text:'A😀e\u0301B'};
 assert.deepEqual(Styles.selection(r,2,4),{start:1,end:4,start16:1,end16:5});
 r={...base(),text:String.raw`中\[w_C\]文`,text_format:'inline_math'};
 const x=Styles.selection(r,4,5);assert.equal(r.text.slice(x.start16,x.end16),String.raw`\[w_C\]`);
 r.original_text=r.text;delete r.text_format;
 assert.equal(Styles.selection(r,4,5).end,5,'Untouched OCR LaTeX stays literal');
});
test('invalid ranges and values cannot mutate the source',()=>{
 const r=base(),before=structuredClone(r);
 for(const [start,end,changes] of [[1,1,{font_size:40}],[0,10,{font_size:40}],[0,2,{font_size:''}],[0,2,{font_size:NaN}],[0,2,{color:'red'}],[0,2,{x:20}]])
   assert.throws(()=>Styles.apply(r,start,end,changes));
 assert.deepEqual(r,before);
});
test('whole-line and batch edits clear only the chosen local property',()=>{
 const r=base();Object.assign(r,Styles.apply(r,0,2,{font_size:48,stroke_width:.4}));
 assert.equal(Batch.common([r],'font_size').mixed,true);
 const plan=Batch.plan([r],'font_size',32);
 assert.equal(plan.changes.length,1,'Same base value must still clear a local override');
 Object.assign(r,plan.changes[0].patch);
 assert.equal(Styles.common(r,0,2,'font_size'),32);
 assert.equal(Styles.common(r,0,2,'stroke_width'),.4);
 Object.assign(r,Styles.clearKeys(r,['stroke_width']));assert.equal(r.style_runs.length,0);
});
test('drag resizing scales local typography and respects local limits',()=>{
 const r={...base(),x:10,y:10,ink_width:160,ink_height:40};
 Object.assign(r,Styles.apply(r,0,2,{font_size:64,letter_spacing:2,stroke_width:.5}));
 const larger=Geometry.resizeText(r,'se',160,40);
 assert.equal(larger.font_size,64);assert.equal(larger.style_runs[0].font_size,128);
 assert.equal(larger.style_runs[0].letter_spacing,4);assert.equal(larger.style_runs[0].stroke_width,1);
 const huge=Geometry.resizeText(r,'se',16000,4000);assert.ok(huge.style_runs[0].font_size<=1000);
 const tiny=Geometry.resizeText({...r,style_runs:[{start:0,end:2,font_size:4}]},'se',-150,-35);
 assert.ok(tiny.style_runs[0].font_size>=4);
});

test('pasting mixed text preserves TeX line breaks and normalizes only surrounding text',()=>{
 const source='标题\n'+String.raw`\[x % comment`+'\n'+String.raw`+y\]`+'\r\n正文';
 const value=Styles.normalizeInput(source);
 assert.equal(value,'标题 '+String.raw`\[x % comment`+'\n'+String.raw`+y\]`+' 正文');
 const r={...base(),text:value,text_format:'inline_math'};
 const range=Styles.selection(r,value.indexOf('comment'),value.indexOf('comment')+1);
 assert.equal(value.slice(range.start16,range.end16),String.raw`\[x % comment`+'\n'+String.raw`+y\]`);
 assert.equal(Styles.normalizeInput('6,738\n100%'),'6,738 100%');
 assert.equal(Styles.normalizeInput(String.raw`\\[plain`+'\n'+String.raw`\\]`),String.raw`\\[plain \\]`);
});
