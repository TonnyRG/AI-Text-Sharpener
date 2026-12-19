/* Code-point indexed overrides; color remains compatible with ColorRuns. */
(function(root){
  'use strict';
  const keys=['font_id','font_size','letter_spacing','stroke_width'];
  const limits={font_size:[4,1000],letter_spacing:[-300,300],stroke_width:[0,12]};
  const round=v=>Math.sign(v)*Math.floor(Math.abs(v)+.5);
  const same=(a,b)=>keys.every(k=>a[k]===b[k]);
  function unpack(r){
    const result=Array.from(r.text,()=>({}));
    if(r.style_text===r.text)for(const run of r.style_runs||[])for(let i=run.start;i<run.end;i++)
      result[i]=Object.fromEntries(keys.filter(k=>k in run).map(k=>[k,run[k]]));
    return result;
  }
  function pack(text,styles){
    const runs=[];
    styles.forEach((style,i)=>{
      if(!Object.keys(style).length)return;
      const last=runs.at(-1);
      if(last&&last.end===i&&same(last,style))last.end=i+1;
      else runs.push({start:i,end:i+1,...style});
    });
    return {style_text:text,style_runs:runs};
  }
  function colors(r){
    const result=Array.from(r.text,()=>r.color);
    if(r.color_mode==='multi'&&r.color_text===r.text)
      for(const run of r.color_runs||[])result.fill(run.color,run.start,run.end);
    return result;
  }
  function packColors(text,values){
    const runs=[];
    values.forEach((color,i)=>{const last=runs.at(-1);if(last&&last.color===color)last.end=i+1;else runs.push({start:i,end:i+1,color});});
    return {color_mode:'multi',color_text:text,color_runs:runs,color_source:'manual',color_note:'已手动设置片段颜色。'};
  }
  function check(r,start,end){
    if(!Number.isInteger(start)||!Number.isInteger(end)||start<0||end>Array.from(r.text).length||start>=end)
      throw new Error('请先选中要调整的文字。');
  }
  function common(r,start,end,key){
    check(r,start,end);
    const values=key==='color'?colors(r):unpack(r).map(s=>s[key]??r[key]??0);
    const chosen=values.slice(start,end);
    return chosen.every(v=>v===chosen[0])?chosen[0]:null;
  }
  function apply(r,start,end,changes,{reset=false}={}){
    check(r,start,end);
    const patch={};
    for(const [key,raw] of Object.entries(reset?{}:changes)){
      if(key==='color'){
        if(!/^#[0-9a-f]{6}$/i.test(raw))throw new Error('颜色格式应为 #RRGGBB。');
        patch.color=raw.toLowerCase();
      }else if(key==='font_id'){
        if(typeof raw!=='string'||!raw)throw new Error('请选择字体。');
        patch[key]=raw;
      }else if(key in limits){
        if(raw===''||!Number.isFinite(Number(raw)))throw new Error('请输入有效数值。');
        const value=Number(raw),[min,max]=limits[key];
        if(value<min||value>max)throw new Error(`数值必须在 ${min}–${max} 之间。`);
        patch[key]=key==='stroke_width'?value:round(value);
      }else throw new Error('不支持此局部文字属性。');
    }
    const styles=unpack(r);
    for(let i=start;i<end;i++){
      if(reset)styles[i]={};
      for(const key of keys)if(key in patch){
        if(patch[key]===(r[key]??0))delete styles[i][key];else styles[i][key]=patch[key];
      }
    }
    const result=pack(r.text,styles);
    if('color' in patch||reset){const values=colors(r);values.fill(reset?r.color:patch.color,start,end);Object.assign(result,packColors(r.text,values));}
    return result;
  }
  function clearKeys(r,fields){
    if(!r.style_runs?.length)return {};
    const styles=unpack(r);for(const s of styles)for(const key of fields)delete s[key];
    return pack(r.text,styles);
  }
  function edit(r,text){
    const old=Array.from(r.text),next=Array.from(text),styles=unpack(r),palette=colors(r);
    let start=0,end=0;
    while(start<old.length&&start<next.length&&old[start]===next[start])start++;
    while(end<old.length-start&&end<next.length-start&&old[old.length-1-end]===next[next.length-1-end])end++;
    const inherit=start<old.length-end?start:Math.max(0,start-1),added=next.length-start-end;
    const result=pack(text,[...styles.slice(0,start),...Array.from({length:added},()=>({...styles[inherit]})),...styles.slice(old.length-end)]);
    if(r.color_mode==='multi'&&r.color_text===r.text)Object.assign(result,packColors(text,
      [...palette.slice(0,start),...Array(added).fill(palette[inherit]||r.color),...palette.slice(old.length-end)]));
    return result;
  }
  function mathRanges(text){
    const ranges=[];
      const tokens=/\\[\[\]()]|\$\$/g,closers={'\\[':'\\]','\\(':'\\)','$$':'$$'};
      let open=null;
      for(const match of text.matchAll(tokens)){
        let back=match.index;while(back&&text[back-1]==='\\')back--;
        if((match.index-back)%2)continue;
        if(open&&match[0]===closers[open[0]]){
          const end=match.index+match[0].length;
          if(text.slice(open.index+open[0].length,match.index).trim())ranges.push([open.index,end]);
          open=null;
        }else if(closers[match[0]])open=match;
      }
    return ranges;
  }
  function hasProse(r){
    if(r.text_format!=='inline_math'&&r.text===(r.original_text??r.text))return true;
    const text=r.text||'';
    let end=0;
    for(const [start,stop] of mathRanges(text)){
      if(text.slice(end,start).trim())return true;
      end=stop;
    }
    return !!text.slice(end).trim();
  }
  function normalizeInput(text){
    let end=0;const pieces=[];
    for(const [start,stop] of mathRanges(text)){
      pieces.push(text.slice(end,start).replace(/[\r\n]+/g,' '),text.slice(start,stop));end=stop;
    }
    pieces.push(text.slice(end).replace(/[\r\n]+/g,' '));return pieces.join('');
  }
  function selection(r,start16,end16){
    // Expand partial grapheme selections (emoji/combining accents), then use
    // code-point indices shared with Python. Formula tokens are indivisible.
    if(typeof Intl.Segmenter==='function')for(const item of new Intl.Segmenter(undefined,{granularity:'grapheme'}).segment(r.text)){
      const end=item.index+item.segment.length;
      if(item.index<start16&&start16<end)start16=item.index;
      if(item.index<end16&&end16<end)end16=end;
    }
    if(r.text_format==='inline_math'||r.text!==(r.original_text??r.text)){
      for(const [start,end] of mathRanges(r.text))if(start16<end&&end16>start){start16=Math.min(start16,start);end16=Math.max(end16,end);}
    }
    const start=Array.from(r.text.slice(0,start16)).length,end=Array.from(r.text.slice(0,end16)).length;
    check(r,start,end);return {start,end,start16,end16};
  }
  const api={apply,common,clearKeys,edit,selection,normalizeInput,hasProse};
  if(typeof module==='object'&&module.exports)module.exports=api;else root.TextStyles=api;
})(typeof globalThis!=='undefined'?globalThis:this);
