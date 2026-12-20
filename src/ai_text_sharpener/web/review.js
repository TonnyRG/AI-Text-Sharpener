/* Evidence-based review hints, never an OCR correctness probability. */
(function(root){
  'use strict';
  const geometry=typeof CanvasGeometry!=='undefined'?CanvasGeometry:require('./canvas-geometry.js');
  const rect=r=>{const b=geometry.bounds(r);return [b.x,b.y,b.ink_width,b.ink_height];};
  function overlaps(first,second){
    const a=rect(first),b=rect(second);
    const w=Math.min(a[0]+a[2],b[0]+b[2])-Math.max(a[0],b[0]);
    const h=Math.min(a[1]+a[3],b[1]+b[3])-Math.max(a[1],b[1]);
    return w>2&&h>2&&w*h>Math.min(a[2]*a[3],b[2]*b[3])*.025&&geometry.intersects(first,second);
  }
  function reasons(page,r){
    if(r.type_review&&r.fit_status!=='edited'&&!r.type_review_dismissed)return [r.type_review];
    if(!r.enabled||!(r.text?.trim()||r.latex?.trim()))return [];
    const hints=[];
    if(r.kind==='formula'&&r.fit_status!=='edited')hints.push('公式结构需核对');
    if(Number.isFinite(r.score)&&r.score<.65)hints.push('与原图拟合较弱');
    if(Number.isFinite(r.confidence)&&r.confidence<.92&&r.text===r.original_text)hints.push('识别内容不够确定');
    if(r.kind!=='formula'&&Array.from(r.text||'').length>2&&r.font_size>0){
      const ratio=(r.letter_spacing||0)/r.font_size;
      if(ratio>.28||ratio<-.08)hints.push(ratio>0?'字距可能过大':'文字可能过挤');
    }
    if(r.fit_status!=='edited'&&/narrow|condensed|italic|oblique|斜体/i.test(r.font_label||''))hints.push('窄体或斜体需核对');
    const box=rect(r);
    if(box[2]&&box[3]&&(box[0]<0||box[1]<0||box[0]+box[2]>page.width||box[1]+box[3]>page.height))hints.push('文字超出页面');
    if((page.regions||[]).some(other=>other.id!==r.id&&other.enabled&&(other.text?.trim()||other.latex?.trim())&&overlaps(r,other)))hints.push('与其他文字区域相碰');
    return hints;
  }
  function signature(page,r){
    // Read-only compatibility with acknowledgments saved by older versions.
    // The UI no longer creates acknowledgments.
    const keys=['text','latex','kind','font_id','font_label','font_size','letter_spacing','stroke_width','color','color_runs','color_text','color_mode','x','y','bbox','enabled','erase_mode','score','confidence'];
    if(r.style_runs?.length)keys.push('style_runs','style_text');
    if(r.justify_width)keys.push('justify_width');
    if(r.rotation||r.source_rotation||r.source_quad)keys.push('rotation','source_rotation','source_quad');
    // Derived ink sizes are omitted: preview refreshes must not undo acceptance.
    const others=(page.regions||[]).filter(o=>o.id!==r.id&&o.enabled&&(o.text?.trim()||o.latex?.trim())&&overlaps(r,o))
      .map(o=>[o.id,o.x,o.y,o.font_size,o.text,o.latex,...(o.rotation?[o.rotation]:[])]);
    return JSON.stringify([keys.map(k=>r[k]??null),reasons(page,r),others]);
  }
  function pending(page,r,hints=reasons(page,r)){
    return hints.length>0&&(!r.reviewed_signature||r.reviewed_signature!==signature(page,r));
  }
  function category(hint){
    if(/相碰|超出/.test(hint))return 'layout';
    if(/识别|公式/.test(hint))return 'ocr';
    return 'style';
  }
  function collect(project){
    const items=[];
    for(const [pageIndex,page] of (project?.pages||[]).entries()){
      for(const region of page.regions){
        const hints=reasons(page,region);
        if(pending(page,region,hints))items.push({page,pageIndex,region,reasons:hints});
      }
    }
    return items;
  }
  function filtered(items,pageId,filter){
    return items.filter(item=>(!pageId||item.page.id===pageId)&&
      (filter==='all'||item.reasons.some(hint=>category(hint)===filter)));
  }
  function priority(item){
    const types=item.reasons.map(category);
    return types.includes('layout')?0:types.includes('ocr')?1:2;
  }
  function queue(project,pageId,filter){
    return filtered(collect(project),pageId,filter).sort((a,b)=>priority(a)-priority(b)||a.pageIndex-b.pageIndex);
  }
  function preserve(r){r.enabled=false;r.preserve_original=true;r.type_review_dismissed=true;delete r.reviewed_signature;}
  function preservable(page,regions){
    return regions.filter(r=>!r.locked&&(r.enabled||!r.preserve_original||pending(page,r)));
  }
  const api={reasons,signature,pending,collect,queue,preserve,preservable};
  if(typeof module==='object'&&module.exports)module.exports=api;else root.RegionReview=api;
})(typeof globalThis!=='undefined'?globalThis:this);
