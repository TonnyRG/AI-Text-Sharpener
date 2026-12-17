'use strict';
// Pure geometry shared by canvas manipulation and regression tests.
const CanvasGeometry = {
  alignmentTargets(regions){
    return regions.filter(r=>r.enabled&&!r.locked&&(r.text?.trim()||r.latex?.trim())&&
      [r.x,r.y,r.ink_width,r.ink_height].every(Number.isFinite)&&r.ink_width>0&&r.ink_height>0);
  },
  paragraphLines(regions){
    return CanvasGeometry.alignmentTargets(regions)
      .filter(r=>!r.rotation&&r.kind!=='formula'&&r.text?.trim())
      .sort((a,b)=>a.y-b.y);
  },
  baselineTargets(regions){
    return CanvasGeometry.alignmentTargets(regions)
      .filter(r=>!r.rotation&&r.kind!=='formula'&&r.text?.trim()&&Number.isFinite(r.baseline))
      .sort((a,b)=>a.x-b.x);
  },
  justifySelection(regions){
    const lines=CanvasGeometry.paragraphLines(regions);
    if(lines.length<2)return [];
    // OCR gives us one region per line. Never stack separate columns on top of one another.
    for(let i=1;i<lines.length;i++){
      const a=lines[i-1],b=lines[i];
      if(b.y-a.y<Math.min(a.ink_height,b.ink_height)*.5||
         a.x>=b.x+b.ink_width||b.x>=a.x+a.ink_width)
        throw new Error('请只选中同一段落的多行文字，每行选一个框。');
    }
    const x=Math.min(...lines.map(r=>r.x));
    const width=Math.max(...lines.map(r=>r.x+Math.max(r.ink_width,r.justify_width||0)))-x;
    return lines.flatMap((r,i)=>{
      const justify_width=i===lines.length-1?null:width;
      const sameWidth=justify_width===null?!r.justify_width:Math.abs(r.justify_width-justify_width)<.01;
      return r.x===x&&sameWidth?[]:[{id:r.id,x,justify_width}];
    });
  },
  alignSelection(regions,mode){
    if(mode==='justify')return CanvasGeometry.justifySelection(regions);
    if(mode==='baseline'){
      const items=CanvasGeometry.baselineTargets(regions);
      if(items.length<2)return [];
      const line=items[0].y+items[0].baseline;
      return items.slice(1).flatMap((r,i)=>{
        if(r.x<items[i].x+items[i].ink_width-.01)
          throw new Error('请选择同一行、左右分开的文字框。');
        const y=line-r.baseline;
        return Math.abs(y-r.y)<.001?[]:[{id:r.id,y}];
      });
    }
    const rules={left:['x',0],centerX:['x',.5],right:['x',1],top:['y',0],centerY:['y',.5],bottom:['y',1],distributeX:['x',null],distributeY:['y',null]};
    if(!rules[mode])throw new Error('不支持的对齐方式。');
    const items=CanvasGeometry.alignmentTargets(regions).map(r=>({r,b:CanvasGeometry.bounds(r)}));
    const [axis,factor]=rules[mode],length=axis==='x'?'ink_width':'ink_height';
    if(items.length<(factor===null?3:2))return [];
    const low=Math.min(...items.map(i=>i.b[axis])),high=Math.max(...items.map(i=>i.b[axis]+i.b[length]));
    const positions=new Map();
    if(factor===null){
      items.sort((a,b)=>a.b[axis]-b.b[axis]);
      const first=items[0],last=items[items.length-1];
      const gap=(last.b[axis]-first.b[axis]-items.slice(0,-1).reduce((sum,i)=>sum+i.b[length],0))/(items.length-1);
      if(gap<0)throw new Error('所选区域空间不足，请先拉开首尾区域。');
      let at=first.b[axis];
      items.forEach((item,index)=>{positions.set(item.r.id,index===items.length-1?last.b[axis]:at);at+=item.b[length]+gap;});
    }else for(const item of items)positions.set(item.r.id,low+(high-low)*factor-item.b[length]*factor);
    return items.flatMap(({r,b})=>{
      const delta=positions.get(r.id)-b[axis];
      const reset=mode==='left'&&r.justify_width;
      return Math.abs(delta)<.001&&!reset?[]:[{id:r.id,x:r.x+(axis==='x'?delta:0),y:r.y+(axis==='y'?delta:0),
        ...(reset?{justify_width:null}:{})}];
    });
  },
  marqueeIds(regions, from, to, original=false){
    const left=Math.min(from.x,to.x),right=Math.max(from.x,to.x),top=Math.min(from.y,to.y),bottom=Math.max(from.y,to.y);
    return regions.filter(r=>{
      const [x,y,w,h]=r.bbox;
      const corners=original||!r.enabled||!r.ink_width?[[x,y],[x+w,y],[x+w,y+h],[x,y+h]]:CanvasGeometry.corners(r);
      return corners.every(([x,y])=>x>=left&&x<=right&&y>=top&&y<=bottom);
    }).map(r=>r.id);
  },
  roundStyle(value){return Math.sign(value)*Math.floor(Math.abs(value)+.5);},
  corners(r){
    const w=r.ink_width||0,h=r.ink_height||0,a=(r.rotation||0)*Math.PI/180,c=Math.cos(a),s=Math.sin(a);
    return [[-w/2,-h/2],[w/2,-h/2],[w/2,h/2],[-w/2,h/2]].map(([x,y])=>[r.x+w/2+c*x-s*y,r.y+h/2+s*x+c*y]);
  },
  intersects(a,b){
    const aa=CanvasGeometry.corners(a),bb=CanvasGeometry.corners(b);
    for(const box of [aa,bb])for(let i=0;i<2;i++){
      const p=box[i],q=box[i+1],dx=q[0]-p[0],dy=q[1]-p[1],length=Math.hypot(dx,dy);
      if(!length)return false;
      const project=points=>points.map(([x,y])=>(-dy*x+dx*y)/length),one=project(aa),two=project(bb);
      if(Math.min(...one)>=Math.max(...two)-2||Math.min(...two)>=Math.max(...one)-2)return false;
    }
    return true;
  },
  bounds(r){
    const w=r.ink_width||0,h=r.ink_height||0,a=(r.rotation||0)*Math.PI/180;
    const width=Math.abs(w*Math.cos(a))+Math.abs(h*Math.sin(a)),height=Math.abs(w*Math.sin(a))+Math.abs(h*Math.cos(a));
    return {...r,x:r.x+(w-width)/2,y:r.y+(h-height)/2,ink_width:width,ink_height:height,rotation:0,
      ...(r.rotation?{baseline:undefined}:{})};
  },
  rotationAt(start,from,to,snap=false){
    return CanvasGeometry.snapRotation(start,from,to,{enabled:false,step:snap}).rotation;
  },
  snapRotation(start,from,to,{enabled=true,step=false,threshold=3,regions=[]}={}){
    const cx=start.x+start.ink_width/2,cy=start.y+start.ink_height/2;
    const delta=(Math.atan2(to.y-cy,to.x-cx)-Math.atan2(from.y-cy,from.x-cx))*180/Math.PI;
    const normalize=a=>((a+180)%360+360)%360-180,angle=normalize((start.rotation||0)+delta);
    if(step)return {rotation:normalize(CanvasGeometry.roundStyle(angle/15)*15),snapped:true};
    let best=null;
    if(enabled){
      const targets=[-180,-135,-90,-45,0,45,90,135];
      for(const r of regions)if(r.id!==start.id&&r.enabled&&(r.text?.trim()||r.latex?.trim())&&Number.isFinite(r.rotation||0))
        targets.push(r.rotation||0);
      for(const target of targets){
        const distance=Math.abs(normalize(angle-target));
        if(distance<=threshold&&(!best||distance<best.distance-1e-8))best={angle:normalize(target),distance};
      }
    }
    return {rotation:best?best.angle:normalize(CanvasGeometry.roundStyle(angle)),snapped:!!best};
  },
  // Coordinates are image pixels; tolerance stays constant in screen pixels at any zoom.
  // Return only position and transient guides: moving must not alter glyphs or erase bounds.
  snapMove(start, x, y, page, {scale=1, threshold=6, enabled=true, regions=[]}={}) {
    if(start.rotation||regions.some(r=>r.rotation)){
      const bounds=CanvasGeometry.bounds({...start,x,y});
      const snapped=CanvasGeometry.snapMove(bounds,bounds.x,bounds.y,page,
        {scale,threshold,enabled,regions:regions.map(r=>CanvasGeometry.bounds(r))});
      return {x:x+snapped.x-bounds.x,y:y+snapped.y-bounds.y,guides:snapped.guides};
    }
    const result={x,y,guides:[]};
    const valid=r=>[r.x,r.y,r.ink_width,r.ink_height].every(Number.isFinite)&&r.ink_width>0&&r.ink_height>0;
    if(!enabled||!valid(start)||!Number.isFinite(scale)||scale<=0)return result;
    const tolerance=Math.max(0,threshold)/scale;
    const others=regions.filter(r=>r.id!==start.id&&r.enabled&&r.text?.trim()&&valid(r));
    for(const axis of ['x','y']){
      const horizontal=axis==='x',length=horizontal?'ink_width':'ink_height';
      const extent=horizontal?page.width:page.height;
      const at=axis==='x'?x:y,size=start[length];
      let best=null;
      const consider=(position,offset,target)=>{
        const delta=position-at-offset,distance=Math.abs(delta);
        // Keep the first equal-distance target: page center takes precedence over text guides.
        if(distance<=tolerance&&(!best||distance<best.distance-1e-8))best={position,delta,distance,target};
      };
      consider(extent/2,size/2,null);
      consider(0,0,null);consider(extent,size,null);
      // The ink edge of a distant column should not override an adjacent
      // label's baseline. Page guides retain their normal priority.
      if(!horizontal&&Number.isFinite(start.baseline)){
        for(const other of others){
          if(!Number.isFinite(other.baseline))continue;
          const gap=Math.max(other.x-result.x-start.ink_width,result.x-other.x-other.ink_width);
          const em=Math.min(start.font_size,other.font_size);
          const line=other.y+other.baseline;
          if(gap>=0&&gap<=3*em&&Math.abs(line-y-start.baseline)<=em*.2)consider(line,start.baseline,other);
        }
      }
      if(!best?.target)for(const other of others){
        consider(other[axis]+other[length]/2,size/2,other);
        for(const edge of [0,other[length]])for(const offset of [0,size])consider(other[axis]+edge,offset,other);
      }
      if(best){result[axis]=at+best.delta;result.guides.push({axis,position:best.position,target:best.target});}
    }
    // Calculate guide lengths after both axes have snapped.
    result.guides=result.guides.map(({axis,position,target})=>{
      const cross=axis==='x'?'y':'x',length=axis==='x'?'ink_height':'ink_width';
      return {axis,position,from:target?Math.min(result[cross],target[cross]):0,
        to:target?Math.max(result[cross]+start[length],target[cross]+target[length]):(axis==='x'?page.height:page.width)};
    });
    return result;
  },
  // Resize from the pointer-down snapshot with the opposite corner fixed.
  // Font size, spacing and stroke scale together so preview and export agree.
  resizeText(start, corner, dx, dy) {
    const w=start.ink_width, h=start.ink_height;
    const angle=(start.rotation||0)*Math.PI/180,c=Math.cos(angle),s=Math.sin(angle);
    [dx,dy]=[c*dx+s*dy,-s*dx+c*dy];
    const west=corner.includes('w'), north=corner.includes('n');
    const desired=((w+(west?-dx:dx))*w+(h+(north?-dy:dy))*h)/(w*w+h*h);
    const locals=start.style_text===start.text?(start.style_runs||[]):[];
    const limit=Math.min(...locals.map(r=>Math.min(r.font_size?1000/r.font_size:Infinity,r.stroke_width?12/r.stroke_width:Infinity,r.letter_spacing?300/Math.abs(r.letter_spacing):Infinity)),1000/start.font_size,
      start.stroke_width>0?12/start.stroke_width:Infinity,
      start.letter_spacing?300/Math.abs(start.letter_spacing):Infinity);
    const minimum=Math.max(4,...locals.filter(r=>r.font_size).map(r=>Math.ceil(4*start.font_size/r.font_size)));
    const font_size=Math.max(minimum,Math.min(Math.floor(limit*start.font_size),CanvasGeometry.roundStyle(start.font_size*desired)));
    const scale=font_size/start.font_size;
    const spacing=Math.max(-300,Math.min(300,CanvasGeometry.roundStyle((start.letter_spacing||0)*scale)));
    const width=start.justify_width?w*scale:Math.max(1,w*scale+(spacing-(start.letter_spacing||0)*scale)*Math.max(0,Array.from(start.text||'').length-1));
    const height=h*scale,ax=(west?1:-1)*(w-width)/2,ay=(north?1:-1)*(h-height)/2;
    const localPatch=locals.length?{style_runs:locals.map(run=>{
      const copy={...run};
      if('font_size' in copy)copy.font_size=Math.max(4,Math.min(1000,CanvasGeometry.roundStyle(copy.font_size*scale)));
      if('letter_spacing' in copy)copy.letter_spacing=Math.max(-300,Math.min(300,CanvasGeometry.roundStyle(copy.letter_spacing*scale)));
      if('stroke_width' in copy)copy.stroke_width=Math.min(12,copy.stroke_width*scale);
      return copy;
    })}:{};
    return {...localPatch,x:start.x+(w-width)/2+c*ax-s*ay,y:start.y+(h-height)/2+s*ax+c*ay,
      ink_width:width, ink_height:height, font_size,
      ...(start.justify_width?{justify_width:start.justify_width*scale}:{}),
      letter_spacing:spacing,
      stroke_width:Math.min(12,(start.stroke_width||0)*scale)};
  }
};
if(typeof module!=='undefined')module.exports=CanvasGeometry;
