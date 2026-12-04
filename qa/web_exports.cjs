'use strict';
const assert=require('node:assert/strict'), fs=require('node:fs'), path=require('node:path');
const M=require('../web/model.js');
const out=path.resolve(__dirname,'../.qa-results');fs.mkdirSync(out,{recursive:true});
const mixed=[{label:'cored',x:8,y:10,w:16,h:24},{label:'noncored',x:40,y:35,w:15,h:13}];
function tile(name,status,boxes) {
  return {record:{path:name,key:'tile:'+name,width:64,height:64,split:M.inferSplit(name),status,boxes,updated:1},file:new Blob(['synthetic test tile'])};
}
async function main() {
  const tiles=[tile('validation/mixed.png','reviewed',mixed),tile('train/negative.png','reviewed',[]),tile('test/uncertain.png','needs_review',[])];
  assert.deepEqual(M.readBackup(M.makeBackup(tiles.map(t=>t.record),false)),tiles.map(t=>t.record));
  assert.throws(()=>M.readBackup({version:1,format:'plaque-annotator-browser',collection:'practice',records:[tiles[0].record]}));
  assert.throws(()=>M.datasetEntries(tiles,'yolo'));
  const reviewed=tiles.filter(t=>t.record.status==='reviewed');
  for(const format of ['yolo','coco']){
    const entries=M.datasetEntries(reviewed,format);fs.writeFileSync(path.join(out,format+'.zip'),Buffer.from(await (await M.zip(entries)).arrayBuffer()));
  }
  fs.writeFileSync(path.join(out,'boxes.csv'),M.csvBoxes(reviewed));
  const colliders=[tile('train/a/example.png','reviewed',mixed),tile('train/b/example.png','reviewed',mixed)];
  const names=M.datasetEntries(colliders,'yolo').map(e=>e[0]);
  assert(names.includes('plaque_types/labels/train/example__2.txt'));assert.equal(new Set(names).size,names.length);
  assert.equal(M.inferSplit('images/cored_priority/x.jpg'),'train');
  assert.equal(M.inferSplit('images/CERAD/x.jpg'),'test_cerad');
  console.log('Browser export, backup and duplicate-name checks passed.');
}
main().catch(e=>{console.error(e);process.exitCode=1;});
