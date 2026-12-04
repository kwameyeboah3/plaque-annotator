/* Pixel coordinates and class indices follow the v7 desktop export. */
(function (root) {
  'use strict';
  const classes = ['cored', 'noncored'];
  const splits = ['unassigned', 'train', 'val', 'test', 'test_cerad'];
  const statuses = ['unreviewed', 'draft', 'needs_review', 'reviewed'];
  const aliases = {train:'train', training:'train', validation:'val', valid:'val', val:'val', test:'test', 'hold-out':'test', hold_out:'test', 'test_set(hold_out)':'test', cerad:'test_cerad', 'test_set2(cerad)':'test_cerad', test_cerad:'test_cerad'};
  const trainGroups = new Set(['cored_priority','other_plaque_review','likely_negative_review','negative_controls','with_plaques','without_plaques','cored_only','noncored_only','negative_only','cored_noncored']);
  const enc = new TextEncoder();
  const basename = (path) => String(path).split(/[\\/]/).pop();
  function inferSplit(path) {
    const parts = String(path).toLowerCase().split(/[\\/]/).slice(0, -1);
    for (const part of parts) if (aliases[part]) return aliases[part];
    return parts.some(part => trainGroups.has(part)) ? 'train' : 'unassigned';
  }
  function validBox(box, width, height) {
    if (!box || !classes.includes(box.label)) return false;
    const {x,y,w,h} = box;
    return [x,y,w,h].every(Number.isSafeInteger) && x >= 0 && y >= 0 && w >= 2 && h >= 2 && x+w <= width && y+h <= height;
  }
  function cleanRecord(r) {
    if (!r || typeof r.key !== 'string' || !r.key || r.key.length > 5000 ||
        typeof r.path !== 'string' || !r.path || r.path.length > 4096 ||
        !splits.includes(r.split) || !statuses.includes(r.status) ||
        !Number.isSafeInteger(r.width) || !Number.isSafeInteger(r.height) || r.width < 0 || r.height < 0 ||
        r.width > 100000 || r.height > 100000 || !Array.isArray(r.boxes) || r.boxes.length > 10000 ||
        !r.boxes.every(b => validBox(b,r.width,r.height))) throw Error('The backup contains an invalid tile or box.');
    if ((r.status === 'reviewed' || r.boxes.length) && (!r.width || !r.height)) throw Error('A reviewed tile is missing its dimensions.');
    if (!r.key.startsWith('tile:') && r.key !== 'practice:v7:1') throw Error('This tile has an unknown project key.');
    return {key:r.key,path:r.path,width:r.width,height:r.height,split:r.split,status:r.status,
      boxes:r.boxes.map(({label,x,y,w,h}) => ({label,x,y,w,h})),updated:Number.isFinite(r.updated) ? r.updated : 0};
  }
  function makeBackup(records, practice) {
    return {format:'plaque-annotator-browser',version:1,collection:practice?'practice':'images',records:records.map(cleanRecord)};
  }
  function readBackup(data) {
    if (!data || data.format !== 'plaque-annotator-browser' || data.version !== 1 || !['practice','images'].includes(data.collection) || !Array.isArray(data.records)) throw Error('Choose a Plaque Annotator browser project backup (.json).');
    const seen = new Set();
    const records = data.records.map(cleanRecord);
    for (const r of records) {
      if ((r.key === 'practice:v7:1') !== (data.collection === 'practice') || seen.has(r.key)) throw Error('The backup contains mixed or duplicate tile identities.');
      seen.add(r.key);
    }
    return records;
  }
  function csv(rows) {
    function field(value) {
      let text = String(value ?? '');
      if (/^[=+\-@\t\r]/.test(text)) text = "'" + text;
      return '"' + text.replace(/"/g,'""') + '"';
    }
    return rows.map(row => row.map(field).join(',')).join('\r\n')+'\r\n';
  }
  function csvBoxes(tiles) {
    const rows = [['source','split','image','image_width','image_height','plaque_count','label','x','y','width','height']];
    for (const {record:r} of tiles) {
      for (const b of r.boxes.length ? r.boxes : [null]) rows.push([r.path,r.split,basename(r.path),r.width,r.height,r.boxes.length,b?b.label:'negative',b?.x,b?.y,b?.w,b?.h]);
    }
    return csv(rows);
  }
  function labelLines(r,typed) {
    return r.boxes.map(b => {
      const cls = typed ? classes.indexOf(b.label) : 0;
      const values=[(b.x+b.w/2)/r.width,(b.y+b.h/2)/r.height,b.w/r.width,b.h/r.height];
      return cls+' '+values.map(v=>v.toFixed(8)).join(' ')+'\n';
    }).join('');
  }
  function exportNames(tiles) {
    const used = new Set();
    return tiles.map(({record:r}) => {
      const file = basename(r.path).replace(/[<>:"|?*\u0000-\u001f]/g,'_');
      const at = file.lastIndexOf('.');
      const ext = at > 0 ? file.slice(at) : '';
      let base = (at > 0 ? file.slice(0,at) : file).replace(/[. ]+$/g,'').slice(0,145) || 'tile';
      if (/^(con|prn|aux|nul|com[1-9]|lpt[1-9])$/i.test(base)) base='tile_'+base;
      let stem = base, counter=2;
      while (used.has((r.split+'/'+stem).toLowerCase())) stem=base+'__'+counter++;
      used.add((r.split+'/'+stem).toLowerCase());
      return {stem,file:stem+ext};
    });
  }
  function datasetEntries(tiles,format) {
    if (!['yolo','coco'].includes(format)) throw Error('Unknown dataset format.');
    if (!tiles.length || tiles.some(t => t.record.status !== 'reviewed' || !t.file)) throw Error('Mark at least one available tile reviewed before exporting.');
    const names=exportNames(tiles), files=[], manifest=[['source','split','exported_image','boxes']];
    const splitNames=[...new Set(tiles.map(t=>t.record.split))];
    for (const [folder,typed] of [['detection',false],['plaque_types',true]]) {
      const groups=new Map();
      tiles.forEach(({record:r,file},i)=>{
        const n=names[i], imagePath='images/'+r.split+'/'+n.file;
        files.push([folder+'/'+imagePath,file]);
        if (!typed) manifest.push([r.path,r.split,n.file,r.boxes.length]);
        if (format==='yolo') {
          files.push([folder+'/labels/'+r.split+'/'+n.stem+'.txt',labelLines(r,typed)]);
          return;
        }
        if (!groups.has(r.split)) groups.set(r.split,{images:[],annotations:[],categories:typed?[{id:1,name:'cored'},{id:2,name:'non_cored'}]:[{id:1,name:'plaque'}]});
        const g=groups.get(r.split), id=g.images.length+1;
        g.images.push({id,file_name:imagePath,width:r.width,height:r.height});
        for (const b of r.boxes) g.annotations.push({id:g.annotations.length+1,image_id:id,category_id:typed?classes.indexOf(b.label)+1:1,bbox:[b.x,b.y,b.w,b.h],area:b.w*b.h,iscrowd:0});
      });
      if (format==='yolo') {
        const yaml=['# Paths are relative to this dataset.'];
        for (const s of ['train','val','test']) if (splitNames.includes(s)) yaml.push(s+': images/'+s);
        yaml.push('names:','  0: '+(typed?'cored':'plaque'));
        if (typed) yaml.push('  1: non_cored');
        files.push([folder+'/data.yaml',yaml.join('\n')+'\n']);
      } else for (const [s,g] of groups) files.push([folder+'/annotations/instances_'+s+'.json',JSON.stringify(g,null,2)]);
    }
    files.push(['export_manifest.csv',csv(manifest)]);
    if (splitNames.some(s=>s==='unassigned'||s==='test_cerad')) files.push(['split_notes.txt','Unassigned and CERAD test tiles are kept in their own folders. Set a training, validation or test split before training if those tiles belong in the standard dataset.\n']);
    return files;
  }
  const crcTable=Uint32Array.from({length:256},(_,index)=>{
    let n=index;
    for (let bit=0;bit<8;bit++) n=n&1 ? (0xedb88320^(n>>>1)) : n>>>1;
    return n>>>0;
  });
  async function crc32(blob) {
    let crc=0xffffffff;
    const reader=blob.stream().getReader();
    while (true) {
      const chunk=await reader.read(); if (chunk.done) break;
      for (const value of chunk.value) crc=(crc>>>8)^crcTable[(crc^value)&255];
    }
    return (crc^0xffffffff)>>>0;
  }
  function zipHeader(size) {
    const bytes=new Uint8Array(size), dv=new DataView(bytes.buffer);
    return {bytes,u16:(at,v)=>dv.setUint16(at,v,true),u32:(at,v)=>dv.setUint32(at,v,true)};
  }
  async function zip(entries) {
    const max=0xffffffff;
    if (entries.length>65535) throw Error('This collection exceeds the ZIP file-count limit. Export a smaller collection.');
    const chunks=[], central=[], seen=new Map();
    let offset=0, centralSize=0;
    const now=new Date(), dosTime=(now.getHours()<<11)|(now.getMinutes()<<5)|(now.getSeconds()>>1);
    const dosDate=((now.getFullYear()-1980)<<9)|((now.getMonth()+1)<<5)|now.getDate();
    for (const [path,value] of entries) {
      const name=enc.encode(path), data=value instanceof Blob?value:new Blob([value]);
      if (data.size>max || offset+30+name.length+data.size>max) throw Error('This export exceeds 4 GB. Export a smaller collection.');
      let crc=seen.get(data);
      if (crc===undefined) { crc=await crc32(data); if(value instanceof Blob) seen.set(data,crc); }
      const local=zipHeader(30); local.u32(0,0x04034b50); local.u16(4,20); local.u16(6,0x800);
      local.u16(10,dosTime); local.u16(12,dosDate); local.u32(14,crc); local.u32(18,data.size); local.u32(22,data.size); local.u16(26,name.length);
      const dir=zipHeader(46); dir.u32(0,0x02014b50); dir.u16(4,20); dir.u16(6,20); dir.u16(8,0x800);
      dir.u16(12,dosTime); dir.u16(14,dosDate); dir.u32(16,crc); dir.u32(20,data.size); dir.u32(24,data.size); dir.u16(28,name.length); dir.u32(42,offset);
      chunks.push(local.bytes,name,data); central.push(dir.bytes,name);
      offset+=30+name.length+data.size; centralSize+=46+name.length;
    }
    if(offset+centralSize+22>max) throw Error('This export exceeds 4 GB. Export a smaller collection.');
    const end=zipHeader(22); end.u32(0,0x06054b50); end.u16(8,entries.length); end.u16(10,entries.length); end.u32(12,centralSize); end.u32(16,offset);
    return new Blob([...chunks,...central,end.bytes],{type:'application/zip'});
  }
  const api={classes,splits,statuses,basename,inferSplit,validBox,cleanRecord,makeBackup,readBackup,csvBoxes,labelLines,datasetEntries,zip};
  if (typeof module!=='undefined'&&module.exports) module.exports=api;
  else root.PlaqueModel=api;
})(globalThis);
