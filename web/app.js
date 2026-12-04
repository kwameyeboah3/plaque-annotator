(() => {
  'use strict';
  const M=window.PlaqueModel, $=id=>document.getElementById(id);
  const storePrefix='plaque-annotator/v7/records/';
  const titles={unreviewed:'Unreviewed',draft:'Draft',needs_review:'Flagged',reviewed:'Reviewed'};
  const color={cored:'#c46131',noncored:'#2964b7'};
  const ownTiles=[], practiceTiles=[];
  const records=new Map();
  let practice=true, current=0, ownPosition=0, selected=-1, tool='draw', className='cored', zoom=1;
  let ready=false, activeURL=null, sequence=0, gesture=null, coordIndex=-1, storageWorking=true, noticeTimer;
  let activeImport=false, history=[], future=[];
  const img=$('tile-image'), canvas=$('overlay'), ctx=canvas.getContext('2d');
  const clone=value=>JSON.parse(JSON.stringify(value));
  const clamp=(v,min,max)=>Math.max(min,Math.min(v,max));
  const collection=()=>practice?practiceTiles:ownTiles;
  const active=()=>collection()[current];
  const record=()=>active()?.record;
  const makeElement=(tag,text,cls)=>{const node=document.createElement(tag);if(text!==undefined)node.textContent=text;if(cls)node.className=cls;return node;};
  function toast(text) {
    $('feedback').textContent=text;clearTimeout(noticeTimer);
    noticeTimer=setTimeout(()=>{$('feedback').textContent='';},4400);
  }
  function readRecord(key) {
    if(records.has(key))return records.get(key);
    try {
      const text=localStorage.getItem(storePrefix+key);
      if(text){const r=M.cleanRecord(JSON.parse(text));if(r.key===key){records.set(key,r);return r;}}
    } catch {storageWorking=false;}
    return null;
  }
  function writeRecord(r) {
    records.set(r.key,r);
    try { localStorage.setItem(storePrefix+r.key,JSON.stringify(r));storageWorking=true; }
    catch {storageWorking=false;}
    storageLine();
  }
  function storageLine() {
    $('save-status').textContent=storageWorking
      ? 'Images stay on this device. Reopen the same files to resume your annotations.'
      : 'Browser saving is unavailable. Download a project backup before closing this tab.';
  }
  function newRecord(key,path,split) {return {key,path,width:0,height:0,split,status:'unreviewed',boxes:[],updated:0};}
  function makeTile(file,path,key,split) {
    return {file,record:readRecord(key) || newRecord(key,path,split)};
  }
  function snapshot() {return clone(record());}
  function refreshSharedRecord() {
    const r=record();
    try {
      const text=localStorage.getItem(storePrefix+r.key); if(!text)return false;
      const newer=M.cleanRecord(JSON.parse(text));
      if(newer.updated>r.updated){active().record=newer;records.set(newer.key,newer);history=[];future=[];gesture=null;selected=-1;render();return true;}
    } catch {/* Local editing remains available. */}
    return false;
  }
  function change(mutator,changeStatus=false) {
    if(!ready)return false;
    if(refreshSharedRecord()){toast('This tile changed in another tab. Its latest labels are now shown.');return false;}
    const r=record(), before=snapshot();
    mutator(r);
    if(changeStatus && r.status!=='needs_review') r.status='draft';
    if(JSON.stringify(before)===JSON.stringify(r))return true;
    history.push(before);if(history.length>80)history.shift();future=[];
    r.updated=Math.max(Date.now(),r.updated+1);writeRecord(r);render();return true;
  }
  function undo(redo=false) {
    if(!ready || refreshSharedRecord())return;
    const source=redo?future:history, target=redo?history:future;
    if(!source.length)return;
    const old=snapshot(), next=source.pop();target.push(old);next.updated=Math.max(Date.now(),old.updated+1);
    active().record=next;selected=-1;writeRecord(next);render();
  }
  function setMode(value) {
    tool=value;gesture=null;
    $('draw').classList.toggle('is-active',tool==='draw');$('select').classList.toggle('is-active',tool==='select');
    $('draw').setAttribute('aria-pressed',String(tool==='draw'));$('select').setAttribute('aria-pressed',String(tool==='select'));
    canvas.classList.toggle('select-mode',tool==='select');paint();
  }
  function chooseClass(value) {
    className=value;
    for(const btn of document.querySelectorAll('[data-class]')){
      const on=btn.dataset.class===value;btn.classList.toggle('active',on);btn.setAttribute('aria-pressed',String(on));
    }
  }
  function displayName(t) {return t.record.key==='practice:v7:1'?'Practice tile':M.basename(t.record.path);}
  function updateChoices() {
    const select=$('file-select');select.replaceChildren();
    collection().forEach((t,i)=>select.add(new Option((t.record.key==='practice:v7:1'?'Synthetic practice tile':t.record.path),String(i))));
    select.value=String(current);
  }
  async function openTile(index,resetChoices=false) {
    const list=collection();if(!list.length)return;
    current=clamp(index,0,list.length-1);if(!practice)ownPosition=current;
    const id=++sequence, tile=active(), item=tile.record;
    gesture=null;selected=-1;history=[];future=[];zoom=1;ready=false;
    if(resetChoices)updateChoices();else $('file-select').value=String(current);
    if(activeURL)URL.revokeObjectURL(activeURL);
    activeURL=URL.createObjectURL(tile.file);const sourceURL=activeURL;
    $('image-stage').hidden=true;$('load-message').hidden=false;$('load-message').textContent='Opening tile…';render();
    try {
      const probe=new Image();probe.src=sourceURL;await probe.decode();
      if(id!==sequence)return;
      const w=probe.naturalWidth,h=probe.naturalHeight;
      if(!w || !h || w>100000 || h>100000)throw Error('Choose a tile up to 100,000 pixels per side.');
      if((item.width && item.width!==w)||(item.height && item.height!==h))throw Error('The recorded dimensions differ from this image.');
      item.width=w;item.height=h;img.src=sourceURL;
      $('image-stage').hidden=false;$('load-message').hidden=true;ready=true;
      $('viewport').scrollTo(0,0);layout();render();
    } catch(error) {
      if(id!==sequence)return;
      const msg=error.name==='EncodingError'?'This file could not be decoded as an image.':error.message;
      $('load-message').textContent=msg || 'This image cannot be opened.';render();
    }
  }
  function layout() {
    if(!ready)return;
    const r=record(),view=$('viewport'),stage=$('image-stage');
    const fit=Math.min(view.clientWidth/r.width,view.clientHeight/r.height);
    const w=Math.max(1,Math.round(r.width*fit*zoom)),h=Math.max(1,Math.round(r.height*fit*zoom));
    stage.style.width=w+'px';stage.style.height=h+'px';
    const density=Math.min(window.devicePixelRatio||1,2,8192/Math.max(w,h));
    canvas.width=Math.max(1,Math.round(w*density));canvas.height=Math.max(1,Math.round(h*density));
    paint();
  }
  function roundedRect(context,x,y,w,h,radius) {
    context.beginPath();
    if(context.roundRect)context.roundRect(x,y,w,h,radius);
    else context.rect(x,y,w,h);
    context.fill();
  }
  function paint() {
    if(!ready || !canvas.clientWidth)return;
    const r=record(), cw=canvas.clientWidth,ch=canvas.clientHeight;
    const sx=cw/r.width,sy=ch/r.height;
    ctx.setTransform(canvas.width/cw,0,0,canvas.height/ch,0,0);ctx.clearRect(0,0,cw,ch);
    const drawBox=(b,index,focus,drawing)=>{
      const x=b.x*sx,y=b.y*sy,w=b.w*sx,h=b.h*sy;
      ctx.strokeStyle=color[b.label];ctx.lineWidth=focus?3:2;
      ctx.fillStyle=b.label==='cored'?'rgba(212,113,49,.09)':'rgba(47,106,193,.09)';
      ctx.fillRect(x,y,w,h);ctx.setLineDash(drawing?[5,3]:[]);ctx.strokeRect(x,y,w,h);ctx.setLineDash([]);
      const label=(index+1)+' '+(b.label==='cored'?'Cored':'Noncored');
      ctx.font='600 12px system-ui, sans-serif';const lw=Math.ceil(ctx.measureText(label).width)+10;
      const lx=clamp(x,0,Math.max(0,cw-lw)),ly=y>=18?y-18:clamp(y+2,0,Math.max(0,ch-18));
      ctx.fillStyle=b.label==='cored'?'#8e401f':'#224e8c';roundedRect(ctx,lx,ly,lw,17,2);ctx.fillStyle='#fff';ctx.fillText(label,lx+5,ly+12);
      if(focus && tool==='select') for(const [px,py] of [[x,y],[x+w,y],[x,y+h],[x+w,y+h]]){
        ctx.fillStyle='#fff';ctx.fillRect(px-3,py-3,6,6);ctx.strokeStyle=color[b.label];ctx.lineWidth=1.5;ctx.strokeRect(px-3,py-3,6,6);
      }
    };
    r.boxes.forEach((b,i)=>drawBox(gesture?.index===i && gesture.mode!=='draw'?gesture.preview:b,i,i===selected,false));
    if(gesture?.mode==='draw')drawBox(gesture.preview,r.boxes.length,false,true);
  }
  function boxList() {
    const boxArea=$('box-list'), boxes=record()?.boxes ?? [];boxArea.replaceChildren();
    $('box-count').textContent=String(boxes.length);
    if(!boxes.length)boxArea.append(makeElement('p','Draw a box on the tile to add a plaque.','empty-boxes'));
    boxes.forEach((b,i)=>{
      const row=makeElement('button',undefined,'box-row'+(selected===i?' selected':''));row.type='button';
      row.setAttribute('aria-pressed',String(selected===i));row.setAttribute('aria-label','Select box '+(i+1)+', '+b.label);
      row.append(makeElement('span',undefined,'swatch '+b.label),makeElement('span',(i+1)+'. '+(b.label==='cored'?'Cored':'Noncored')),makeElement('small',b.w+' × '+b.h));
      row.onclick=()=>{selected=i;setMode('select');render();};boxArea.append(row);
    });
    $('box-actions').hidden=selected<0 || !boxes[selected];
  }
  function render() {
    const tile=active();if(!tile)return;
    const r=tile.record,list=collection(), n=list.length;
    if(selected>=r.boxes.length)selected=-1;
    $('tile-title').textContent=displayName(tile);
    $('tile-meta').textContent=ready?r.width+' × '+r.height+' px · '+(practice?'Practice collection':'Local image'):'Image tile';
    $('tile-caption').textContent=practice?'Synthetic practice image':'Image processed on this device';
    $('tile-state').textContent=titles[r.status];$('tile-state').className='status-pill '+r.status;
    $('tile-position').textContent=(current+1)+' of '+n;
    $('previous').disabled=current===0;$('next').disabled=current===n-1;
    $('collection-summary').textContent=(practice?'Practice collection':'My images')+' · '+list.filter(t=>t.record.status==='reviewed').length+' of '+n+' reviewed';
    $('show-practice').hidden=practice;$('show-own').hidden=!practice||!ownTiles.length;
    $('split-select').value=r.split;$('split-select').disabled=!ready;
    $('review').disabled=!ready||!r.boxes.length||r.status==='reviewed';
    $('review-text').textContent=r.status==='reviewed'?'Reviewed':'Mark reviewed';
    $('negative').disabled=!ready||r.boxes.length>0||r.status==='reviewed';
    $('flag').disabled=!ready||r.status==='needs_review';$('flag').textContent=r.status==='needs_review'?'Flagged for review':'Flag for review';
    $('undo').disabled=!ready||!history.length;$('redo').disabled=!ready||!future.length;
    $('zoom-fit').textContent=zoom===1?'Fit':Math.round(zoom*100)+'%';
    $('zoom-out').disabled=!ready||zoom<=.5;$('zoom-in').disabled=!ready||zoom>=4;
    $('box-new').disabled=!ready||r.width<2||r.height<2;
    boxList();storageLine();paint();
  }
  function point(e) {
    const rect=canvas.getBoundingClientRect(), r=record();
    return {x:clamp(Math.round((e.clientX-rect.left)*r.width/rect.width),0,r.width),y:clamp(Math.round((e.clientY-rect.top)*r.height/rect.height),0,r.height)};
  }
  function rectangle(a,b,label) {return {label,x:Math.min(a.x,b.x),y:Math.min(a.y,b.y),w:Math.abs(b.x-a.x),h:Math.abs(b.y-a.y)};}
  function hit(p) {
    const r=record(),tolerance=8*r.width/canvas.getBoundingClientRect().width;
    if(selected>=0){
      const b=r.boxes[selected];
      for(const [cx,cy,ax,ay] of [[b.x,b.y,b.x+b.w,b.y+b.h],[b.x+b.w,b.y,b.x,b.y+b.h],[b.x,b.y+b.h,b.x+b.w,b.y],[b.x+b.w,b.y+b.h,b.x,b.y]]){
        if(Math.abs(cx-p.x)<=tolerance&&Math.abs(cy-p.y)<=tolerance)return {index:selected,mode:'resize',anchor:{x:ax,y:ay}};
      }
    }
    for(let i=r.boxes.length-1;i>=0;i--){const b=r.boxes[i];if(p.x>=b.x&&p.x<=b.x+b.w&&p.y>=b.y&&p.y<=b.y+b.h)return {index:i,mode:'move'};}
    return null;
  }
  canvas.onpointerdown=e=>{
    if(!ready||e.button!==0||gesture)return;
    canvas.focus({preventScroll:true});const p=point(e);
    if(tool==='draw')gesture={mode:'draw',index:-1,start:p,preview:rectangle(p,p,className),pointer:e.pointerId};
    else {
      const target=hit(p);if(!target){selected=-1;render();return;}
      selected=target.index;gesture={...target,start:p,original:{...record().boxes[selected]},preview:{...record().boxes[selected]},pointer:e.pointerId};
      boxList();
    }
    canvas.setPointerCapture(e.pointerId);paint();
  };
  function updatePointer(e) {
    if(!gesture||gesture.pointer!==e.pointerId)return;
    const p=point(e),g=gesture,r=record();
    if(g.mode==='draw')g.preview=rectangle(g.start,p,className);
    else if(g.mode==='resize')g.preview=rectangle(g.anchor,p,g.original.label);
    else {const b=g.original;g.preview={...b,x:clamp(b.x+p.x-g.start.x,0,r.width-b.w),y:clamp(b.y+p.y-g.start.y,0,r.height-b.h)};}
    paint();
  }
  canvas.onpointermove=updatePointer;
  canvas.onpointerup=e=>{
    if(!gesture||gesture.pointer!==e.pointerId)return;
    updatePointer(e);const g=gesture;gesture=null;
    if(canvas.hasPointerCapture(e.pointerId))canvas.releasePointerCapture(e.pointerId);
    if(M.validBox(g.preview,record().width,record().height)){
      if(g.mode==='draw'){selected=record().boxes.length;change(r=>r.boxes.push(g.preview),true);}
      else if(JSON.stringify(g.original)!==JSON.stringify(g.preview))change(r=>{r.boxes[g.index]=g.preview;},true);
    }
    render();
  };
  canvas.onpointercancel=canvas.onlostpointercapture=()=>{gesture=null;paint();};
  function deleteBox() {
    if(selected<0||!ready)return;const i=selected;selected=-1;change(r=>r.boxes.splice(i,1),true);
  }
  function coordEditor(index) {
    if(!ready)return;coordIndex=index;const r=record(), b=index>=0?r.boxes[index]:{label:className,x:0,y:0,w:Math.min(32,r.width),h:Math.min(32,r.height)};
    $('coords-title').textContent=index>=0?'Edit box':'Add box';$('dims-hint').textContent='Image size '+r.width+' × '+r.height+' pixels. Coordinates start at the top-left.';
    $('coords-label').value=b.label;for(const k of ['x','y','w','h'])$('coord-'+k).value=b[k];
    $('coords-error').textContent='';$('coords').showModal();
  }
  $('coords-form').onsubmit=e=>{
    e.preventDefault();const r=record(),b={label:$('coords-label').value};
    for(const k of ['x','y','w','h'])b[k]=Number($('coord-'+k).value);
    if(!M.validBox(b,r.width,r.height)){$('coords-error').textContent='Keep the entire box inside the tile and use at least two pixels per side.';return;}
    const i=coordIndex<0?r.boxes.length:coordIndex;selected=i;
    const ok=change(v=>{v.boxes[i]=b;},true);$('coords').close();if(ok){setMode('select');render();}
  };
  function switchCollection(toPractice) {practice=toPractice;openTile(practice?0:ownPosition,true);}
  async function importImages(input) {
    if(activeImport)return;const files=Array.from(input.files||[]);input.value='';
    const supported=files.filter(f=>/\.(png|jpe?g|webp)$/i.test(f.name));
    if(!supported.length){if(files.length)toast('Choose PNG, JPEG or WebP image tiles.');return;}
    if(!window.crypto?.subtle){toast('Open the site over HTTPS or use the offline edition in a current browser.');return;}
    activeImport=true;$('open-images').disabled=$('open-folder').disabled=true;
    const keys=new Set(ownTiles.map(t=>t.record.key)), before=ownTiles.length;let failed=0;
    try {
      for(const f of supported){
        try {
          const path=f.webkitRelativePath||f.name;
          const hash=await crypto.subtle.digest('SHA-256',await f.arrayBuffer());
          const hex=Array.from(new Uint8Array(hash),v=>v.toString(16).padStart(2,'0')).join('');
          const key='tile:'+hex+':'+path;
          if(!keys.has(key)){keys.add(key);ownTiles.push(makeTile(f,path,key,M.inferSplit(path)));}
        } catch {failed++;}
      }
      if(ownTiles.length){if(ownTiles.length>before)ownPosition=before;switchCollection(false);}
      const added=ownTiles.length-before;
      toast((added?added+' image'+(added===1?'':'s')+' added.':'No new images added.')+(failed?' '+failed+' file(s) could not be read.':''));
    } finally {activeImport=false;$('open-images').disabled=$('open-folder').disabled=false;}
  }
  function exportDetails() {
    const format=$('export-format').value, list=collection(), reviewed=list.filter(t=>t.record.status==='reviewed');
    $('export-summary').textContent=(practice?'Practice collection':'My images')+' · '+reviewed.length+' reviewed of '+list.length+' tile'+(list.length===1?'':'s')+'.';
    const hints={yolo:'Downloads images and normalized YOLO labels for plaque detection and plaque type. Confirmed negative tiles get empty label files.',coco:'Downloads images and COCO annotations for detection and plaque type. Boxes use pixel coordinates.',csv:'Downloads one row per reviewed box and one row for each confirmed negative tile.',project:'Saves all annotation states, including drafts and flags. Keep the original image files for restoring this backup.'};
    $('format-hint').textContent=hints[format];$('export-submit').disabled=format!=='project'&&!reviewed.length;
    const unassigned=reviewed.filter(t=>t.record.split==='unassigned').length;
    $('split-hint').hidden=!unassigned||!['yolo','coco'].includes(format);
    $('split-hint').textContent=unassigned+' reviewed tile(s) will be kept in an unassigned folder.';
    $('export-error').textContent=format!=='project'&&!reviewed.length?'Mark a tile reviewed or choose a project backup.':'';
  }
  function download(blob,name) {
    const url=URL.createObjectURL(blob),link=document.createElement('a');link.href=url;link.download=name;
    document.body.append(link);link.click();link.remove();setTimeout(()=>URL.revokeObjectURL(url),60000);
  }
  $('export-form').onsubmit=async e=>{
    e.preventDefault();const btn=$('export-submit');if(btn.disabled)return;
    const format=$('export-format').value,tiles=collection().map(t=>({file:t.file,record:clone(t.record)})),reviewed=tiles.filter(t=>t.record.status==='reviewed');
    const base=practice?'plaque-practice':'plaque-annotations';btn.disabled=true;btn.textContent='Preparing…';$('export-error').textContent='';
    try {
      if(format==='project')download(new Blob([JSON.stringify(M.makeBackup(tiles.map(t=>t.record),practice),null,2)],{type:'application/json'}),base+'-project.json');
      else if(format==='csv')download(new Blob([M.csvBoxes(reviewed)],{type:'text/csv;charset=utf-8'}),base+'-boxes.csv');
      else download(await M.zip(M.datasetEntries(reviewed,format)),base+'-'+format+'.zip');
      $('export-dialog').close();toast('Download prepared.');
    } catch(error){$('export-error').textContent=error.message;}
    finally {btn.textContent='Download';btn.disabled=false;}
  };
  $('backup-input').onchange=async e=>{
    const file=e.target.files[0];e.target.value='';if(!file)return;
    try {
      const list=M.readBackup(JSON.parse(await file.text()));let count=0,skipped=0;
      for(const r of list){
        const prior=readRecord(r.key);
        if(prior&&prior.updated>r.updated){skipped++;continue;}
        writeRecord(r);for(const tile of [...ownTiles,...practiceTiles])if(tile.record.key===r.key)tile.record=r;
        count++;
      }
      $('guide').close();await openTile(current,true);
      toast('Restored '+count+' record(s).'+(skipped?' Kept '+skipped+' newer local record(s).':'')+' Reopen the same image files to see their boxes.');
    } catch(error){toast(error.message || 'The backup could not be read.');}
  };
  for(const el of document.querySelectorAll('[data-close]'))el.onclick=()=>$(el.dataset.close).close();
  for(const el of document.querySelectorAll('[data-class]'))el.onclick=()=>chooseClass(el.dataset.class);
  $('open-images').onclick=()=>$('image-input').click();$('open-folder').onclick=()=>$('folder-input').click();
  $('image-input').onchange=e=>importImages(e.target);$('folder-input').onchange=e=>importImages(e.target);
  $('show-practice').onclick=()=>switchCollection(true);$('show-own').onclick=()=>switchCollection(false);
  $('guide-open').onclick=()=>$('guide').showModal();$('restore').onclick=()=>$('backup-input').click();
  $('export-open').onclick=()=>{if(!collection().some(t=>t.record.status==='reviewed'))$('export-format').value='project';else $('export-format').value='yolo';exportDetails();$('export-dialog').showModal();};
  $('export-format').onchange=exportDetails;
  $('file-select').onchange=e=>openTile(Number(e.target.value));
  $('split-select').onchange=e=>change(r=>{r.split=e.target.value;});
  $('previous').onclick=()=>openTile(current-1);$('next').onclick=()=>openTile(current+1);
  $('draw').onclick=()=>setMode('draw');$('select').onclick=()=>setMode('select');
  $('undo').onclick=()=>undo();$('redo').onclick=()=>undo(true);
  for(const [name,fn] of [['zoom-in',v=>Math.min(4,v*1.25)],['zoom-out',v=>Math.max(.5,v/1.25)],['zoom-fit',()=>1]])$(name).onclick=()=>{zoom=fn(zoom);layout();render();};
  $('box-new').onclick=()=>coordEditor(-1);$('box-edit').onclick=()=>coordEditor(selected);$('box-delete').onclick=deleteBox;
  $('review').onclick=()=>change(r=>{if(r.boxes.length)r.status='reviewed';});
  $('negative').onclick=()=>change(r=>{if(!r.boxes.length)r.status='reviewed';});
  $('flag').onclick=()=>change(r=>{r.status='needs_review';});
  document.addEventListener('keydown',e=>{
    if(document.querySelector('dialog[open]')||/^(INPUT|SELECT|TEXTAREA)$/.test(e.target.tagName)||e.altKey)return;
    const key=e.key.toLowerCase();
    if((e.ctrlKey||e.metaKey)&&key==='z'){e.preventDefault();undo(e.shiftKey);return;}
    if(e.ctrlKey||e.metaKey||!ready)return;
    if(key==='1'||key==='2')chooseClass(key==='1'?'cored':'noncored');
    else if(key==='d'||key==='v')setMode(key==='d'?'draw':'select');
    else if(key==='delete'&&selected>=0){e.preventDefault();deleteBox();}
    else if(key==='escape'){gesture=null;selected=-1;render();}
  });
  window.addEventListener('storage',e=>{
    if(ready&&e.key===storePrefix+record().key&&e.newValue&&refreshSharedRecord())toast('Updated labels from another tab.');
  });
  new ResizeObserver(()=>{if(ready)layout();}).observe($('viewport'));
  if(document.documentElement.dataset.edition==='offline'){$('download-link').hidden=true;document.querySelector('.offline-tag').hidden=false;}
  try {const probe=storePrefix+'availability';localStorage.setItem(probe,'1');localStorage.removeItem(probe);}catch{storageWorking=false;}
  const bytes=Uint8Array.from(atob(window.PRACTICE_JPEG),c=>c.charCodeAt(0));
  const demo=new File([bytes],'practice-tile.jpg',{type:'image/jpeg'});practiceTiles.push(makeTile(demo,'practice-tile.jpg','practice:v7:1','unassigned'));
  openTile(0,true);
})();
