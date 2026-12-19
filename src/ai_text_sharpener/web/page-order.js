/* Page identities stay stable when moving slides or inserting a batch. */
(function(root){
  'use strict';
  function move(ids,source,target,after=false){
    if(!ids.includes(source)||!ids.includes(target))throw new Error('页面不存在，请刷新后重试。');
    if(source===target)return [...ids];
    const next=ids.filter(id=>id!==source),index=next.indexOf(target)+(after?1:0);
    next.splice(index,0,source);return next;
  }
  function step(ids,id,direction){
    const index=ids.indexOf(id);
    if(index<0||![-1,1].includes(direction))throw new Error('无效页面移动。');
    const target=index+direction;
    return target<0||target>=ids.length?[...ids]:move(ids,id,ids[target],direction>0);
  }
  function additions(before,after){
    const existing=new Set(before);return after.filter(id=>!existing.has(id));
  }
  const api={move,step,additions};
  if(typeof module==='object'&&module.exports)module.exports=api;else root.PageOrder=api;
})(typeof globalThis!=='undefined'?globalThis:this);
