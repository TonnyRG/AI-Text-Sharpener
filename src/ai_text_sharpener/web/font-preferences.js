/* Font choices belong to this browser, independent of slides and OCR results. */
(function(root){
  'use strict';
  const storageKey='sharpener-fonts-v1';
  const ids=value=>Array.isArray(value)?value.filter(id=>typeof id==='string'&&id.length>0):[];
  function create(storage){
    let saved;
    try{saved=JSON.parse(storage.getItem(storageKey));}catch{/* Storage may be disabled. */}
    const history=ids(saved?.history).slice(0,60);
    const pinned=new Set(ids(saved?.pinned));
    function save(){
      try{storage.setItem(storageKey,JSON.stringify({history,pinned:[...pinned]}));}
      catch{/* Keep preferences for the current session. */}
    }
    function remember(id){
      if(!id)return;
      history.unshift(id);
      if(history.length>60)history.pop();
      save();
    }
    function toggle(id){
      if(!id)return;
      if(pinned.has(id))pinned.delete(id);else pinned.add(id);
      save();
    }
    function choices(fonts,group){
      const available=new Map(fonts.map(font=>[font.id,font]));
      // Map insertion order breaks ties in favour of more recent selections.
      const counts=new Map();
      for(const id of history)if(available.has(id))counts.set(id,(counts.get(id)||0)+1);
      if(group==='recent')return [...counts.keys()].slice(0,6).map(id=>available.get(id));
      const automatic=[...counts.keys()].filter(id=>!pinned.has(id)&&counts.get(id)>=2)
        .sort((a,b)=>counts.get(b)-counts.get(a)).slice(0,6);
      return [...pinned,...automatic].map(id=>available.get(id)).filter(Boolean);
    }
    return {remember,toggle,choices,has:id=>pinned.has(id)};
  }

  function attach(field,search,preferences,getFonts){
    const bar=document.getElementById('fontShortcuts').content.firstElementChild.cloneNode(true);
    const list=bar.querySelector('.font-list'),pin=bar.querySelector('.font-pin');
    const buttons=bar.querySelectorAll('[data-font-group]');
    field.after(bar);
    list.id=field.id+'List';
    function sync(){
      const pinned=preferences.has(field.value);
      pin.disabled=field.disabled||!field.value;
      pin.title=pinned?'取消收藏（经常使用的字体仍会自动列出）':'将当前字体加入常用字体';
      pin.setAttribute('aria-pressed',String(pinned));
      pin.querySelector('span').textContent=pinned?'已收藏':'收藏';
      for(const button of buttons)button.disabled=field.disabled;
    }
    function close(){
      list.hidden=true;
      for(const button of buttons)button.setAttribute('aria-expanded','false');
    }
    function open(button){
      close();
      const group=button.dataset.fontGroup,choices=preferences.choices(getFonts(),group);
      button.setAttribute('aria-expanded','true');
      list.replaceChildren();
      for(const font of choices){
        const option=document.createElement('button');
        option.type='button';option.textContent=font.label;option.title=font.label;
        option.classList.toggle('pinned',preferences.has(font.id));
        option.classList.toggle('current',field.value===font.id);
        option.onclick=()=>{
          if(field.disabled)return;
          close();
          if(search.value){search.value='';search.dispatchEvent(new Event('input'));}
          field.value=font.id;
          // Use the same validation, undo and draft paths as the native selector.
          field.dispatchEvent(new Event('input',{bubbles:true}));
          field.dispatchEvent(new Event('change',{bubbles:true}));
          field.focus({preventScroll:true});
        };
        list.append(option);
      }
      if(!choices.length)list.textContent=group==='recent'?'暂无使用记录':'常用字体会自动显示，也可点 ☆ 收藏';
      list.hidden=false;
      list.scrollTop=0;
    }
    for(const button of buttons){
      button.setAttribute('aria-controls',list.id);
      button.onclick=()=>button.getAttribute('aria-expanded')==='true'?close():open(button);
    }
    pin.onclick=()=>{preferences.toggle(field.value);close();sync();};
    bar.addEventListener('keydown',event=>{
      if(event.key!=='Escape'||list.hidden)return;
      event.preventDefault();event.stopPropagation();
      bar.querySelector('[aria-expanded=true]').focus();close();
    });
    document.addEventListener('pointerdown',event=>{if(!list.hidden&&!bar.contains(event.target))close();},true);
    bar.addEventListener('focusout',event=>{if(!bar.contains(event.relatedTarget))close();});
    field.addEventListener('input',sync);
    const observer=new MutationObserver(sync);
    observer.observe(field,{attributes:true,attributeFilter:['disabled']});
    function populate(selected,placeholder){
      close();
      const query=search.value.trim().toLowerCase();
      field.replaceChildren();
      if(placeholder)field.add(new Option(placeholder,''));
      for(const f of getFonts())if(f.id===selected||f.label.toLowerCase().includes(query))field.add(new Option(f.label,f.id));
      field.value=selected||'';
      sync();
    }
    return {populate,sync,close};
  }
  const api={create,attach};
  if(typeof module!=='undefined'&&module.exports)module.exports=api;
  else root.FontPreferences=api;
})(globalThis);
