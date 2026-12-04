#!/usr/bin/env python3
"""Plaque Annotator v7 — selectable image sources, export formats, full-screen image canvas with per-box class picker with live statistics, dual YOLO exports, and per-image breakdown.

Python 3.10+; no pip packages required. Images never leave your computer/server.

Windows example:
    py Plaque_Annotator_v7_Dataset_V3.py  # choose folder or images
    py Plaque_Annotator_v7_Dataset_V3.py --images "E:/Tiles/tiles/Manual_Annotation_Selection"
Hawk example (use SSH port forwarding to access the browser):
    python Plaque_Annotator_v7_Dataset_V3.py --images /path/to/V3_images_to_annotate --no-browser

Annotation JSON is saved as you work. Export reviewed images and YOLO annotations
from the 'Export dataset' button. Split folders are preserved, not randomized.
"""
from __future__ import annotations

import argparse
import secrets
import hmac
import http.cookies
import io
from datetime import timezone
import csv
import hashlib
import json
import math
import os
import shutil
import sys
import threading
import time
import urllib.parse
import webbrowser
from datetime import datetime
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

EXTENSIONS = {'.jpg', '.jpeg', '.png', '.webp'}
TYPES = ['cored', 'noncored']
MAP_SPLIT = {
    'train': 'train', 'training': 'train',
    'validation': 'val', 'valid': 'val', 'val': 'val',
    'hold-out': 'test', 'hold_out': 'test', 'test_set(hold_out)': 'test',
    'test': 'test', 'test_set2(cerad)': 'test_cerad', 'cerad': 'test_cerad'
}

HTML = r'''<!doctype html>
<html lang="en"><head><meta charset="utf-8"/><meta name="viewport" content="width=device-width,initial-scale=1"/>
<title>Plaque Annotator v7</title><style>
:root{color-scheme:light;--navy:#172e48;--blue:#176bb5;--line:#dbe2ea;--bg:#f3f6fa;--muted:#64748b;--green:#1c7e55}
*{box-sizing:border-box}body{margin:0;background:var(--bg);color:#19293a;font:14px system-ui,-apple-system,Segoe UI,sans-serif}
header{background:var(--navy);color:white;padding:13px 21px;display:flex;align-items:center;justify-content:space-between;gap:12px}
header strong{font-size:18px}header small{color:#c7d9eb}.wrap{display:grid;grid-template-columns:245px minmax(350px,1fr) 270px;gap:12px;padding:12px;max-width:1750px;margin:auto}
.panel{background:white;border:1px solid var(--line);border-radius:9px;padding:13px;min-width:0;box-shadow:0 2px 7px #122b4110}
h2{font-size:14px;margin:0 0 12px;color:#243953}.field{margin:9px 0}label{display:block;font-size:12px;font-weight:600;color:#45596d;margin-bottom:5px}
select,input[type=text],input[type=number]{width:100%;padding:8px;border:1px solid #c7d1dd;border-radius:6px;background:#fff;font-size:13px}
button{cursor:pointer;border:1px solid #c7d1dd;background:white;color:#24435a;border-radius:6px;padding:8px 11px;font-weight:600;font-size:13px}button:hover{background:#e9f3fb}button:disabled{opacity:.4;cursor:default}
button.primary{background:var(--blue);color:white;border-color:var(--blue)}button.primary:hover{background:#105996}button.success{background:var(--green);color:white;border-color:var(--green)}button.warn{background:#fff5e2;color:#8a5500;border-color:#eecb88}
.muted{color:var(--muted);font-size:12px}.muted strong{color:#233f5b}.row{display:flex;align-items:center;gap:7px;flex-wrap:wrap}.between{justify-content:space-between}
.hr{border-top:1px solid var(--line);margin:14px 0} .stats{line-height:1.7;font-size:12px}
.metricGrid{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:7px;margin:8px 0}
.metric{border:1px solid var(--line);border-radius:7px;padding:9px;background:#f9fbfe;min-width:0}
.metric .num{font-size:21px;line-height:1.25;font-weight:750;color:var(--navy);font-variant-numeric:tabular-nums}
.metric .lbl{font-size:11px;color:var(--muted);margin-top:4px}
.barRow{margin:11px 0}.barLabel{display:flex;justify-content:space-between;gap:10px;font-size:12px;margin-bottom:5px}
.miniBar{height:8px;border-radius:10px;background:#e7edf3;overflow:hidden}.miniBar>div{height:100%;background:#3b9779}
.dashboardTable{border-collapse:collapse;width:100%;font-size:11px}
.dashboardTable th,.dashboardTable td{padding:5px 3px;border-bottom:1px solid #e7edf3;text-align:right;white-space:nowrap}
.dashboardTable th:first-child,.dashboardTable td:first-child{text-align:left}
.dashboardTable th{color:#50677c;font-size:10px}
.miniHint{font-size:11px;color:var(--muted);line-height:1.5}
.goalForm{display:grid;grid-template-columns:1fr 1fr;gap:8px}
details summary{cursor:pointer;font-weight:650;color:#284e6f;font-size:12px;margin:7px 0}
.pbadge{border-radius:6px;background:#edf4fa;padding:7px 9px;display:inline-block;font-size:12px}
.canvasWrap{background:#1e2731;min-height:400px;max-height:78vh;overflow:auto;border-radius:7px;display:flex;align-items:flex-start;justify-content:flex-start;position:relative}
canvas{display:block;touch-action:none;cursor:crosshair;flex:none;background:#263440} .mainpanel{display:flex;flex-direction:column;gap:10px}
.topbar{display:flex;align-items:center;gap:7px;flex-wrap:wrap}.grow{flex:1}.filename{font-family:ui-monospace,Consolas,monospace;font-size:12px;word-break:break-all;color:#4b6177;line-height:1.45}
.classbtn{display:flex;align-items:center;width:100%;margin:6px 0;text-align:left;gap:9px}.classbtn.active{outline:2px solid #398ac7;background:#f1f7fc}
.swatch{width:13px;height:13px;border-radius:3px;display:inline-block;flex:none}.boxline{padding:6px;border-radius:5px;border:1px solid #dae2e8;display:flex;align-items:center;justify-content:space-between;margin:5px 0}
.boxline.selected{background:#edf5ff;border-color:#78a4d7}.smallbtn{padding:3px 7px;font-size:11px}.status{min-height:21px;font-size:12px;color:#566c84}
.tip{padding:9px;background:#f4f8fb;border-radius:6px;font-size:12px;line-height:1.7;color:#41556a}.progress{height:7px;background:#e2eaf1;border-radius:9px;overflow:hidden}.progress>div{height:100%;background:#3b9779;width:0}
#pageinfo{min-width:120px;text-align:center;font-size:12px}.hidden{display:none}
/* Full-height desktop workspace: only side panels scroll; entire image is visible in the center. */
html,body{height:100%;overflow:hidden}
header{height:54px;padding:7px 14px}
.wrap{max-width:none;height:calc(100dvh - 54px);grid-template-columns:225px minmax(0,1fr) 270px;align-items:stretch;gap:8px;padding:8px;min-height:0}
.panel{height:100%;min-height:0;overflow:auto;padding:10px}
main.panel{overflow:hidden;display:flex;flex-direction:column;gap:7px}
.canvasWrap{flex:1;min-height:0;max-height:none;height:auto;overflow:hidden;align-items:center;justify-content:center;border:1px solid #394453}
canvas{max-width:none;max-height:none}
.topbar{flex-shrink:0}.filename{flex-shrink:0;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
main.panel>.row{flex-shrink:0}.status{flex-shrink:0}
.classPopup{position:absolute;z-index:40;width:222px;max-width:calc(100% - 14px);padding:10px;border-radius:9px;background:#fff;border:1px solid #9aaec5;box-shadow:0 9px 30px #0005;color:#21364f}
.classPopup .popupTitle{font-size:12px;font-weight:750;margin-bottom:7px}.classPopup select{font-size:14px;padding:7px;background:#fff}
.classPopup .popupRow{display:flex;align-items:center;gap:6px;margin-top:7px}
.classPopup .popupRow button{padding:6px 9px;font-size:12px}
.classPopup .popupSwatch{width:14px;height:14px;border-radius:3px;flex:none;display:inline-block}
body.focus .wrap{grid-template-columns:minmax(0,1fr)}
body.focus .wrap>aside{display:none}
body.focus .wrap>main{grid-column:1}
@media(max-width:950px){.wrap{grid-template-columns:190px minmax(0,1fr) 215px;gap:5px;padding:5px}.panel{padding:7px}.topbar button{padding:6px 8px}.canvasWrap{min-height:0}}
@media(max-width:650px){header small{display:none}.wrap{grid-template-columns:minmax(0,1fr)}.wrap>aside{display:none}.wrap>main{grid-column:1}.topbar{gap:4px}.topbar button{padding:5px 7px}.canvasWrap{min-height:0}}
</style></head><body>
<header><div><strong>◻ Plaque Annotator v7</strong> <small>— annotate once, export detection + plaque type datasets</small></div><small>Images and annotations stay on your computer/server</small></header>
<div class="wrap">
<aside class="panel"><h2>Input images</h2>
<div class="tip"><b>Current source:</b><div id="sourceLabel" style="word-break:break-word">Loading…</div></div>
<div class="row" style="margin-top:9px"><button id="browseFolder">📁 Choose folder</button><button id="browseFiles">▧ Choose images</button></div>
<div class="miniHint" style="margin-top:6px">Choose files or a folder on the computer running Python. Changing sources saves each project's annotations separately. On Hawk use the command-line image path.</div>
<div class="hr"></div><h2>Browse images</h2>
<div class="field"><label>Dataset split</label><select id="split"><option value="">All splits</option></select></div>
<div class="field"><label>Pre-sort folder</label><select id="group"><option value="">All categories</option></select></div>
<div class="field"><label>Annotation status</label><select id="state"><option value="">All images</option><option value="unreviewed">Not yet completed</option><option value="reviewed">Reviewed</option><option value="needs_review">Needs expert review</option></select></div>
<div class="field"><label>Search filename or slide</label><input id="q" type="text" placeholder="e.g. NA4053"/></div>
<div class="row"><button id="apply" class="primary">Apply filters</button><button id="allbtn">Clear</button></div>
<div class="hr"></div><h2>Review progress</h2><div class="stats" id="stats">Loading images…</div><div class="progress"><div id="progressbar"></div></div>
<div class="hr"></div>
<h2>Live annotation dashboard</h2>
<div class="miniHint">Counts below include <b>reviewed tiles only</b>. Drafts are tracked separately. Changing the split filter updates this dashboard.</div>
<div class="metricGrid" id="dashMetrics"><div class="metric">Loading counts…</div></div>
<div id="dashClassBars"></div>
<div class="miniHint" id="dashBalance"></div>
<details><summary>Class annotation goals (optional)</summary>
<div class="miniHint">Optional targets for cored and noncored annotations. Zero disables a goal.</div>
<div class="goalForm"><div class="field"><label>Cored goal</label><input type="number" id="goalCored" min="0" step="1" value="0"></div><div class="field"><label>Noncored goal</label><input type="number" id="goalNoncored" min="0" step="1" value="0"></div></div>
<button id="saveGoals">Save goals</button><p class="miniHint" id="goalStatus"></p>
</details>
<details><summary>Counts by dataset split</summary><div id="splitCounts"></div></details>
<details><summary>Progress by WSI (200 tiles/WSI target)</summary><p class="miniHint">Numbers show reviewed tiles; tiles with multiple plaques count once.</p><div id="slideCounts"></div></details>
<details open><summary>Number of plaques per reviewed tile</summary>
<p class="miniHint">For example, “3 plaques” = number of reviewed images that contain exactly three annotated boxes. Zero means a verified negative tile.</p>
<div id="countDistribution"></div></details>
<details open><summary>Plaque-type combinations in tiles</summary>
<p class="miniHint">Counts are per image, not per plaque. A tile with cored and noncored plaques counts once under “Cored + Noncored”. Mixed-class tiles count once under Cored + Noncored.</p>
<div id="compositionCounts"></div></details>
<details><summary>Individual image breakdown</summary>
<p class="miniHint">Preview of reviewed images (up to 50). Download the CSV to see all reviewed images with the exact number of each plaque type.</p>
<div id="imageCounts"></div><a id="csvImages" href="/api/images.csv" download="reviewed_image_breakdown.csv">Download per-image breakdown CSV</a></details>
<div class="field"><a id="csvStats" href="/api/stats.csv" download="annotation_progress.csv">Download progress CSV</a></div>
<div class="hr"></div><div class="tip"><b>How to annotate</b><br/>1. Drag a rectangle around each plaque.<br/>2. Choose its type from the popup (last selection is preselected).<br/>3. Save &amp; mark reviewed.<br/><br/><b>Shortcuts:</b> 1–2 classes; ←/→ images; Delete removes selected box; Ctrl+S saves &amp; reviews; Esc closes dropdown.</div>
</aside>
<main class="panel mainpanel">
<div class="topbar"><button id="prev">◀ Previous</button><span id="pageinfo">—</span><button id="next">Next ▶</button><span class="grow"></span><button id="focusToggle" title="Toggle distraction-free full-width annotation">Focus image</button><label style="margin:0">Zoom</label><select id="zoom" style="width:118px"><option value="fit">Fit entire image</option><option value="0.5">50%</option><option value="0.75">75%</option><option value="1">100%</option><option value="1.5">150%</option><option value="2">200%</option></select></div>
<div class="filename" id="filename">Loading…</div>
<div class="canvasWrap" id="canvasWrap"><canvas id="canvas" width="1024" height="1024"></canvas>
  <div id="boxClassPopup" class="classPopup hidden" role="group" aria-label="Choose plaque type">
    <div class="popupTitle">Type of this plaque</div>
    <div class="row" style="flex-wrap:nowrap"><span id="popupSwatch" class="popupSwatch"></span><select id="popupClass" aria-label="Plaque type"></select></div>
    <div class="popupRow"><button id="popupApply" class="primary">✓ Apply class</button><button id="popupClose">Close</button></div>
    <div class="miniHint" style="margin-top:5px">Defaults to your last selected type.</div>
  </div>
</div>
<div class="row"><button class="success" id="complete">✓ Save &amp; mark reviewed</button><button class="primary" id="completeNext">Save &amp; next →</button><button id="negative">✓ No plaques (empty)</button><button class="warn" id="needs">⚑ Flag for my review</button><button id="sendExpert" class="primary">Send tile to expert</button><button id="unassignExpert">Remove from expert queue</button><button id="draft">Save draft</button><span class="grow"></span><button id="clearBoxes">Clear all boxes</button></div>
<div class="status" id="message"></div>
</main>
<aside class="panel right"><h2>Bounding-box classes</h2>
<div class="classgrid" id="classes"></div>
<div class="tip" style="margin-top:12px"><b>Important:</b> Folder names or model screening results are <em>not</em> ground-truth labels. Annotate every visible cored and noncored plaque manually. If uncertain about a plaque type, flag the tile for review; do not guess.</div>
<div class="hr"></div><h2>Boxes on this tile <span id="nboxes"></span></h2><div id="boxlist" class="muted">None yet</div>
<div class="hr"></div><h2>Selected expert review</h2><div id="expertStatus" class="miniHint">No image selected</div><div class="row" style="margin-top:8px"><a href="/owner/reviews" target="_blank">Review queue & expert feedback</a></div><div class="hr"></div><h2>Export for model training</h2><p class="muted">Only completed/reviewed images are exported. Preserve the original split; no random re-splitting. Generates a YOLO detection dataset and a separate plaque-type detection dataset.</p>
<div class="field"><label>Export format</label><select id="exportFormat">
<option value="yolo_both">YOLO — detection AND plaque types</option>
<option value="yolo_detection">YOLO — single-class plaque detection</option>
<option value="yolo_types">YOLO — cored / noncored</option>
<option value="coco_detection">COCO JSON — single-class plaque</option>
<option value="coco_types">COCO JSON — plaque types</option>
<option value="csv">CSV — boxes and image counts</option>
<option value="all">All formats</option>
</select></div>
<div class="field"><label>Export destination (optional)</label><input id="exportDir" type="text" placeholder="Default: project/exports"/></div>
<div class="row"><button id="browseExport">Choose export folder</button><button class="primary" id="export">Export selected format</button></div>
<p id="exportInfo" class="muted"></p>
</aside>
</div>
<script>
'use strict';
const CLASS=[{id:'cored',title:'Cored',color:'#fb6b46'},{id:'noncored',title:'Noncored',color:'#39b7f6'}];
const $=id=>document.getElementById(id);const canvas=$('canvas'),ctx=canvas.getContext('2d');
let items=[],page=1,pages=1,total=0,offset=0,index=0,activeId='',img=null,boxes=[],selected=-1,curClass='cored',imgW=1024,imgH=1024,status='unreviewed',act=null,dirty=false,fetchToken=0;
try{const prev=localStorage.getItem('plaque_annotator_last_class');if(CLASS.some(c=>c.id===prev))curClass=prev}catch(_e){}
const PAGE_SIZE=80;
function msg(s,good=true){$('message').textContent=s;$('message').style.color=good?'#196849':'#ac442d'}
function qs(){return new URLSearchParams({split:$('split').value,group:$('group').value,state:$('state').value,q:$('q').value,page:String(page),page_size:String(PAGE_SIZE)}).toString()}
async function req(path,body){let opts=body===undefined?{}:{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(body)};if(body!==undefined)opts.headers['X-CSRF-Token']=window.__csrf;const res=await fetch(path,opts);let out=await res.json();if(!res.ok)throw new Error(out.error||String(res.status));return out}
function rememberClass(label){if(!CLASS.some(c=>c.id===label))return;curClass=label;try{localStorage.setItem('plaque_annotator_last_class',label)}catch(_e){};renderClasses()}
function renderClasses(){let div=$('classes');div.innerHTML='';CLASS.forEach((c,i)=>{let btn=document.createElement('button');btn.className='classbtn'+(c.id===curClass?' active':'');btn.innerHTML=`<span class="swatch" style="background:${c.color}"></span><span>${i+1}. ${c.title}</span>`;btn.onclick=()=>{rememberClass(c.id);hideClassPopup();draw();renderBoxes()};div.appendChild(btn)})}
let popupBox=-1;
function hideClassPopup(){popupBox=-1;$('boxClassPopup').classList.add('hidden')}
function changePopupSwatch(){const c=CLASS.find(c=>c.id===$('popupClass').value)||CLASS[0];$('popupSwatch').style.background=c.color}
function openClassPopup(i){if(!img||i<0||i>=boxes.length)return;popupBox=i;selected=i;
 const picker=$('popupClass');picker.innerHTML='';CLASS.forEach(c=>picker.add(new Option(c.title,c.id)));
 // Retain last-used category for a newly drawn box, but use existing label for a reopened box.
 picker.value=boxes[i].label||curClass;changePopupSwatch();const pop=$('boxClassPopup');pop.classList.remove('hidden');
 const b=bounds(boxes[i]);const imageRect=canvas.getBoundingClientRect();const stageRect=$('canvasWrap').getBoundingClientRect();
 const xp=(imageRect.left-stageRect.left)+(b.x+b.w)/imgW*imageRect.width+8;
 const yp=(imageRect.top-stageRect.top)+(b.y+b.h)/imgH*imageRect.height+8;
 const pw=pop.offsetWidth||222,ph=pop.offsetHeight||148;
 pop.style.left=Math.max(6,Math.min(xp,stageRect.width-pw-7))+'px';
 pop.style.top=Math.max(6,Math.min(yp,stageRect.height-ph-7))+'px';picker.focus();draw();renderBoxes()}
function applyClassPopup(){if(popupBox<0)return;const label=$('popupClass').value;boxes[popupBox].label=label;rememberClass(label);hideClassPopup();autosave();draw();renderBoxes();msg(`Set plaque ${selected+1} to ${CLASS.find(c=>c.id===label).title}`)}
$('popupClass').addEventListener('change',changePopupSwatch);
$('popupClass').addEventListener('keydown',e=>{if(e.key==='Enter'){e.preventDefault();applyClassPopup()}else if(e.key==='Escape'){e.preventDefault();hideClassPopup()}});
$('popupApply').onclick=applyClassPopup;
$('popupClose').onclick=hideClassPopup;
$('focusToggle').onclick=()=>{document.body.classList.toggle('focus');$('focusToggle').textContent=document.body.classList.contains('focus')?'Show panels':'Focus image';requestAnimationFrame(resizeCanvas)};
function normSplit(s){return (s||'').toLowerCase()}
async function updateSourceInfo(){let meta=await req('/api/meta');$('sourceLabel').textContent=meta.source;
 $('sourceLabel').title=meta.project;const s=$('split'),g=$('group');s.innerHTML='<option value="">All splits</option>';g.innerHTML='<option value="">All categories</option>';
 meta.splits.forEach(k=>s.add(new Option(k,k)));meta.groups.forEach(k=>g.add(new Option(k,k)));
 $('state').value='';$('q').value='';page=1;items=[];await loadList(false);await refreshProgress()}
async function init(){renderClasses();try{await updateSourceInfo();window.addEventListener('resize',resizeCanvas)}catch(e){msg('Could not load app: '+e.message,false)}}
async function chooseSource(mode){try{await saveDraftIfDirty();msg('Opening file picker on the Python computer…');
 const result=await req('/api/source',{mode});await updateSourceInfo();msg(`Loaded ${result.total.toLocaleString()} image(s) from ${result.source}`)
 }catch(e){msg('Image selection: '+e.message,false)}}
$('browseFolder').onclick=()=>chooseSource('folder');$('browseFiles').onclick=()=>chooseSource('files');
$('browseExport').onclick=async()=>{try{let r=await req('/api/browse-export',{});if(r.directory)$('exportDir').value=r.directory;else msg('No export folder selected. Default project directory will be used.')}catch(e){msg('Export folder selection: '+e.message,false)}};
async function loadList(keep=false){let old=activeId;try{let data=await req('/api/list?'+qs());items=data.items;page=data.page;pages=data.pages;total=data.total;offset=data.offset;
if(!items.length){activeId='';img=null;boxes=[];$('filename').textContent='No images match the selected filters';$('pageinfo').textContent='0 images';draw();updateStats(data);await refreshProgress();return}
let at=keep?items.findIndex(x=>x.id===old):-1;index=at>=0?at:0;await openImage(index);updateStats(data);await refreshProgress()}catch(e){msg('Loading failed: '+e.message,false)}}
function updateStats(data){$('stats').innerHTML=`<strong>${data.total.toLocaleString()}</strong> matching tiles<br/><strong>${data.reviewed.toLocaleString()}</strong> reviewed in all source images<br/><strong>${data.needs_review.toLocaleString()}</strong> marked for expert review`;$('progressbar').style.width=data.all_total?`${Math.min(100,data.reviewed/data.all_total*100)}%`:'0%'}
const fmt=n=>(Number(n)||0).toLocaleString();
const hesc=s=>String(s).replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
function dataTable(headers,rows,emptyText='No reviewed images yet') {
 if(!rows.length)return `<p class="miniHint">${emptyText}</p>`;
 const head=headers.map(h=>`<th>${hesc(h)}</th>`).join('');
 const body=rows.map(r=>`<tr>${r.map(c=>`<td title="${hesc(c)}">${hesc(c)}</td>`).join('')}</tr>`).join('');
 return `<div style="max-height:270px;overflow:auto"><table class="dashboardTable"><thead><tr>${head}</tr></thead><tbody>${body}</tbody></table></div>`;
}

function bar(label,n,max,color){let pct=max?Math.max(0,Math.min(100,100*n/max)):0;return `<div class="barRow"><div class="barLabel"><b>${label}</b><span>${fmt(n)}</span></div><div class="miniBar"><div style="width:${pct}%;background:${color}"></div></div></div>`}
async function refreshProgress(){
  try{
    const split=$('split').value;
    const data=await req('/api/stats?split='+encodeURIComponent(split));
    const x=data.scope, a=x.labels, goal=data.goals;
    const metric=(v,label)=>`<div class="metric"><div class="num">${fmt(v)}</div><div class="lbl">${label}</div></div>`;
    $('dashMetrics').innerHTML=metric(x.plaques,'Plaques/boxes reviewed')+metric(x.reviewed,'Tiles reviewed')+metric(x.negative,'Verified empty tiles')+metric(x.drafts,'Draft tiles (not final)');
    const max=Math.max(a.cored,a.noncored,1);
    const g1=!split&&goal.cored>0?` / ${fmt(goal.cored)} target`:'';
    const g2=!split&&goal.noncored>0?` / ${fmt(goal.noncored)} target`:'';
    $('dashClassBars').innerHTML=bar('Cored'+g1,a.cored,max,'#fb6b46')+bar('Noncored'+g2,a.noncored,max,'#39b7f6');
    let s=[];
    if(a.cored&&a.noncored){let low=a.cored<a.noncored?'Cored':'Noncored';s.push(`${low} currently has fewer reviewed boxes. This does not establish the ideal biological class balance.`)}
    if(!split&&goal.cored>0)s.push(`Cored goal remaining: ${fmt(Math.max(0,goal.cored-a.cored))}`);
    if(!split&&goal.noncored>0)s.push(`Noncored goal remaining: ${fmt(Math.max(0,goal.noncored-a.noncored))}`);
    s.push(`Reviewed positive tiles: ${fmt(x.positive)}; tiles marked for expert review: ${fmt(x.needs_review)}.`);
    $('dashBalance').textContent=s.join(' ');
    if(document.activeElement!==$('goalCored'))$('goalCored').value=goal.cored;
    if(document.activeElement!==$('goalNoncored'))$('goalNoncored').value=goal.noncored;
    let rows=data.splits.map(r=>`<tr><td>${hesc(r.split)}</td><td>${fmt(r.reviewed)}/${fmt(r.total)}</td><td>${fmt(r.negative)}</td><td>${fmt(r.labels.cored)}</td><td>${fmt(r.labels.noncored)}</td></tr>`).join('');
    $('splitCounts').innerHTML=`<div style="overflow:auto"><table class="dashboardTable"><thead><tr><th>Split</th><th>Reviewed</th><th>Neg</th><th>Cored</th><th>Noncored</th></tr></thead><tbody>${rows}</tbody></table></div>`;
    const slides=data.slides.slice(0,90).map(r=>`<tr><td title="${hesc(r.slide)}">${hesc(r.slide.length>22?r.slide.slice(0,19)+'…':r.slide)}</td><td>${fmt(r.reviewed)}/${fmt(data.tile_target_per_wsi)}</td><td>${fmt(r.labels.cored)}</td><td>${fmt(r.labels.noncored)}</td></tr>`).join('');
    $('slideCounts').innerHTML=`<div style="overflow:auto;max-height:300px"><table class="dashboardTable"><thead><tr><th>WSI</th><th>Tiles</th><th>Cored</th><th>Noncored</th></tr></thead><tbody>${slides}</tbody></table></div>`;
    const dist=data.plaques_per_image || [];
    $('countDistribution').innerHTML=dataTable(['Plaques / tile','Images'],dist.map(r=>[r.count,fmt(r.images)]));
    const combos=data.type_combinations || [];
    $('compositionCounts').innerHTML=dataTable(['Types in tile','Images'],combos.map(r=>[r.combination,fmt(r.images)]));
    const detail=data.reviewed_images_preview || [];
    $('imageCounts').innerHTML=dataTable(['Tile','Total','Cored','Noncored'],detail.map(r=>[r.path,r.total,r.cored,r.noncored]));
    $('csvImages').href='/api/images.csv?split='+encodeURIComponent(split);
    $('csvStats').href='/api/stats.csv?split='+encodeURIComponent(split);
  }catch(e){$('dashMetrics').textContent='Dashboard unavailable: '+e.message}
}
$('saveGoals').onclick=async()=>{try{let goal={cored:Number($('goalCored').value),noncored:Number($('goalNoncored').value)};await req('/api/goals',goal);$('goalStatus').textContent='Saved for this annotation project.';await refreshProgress()}catch(e){$('goalStatus').textContent='Could not save goals: '+e.message}};
async function openImage(n){if(n<0||n>=items.length)return;hideClassPopup();index=n;const item=items[index],token=++fetchToken;activeId=item.id;selected=-1;act=null;dirty=false;img=null;draw();$('filename').textContent=item.path;
$('pageinfo').textContent=`${offset+index+1} / ${total} • page ${page}/${pages}`;
try{let r=await req('/api/annotation?id='+encodeURIComponent(item.id));if(token!==fetchToken)return;boxes=r.boxes||[];status=r.status||'unreviewed';imgW=r.width||1024;imgH=r.height||1024;let newimg=new Image();newimg.onload=()=>{if(token!==fetchToken)return;img=newimg;imgW=newimg.naturalWidth;imgH=newimg.naturalHeight;canvas.width=imgW;canvas.height=imgH;resizeCanvas();renderBoxes();refreshExpertStatus();msg(`Status: ${status} • ${boxes.length} box(es)`)};newimg.onerror=()=>msg('Cannot load image: '+item.path,false);newimg.src='/api/image?id='+encodeURIComponent(item.id)
}catch(e){msg('Could not read annotation: '+e.message,false)}}
async function navigate(direction){await saveDraftIfDirty();let n=index+direction;if(n>=items.length){if(page<pages){page++;await loadList(false)}else msg('End of matching images')}else if(n<0){if(page>1){page--;await loadList(false);await openImage(items.length-1)}else msg('Beginning of matching images')}else await openImage(n)}
async function saveDraftIfDirty(){if(dirty)await save('unreviewed',true)}
async function save(which='unreviewed',silent=false){if(!activeId)return;let body={id:activeId,boxes,width:imgW,height:imgH,status:which};try{await req('/api/save',body);status=which;dirty=false;if(!silent)msg(`Saved. Status: ${which} • ${boxes.length} boxes`);renderBoxes();await refreshProgress()}catch(e){msg('SAVE FAILED: '+e.message,false);throw e}}
let autosaver=null;function autosave(){dirty=true;clearTimeout(autosaver);let id=activeId;autosaver=setTimeout(()=>{if(activeId===id&&dirty)save('unreviewed',true).catch(()=>{})},500)}
function viewScale(){if($('zoom').value==='fit'){
 const stage=$('canvasWrap');return Math.max(.05,Math.min(2.5,(stage.clientWidth-16)/imgW,(stage.clientHeight-16)/imgH))
 }return Number($('zoom').value)}
function resizeCanvas(){if(!img)return;hideClassPopup();const stage=$('canvasWrap'),isFit=$('zoom').value==='fit';stage.style.overflow=isFit?'hidden':'auto';stage.style.justifyContent=isFit?'center':'flex-start';stage.style.alignItems=isFit?'center':'flex-start';const s=viewScale();canvas.style.width=(imgW*s)+'px';canvas.style.height=(imgH*s)+'px';draw()}
function pt(e){const r=canvas.getBoundingClientRect();return {x:Math.max(0,Math.min(imgW,(e.clientX-r.left)*imgW/r.width)),y:Math.max(0,Math.min(imgH,(e.clientY-r.top)*imgH/r.height))}}
function bounds(b){return {x:Math.min(b.x,b.x+b.w),y:Math.min(b.y,b.y+b.h),w:Math.abs(b.w),h:Math.abs(b.h)}}
function draw(){ctx.clearRect(0,0,canvas.width,canvas.height);if(!img)return;ctx.drawImage(img,0,0,imgW,imgH);let drawBox=(b,i,preview=false)=>{let {x,y,w,h}=bounds(b),c=CLASS.find(c=>c.id===b.label)||CLASS[0];ctx.lineWidth=i===selected?4:2.5;ctx.strokeStyle=c.color;ctx.strokeRect(x,y,w,h);ctx.fillStyle=c.color;let label=c.title+(preview?' (drawing)':'');ctx.font='bold 15px sans-serif';let tw=ctx.measureText(label).width+12;ctx.fillRect(x,Math.max(0,y-23),tw,23);ctx.fillStyle='#10243b';ctx.fillText(label,x+6,Math.max(17,y-7));if(i===selected&&!preview){ctx.fillStyle='#fff';ctx.strokeStyle='#1a334a';for(let [hx,hy] of [[x,y],[x+w,y],[x,y+h],[x+w,y+h]]){ctx.fillRect(hx-5,hy-5,10,10);ctx.strokeRect(hx-5,hy-5,10,10)}}};boxes.forEach((b,i)=>drawBox(b,i));if(act&&act.kind==='new')drawBox({x:act.x,y:act.y,w:act.dx,h:act.dy,label:curClass},-1,true)}
function boxHit(p){const radius=14/viewScale();for(let i=boxes.length-1;i>=0;i--){let b=bounds(boxes[i]);for(let [corner,hx,hy] of [['tl',b.x,b.y],['tr',b.x+b.w,b.y],['bl',b.x,b.y+b.h],['br',b.x+b.w,b.y+b.h]])if(Math.abs(p.x-hx)<radius&&Math.abs(p.y-hy)<radius)return {index:i,kind:'resize',corner};if(p.x>=b.x&&p.x<=b.x+b.w&&p.y>=b.y&&p.y<=b.y+b.h)return {index:i,kind:'move'}}return null}
canvas.addEventListener('pointerdown',e=>{if(!img)return;hideClassPopup();canvas.setPointerCapture(e.pointerId);let p=pt(e),hit=boxHit(p);if(hit){selected=hit.index;act={...hit,start:p,old:{...boxes[hit.index]}}}else{selected=-1;act={kind:'new',x:p.x,y:p.y,dx:0,dy:0}}draw();renderBoxes()});
canvas.addEventListener('pointermove',e=>{if(!act)return;let p=pt(e);if(act.kind==='new'){act.dx=p.x-act.x;act.dy=p.y-act.y}else if(act.kind==='move'){let b=act.old;boxes[act.index].x=Math.round(Math.max(0,Math.min(imgW-b.w,b.x+p.x-act.start.x)));boxes[act.index].y=Math.round(Math.max(0,Math.min(imgH-b.h,b.y+p.y-act.start.y)))}else if(act.kind==='resize'){let b=bounds(act.old),left=b.x,top=b.y,right=b.x+b.w,bottom=b.y+b.h;if(act.corner.includes('l'))left=p.x;else right=p.x;if(act.corner.includes('t'))top=p.y;else bottom=p.y;let x=Math.min(left,right),y=Math.min(top,bottom);boxes[act.index]={...boxes[act.index],x:Math.round(x),y:Math.round(y),w:Math.round(Math.abs(right-left)),h:Math.round(Math.abs(bottom-top))}}draw()});
canvas.addEventListener('pointerup',()=>{if(!act)return;let a=act;act=null;if(a.kind==='new'){let b=bounds({x:a.x,y:a.y,w:a.dx,h:a.dy});if(b.w>=5&&b.h>=5){boxes.push({x:Math.round(b.x),y:Math.round(b.y),w:Math.round(b.w),h:Math.round(b.h),label:curClass});selected=boxes.length-1;autosave();draw();renderBoxes();openClassPopup(selected)}}else{let b=boxes[a.index];if(b.w<5||b.h<5)boxes[a.index]=a.old;else autosave()}draw();renderBoxes()});
canvas.addEventListener('pointercancel',()=>{act=null;draw()});
canvas.addEventListener('dblclick',e=>{const hit=boxHit(pt(e));if(hit)openClassPopup(hit.index)});
function renderBoxes(){$('nboxes').textContent=`(${boxes.length})`;let div=$('boxlist');div.innerHTML='';if(!boxes.length){div.textContent='No boxes. For genuinely negative tiles, use “No plaques (empty)” to mark reviewed.';return}boxes.forEach((b,i)=>{let c=CLASS.find(c=>c.id===b.label)||CLASS[0];let line=document.createElement('div');line.className='boxline'+(i===selected?' selected':'');let txt=document.createElement('span');txt.textContent=`${i+1}. (${b.x},${b.y})`;txt.style.cursor='pointer';txt.onclick=()=>{openClassPopup(i)};let sel=document.createElement('select');sel.style.width='105px';sel.style.padding='4px';CLASS.forEach(cc=>sel.add(new Option(cc.title,cc.id)));sel.value=b.label;sel.onchange=()=>{boxes[i].label=sel.value;rememberClass(sel.value);autosave();draw();renderBoxes()};let del=document.createElement('button');del.className='smallbtn';del.textContent='✕';del.title='Delete box';del.onclick=()=>{boxes.splice(i,1);selected=-1;autosave();draw();renderBoxes()};line.append(txt,sel,del);div.appendChild(line)})}
$('apply').onclick=async()=>{await saveDraftIfDirty();page=1;await loadList()};$('allbtn').onclick=async()=>{for(let k of ['split','group','state','q'])$(k).value='';page=1;await loadList()};$('prev').onclick=()=>navigate(-1);$('next').onclick=()=>navigate(1);$('zoom').onchange=resizeCanvas;
$('complete').onclick=()=>save('reviewed');$('completeNext').onclick=async()=>{await save('reviewed');await navigate(1)};$('needs').onclick=()=>save('needs_review');$('draft').onclick=()=>save('unreviewed');$('negative').onclick=async()=>{if(boxes.length&&!confirm('Remove all boxes and mark this image reviewed as having NO plaques?'))return;boxes=[];selected=-1;draw();renderBoxes();await save('reviewed')};$('clearBoxes').onclick=()=>{if(boxes.length&&confirm('Delete all bounding boxes on this image?')){boxes=[];selected=-1;autosave();draw();renderBoxes()}};
$('export').onclick=async()=>{let btn=$('export');btn.disabled=true;$('exportInfo').textContent='Preparing selected export; this can take time for large datasets…';try{await saveDraftIfDirty();let data=await req('/api/export',{format:$('exportFormat').value,directory:$('exportDir').value.trim()});$('exportInfo').textContent=`Exported ${data.images} image records (${data.typed_images} fully typed) to ${data.output}. ${data.skipped_untyped} reviewed images excluded from typed exports.`;msg('Export complete!')}catch(e){$('exportInfo').textContent='Export failed: '+e.message;msg('Export failed',false)}finally{btn.disabled=false}};
document.addEventListener('keydown',e=>{if(e.target instanceof HTMLInputElement||e.target instanceof HTMLSelectElement){if(e.key==='Escape')hideClassPopup();return;}if(e.ctrlKey&&e.key.toLowerCase()==='s'){e.preventDefault();save('reviewed');return}if(e.key==='ArrowLeft'){e.preventDefault();navigate(-1)}else if(e.key==='ArrowRight'){e.preventDefault();navigate(1)}else if((e.key==='Delete'||e.key==='Backspace')&&selected>=0){boxes.splice(selected,1);selected=-1;autosave();draw();renderBoxes()}else if(e.key==='Escape'){hideClassPopup();selected=-1;draw();renderBoxes()}else if(/^[1-5]$/.test(e.key)){rememberClass(CLASS[Number(e.key)-1].id)}});
window.addEventListener('beforeunload',e=>{if(dirty){e.preventDefault();e.returnValue=''}});

async function refreshExpertStatus(){
 if(!activeId)return;try{const x=await req('/api/review/status?id='+encodeURIComponent(activeId));
 $('expertStatus').textContent=x.assigned?('Assigned for expert review. Status: '+x.review_status+(x.comment?' • '+x.comment:'')):'Not assigned to expert.';
 $('sendExpert').disabled=x.assigned;$('unassignExpert').disabled=!x.assigned;
 }catch(e){$('expertStatus').textContent='Expert queue status unavailable: '+e.message}}
$('sendExpert').onclick=async()=>{if(!activeId)return;try{
 await saveDraftIfDirty();await req('/api/review/assign',{id:activeId,assigned:true});
 await refreshExpertStatus();msg('This tile was added to the pathologist review queue.');
 }catch(e){msg(e.message,false)}};
$('unassignExpert').onclick=async()=>{if(!activeId)return;if(!confirm('Remove this tile from the reviewer queue? Existing expert feedback will be retained.'))return;try{
 await req('/api/review/assign',{id:activeId,assigned:false});await refreshExpertStatus();msg('Tile removed from the pathologist queue.');
 }catch(e){msg(e.message,false)}};

init();
</script></body></html>'''


class AnnotationStore:
    def __init__(self, images_root: Path, project_root: Path, selected_files=None):
        self.images_root = images_root.resolve()
        self.project_root = project_root.resolve()
        if self.project_root == self.images_root or self.images_root in self.project_root.parents:
            raise ValueError('Project folder must be OUTSIDE the images folder to prevent re-indexing exported images.')
        self.annotation_dir = self.project_root / 'annotations'
        self.annotation_dir.mkdir(parents=True, exist_ok=True)
        self.lock = threading.RLock()
        self.images = {}
        self.files = []
        self.saved = {}
        self.selected_files = list(selected_files) if selected_files is not None else None
        self._scan()
        self._load_existing()

    def _scan(self):
        print('Indexing images (large datasets may take a short while)…', flush=True)
        if self.selected_files is None:
            def iterator():
                for root, dirs, files in os.walk(self.images_root):
                    dirs[:] = sorted(d for d in dirs if not d.startswith('.'))
                    for name in sorted(files):
                        yield Path(root) / name
            paths = iterator()
        else:
            paths = sorted(set(p.resolve() for p in self.selected_files))
        for p in paths:
            if p.suffix.lower() not in EXTENSIONS or not p.is_file():continue
            try:rel = p.relative_to(self.images_root).as_posix()
            except ValueError:continue
            parts = Path(rel).parts
            raw_split = parts[0] if len(parts) > 1 else self.images_root.name
            groups=('cored_priority','other_plaque_review','likely_negative_review','negative_controls','with_plaques','without_plaques','cored_only','noncored_only','negative_only','cored_noncored')
            group = next((c for c in groups if c in parts), 'other')
            if raw_split.lower() in MAP_SPLIT:
                split = raw_split.lower()
            elif raw_split.lower() in groups or self.images_root.name.lower() in ('cored_priority','other_plaque_review','likely_negative_review'):
                split = 'train'
            else:
                split = 'unassigned'
            if len(parts) > 3:
                slide = parts[1]
            elif len(parts) > 2 and group in ('with_plaques','without_plaques'):
                slide = parts[1]
            elif '__' in p.name:
                slide = p.name.split('__',1)[0]
            elif p.name.upper().startswith('NA') and '_x' in p.stem:
                slide = p.stem.split('_x',1)[0]
            else:
                slide = p.stem.split('_1024_')[0]
            fid = hashlib.sha1(rel.encode('utf-8')).hexdigest()[:20]
            rec = dict(id=fid,path=rel,split=split,group=group,slide=slide,filename=p.name)
            self.images[fid] = (p, rec)
            self.files.append(rec)
        self.files.sort(key=lambda r:(r['split'],r['group'],r['slide'],r['filename']))
        print(f'Indexed {len(self.files):,} images from {self.images_root}', flush=True)

    def _load_existing(self):
        for p in self.annotation_dir.glob('*.json'):
            try:
                rec = json.loads(p.read_text(encoding='utf8'))
                fid = rec.get('id')
                if fid in self.images:
                    if any(b.get('label') not in TYPES for b in rec.get('boxes',[])):
                        print('[WARN] Skipping incompatible legacy annotation:',p.name,flush=True)
                        continue
                    self.saved[fid] = rec
            except (ValueError, OSError):
                pass
        print(f'Loaded {len(self.saved):,} saved annotations from {self.project_root}', flush=True)

    def _goals_path(self):
        return self.project_root / 'annotation_goals.json'

    def get_goals(self):
        try:
            val = json.loads(self._goals_path().read_text(encoding='utf8'))
            return {x: max(0, int(val.get(x, 0))) for x in ('cored', 'noncored')}
        except (OSError, ValueError, TypeError):
            return {'cored': 0, 'noncored': 0}

    def set_goals(self, payload):
        goals = {}
        for k in ('cored','noncored'):
            v = payload.get(k,0)
            if isinstance(v,bool) or not isinstance(v,(int,float)) or not math.isfinite(v) or v < 0 or v > 10000000 or int(v)!=v:
                raise ValueError(f'Invalid goal: {k}')
            goals[k]=int(v)
        with self.lock:
            tmp = self.project_root / 'annotation_goals.json.tmp'
            tmp.write_text(json.dumps(goals,indent=2),encoding='utf8')
            os.replace(tmp,self._goals_path())
        return {'ok':True,'goals':goals}

    @staticmethod
    def _image_counts(info, ann):
        counts={k:0 for k in TYPES}
        for box in ann.get('boxes',[]):
            label=box.get('label')
            if label in counts:
                counts[label]+=1
        total=sum(counts.values())
        if not total:
            combination='Negative (0 plaques)'
        else:
            labels=[{'cored':'Cored','noncored':'Noncored'}[k]
                    for k in ('cored','noncored')
                    if counts[k]>0]
            combination=' + '.join(labels)
        return dict(path=info['path'],split=info['split'],slide=info['slide'],
                    filename=info['filename'],total=total,combination=combination,
                    cored=counts['cored'],noncored=counts['noncored'])

    def reviewed_image_breakdown(self, split_filter=''):
        # Report only saved reviewed records; drafts and items needing review are excluded.
        with self.lock:
            saved=[(self.images[fid][1],ann) for fid,ann in self.saved.items()
                   if fid in self.images and ann.get('status')=='reviewed'
                   and (not split_filter or self.images[fid][1]['split']==split_filter)]
        records=[self._image_counts(info,ann) for info,ann in saved]
        records.sort(key=lambda r:(r['split'],r['slide'],r['filename']))
        return records

    def image_breakdown_csv(self, split_filter=''):
        import io
        out=io.StringIO()
        columns=['split','slide','path','filename','total','cored','noncored','combination']
        writer=csv.DictWriter(out,fieldnames=columns)
        writer.writeheader()
        for record in self.reviewed_image_breakdown(split_filter):
            writer.writerow({k:record[k] for k in columns})
        return out.getvalue().encode('utf8')

    def stats(self, split_filter=''):
        """Only reviewed boxes contribute to confirmed label counts.

        Drafts and needs_review are never included in counts of verified plaques.
        Scope affects the top summary and slide table; split breakdown is global.
        """
        def newagg():
            return dict(total=0,reviewed=0,drafts=0,needs_review=0,positive=0,negative=0,
                        plaques=0,labels={k:0 for k in TYPES})
        def apply(agg, r, annotation):
            agg['total']+=1
            if not annotation:return
            st=annotation.get('status','unreviewed')
            if st=='reviewed':
                agg['reviewed']+=1
                bxs=annotation.get('boxes',[])
                if bxs:agg['positive']+=1
                else:agg['negative']+=1
                for b in bxs:
                    label=b.get('label')
                    if label in agg['labels']:
                        agg['labels'][label]+=1
                        agg['plaques']+=1
            elif st=='needs_review':agg['needs_review']+=1
            else:agg['drafts']+=1
        with self.lock:
            global_total = newagg()
            bysplit={}
            byslide={}
            scope=newagg()
            for r in self.files:
                ann=self.saved.get(r['id'])
                apply(global_total,r,ann)
                sp=r['split']
                if sp not in bysplit:
                    bysplit[sp]=newagg()
                apply(bysplit[sp],r,ann)
                if not split_filter or sp==split_filter:
                    apply(scope,r,ann)
                    key=(sp,r['slide'])
                    if key not in byslide:byslide[key]=newagg()
                    apply(byslide[key],r,ann)
        result_splits=[dict(split=k,**v) for k,v in sorted(bysplit.items())]
        result_slides=[dict(split=k[0],slide=k[1],**v) for k,v in byslide.items()]
        # Show the least completed WSIs first, sorted deterministically.
        result_slides.sort(key=lambda a:(a['reviewed'],a['split'],a['slide']))
        reviewed_images=self.reviewed_image_breakdown(split_filter)
        frequency={}
        combinations={}
        for item in reviewed_images:
            count=item['total']; combination=item['combination']
            frequency[count]=frequency.get(count,0)+1
            combinations[combination]=combinations.get(combination,0)+1
        hist=[{'count':key,'images':n} for key,n in sorted(frequency.items())]
        grouped=[{'combination':key,'images':n} for key,n in
                 sorted(combinations.items(),key=lambda kv:(-kv[1],kv[0]))]
        return dict(scope=scope,global_counts=global_total,splits=result_splits,slides=result_slides,
                    goals=self.get_goals(),tile_target_per_wsi=200,split_filter=split_filter,
                    plaques_per_image=hist,type_combinations=grouped,
                    reviewed_images_preview=reviewed_images[:50],
                    reviewed_image_count=len(reviewed_images))

    def progress_csv(self, split_filter=''):
        """A downloadable audit CSV summarizing progress per original WSI."""
        import io
        stats=self.stats(split_filter)
        out=io.StringIO()
        keys=['split','slide','total','reviewed','positive','negative','drafts','needs_review','plaques',
              'cored','noncored']
        writer=csv.DictWriter(out,fieldnames=keys)
        writer.writeheader()
        for x in stats['slides']:
            writer.writerow({'split':x['split'],'slide':x['slide'],
                             **{name:x[name] for name in ('total','reviewed','positive','negative','drafts','needs_review','plaques')},
                             'cored':x['labels']['cored'],'noncored':x['labels']['noncored']})
        return out.getvalue().encode('utf8')

    def metadata(self):
        return dict(total=len(self.files), splits=sorted({r['split'] for r in self.files}),groups=sorted({r['group'] for r in self.files}))

    def list(self, params):
        def get(name, default=''):
            return params.get(name, [default])[0]
        split,group,state = get('split'),get('group'),get('state')
        query = get('q').lower()
        try: page = max(1,int(get('page','1')))
        except ValueError: page=1
        try: page_size = max(1,min(200,int(get('page_size','80'))))
        except ValueError: page_size=80
        with self.lock:
            reviewed = sum(r.get('status')=='reviewed' for r in self.saved.values())
            needs_review = sum(r.get('status')=='needs_review' for r in self.saved.values())
            candidates = [r for r in self.files if (not split or r['split']==split) and
                          (not group or r['group']==group) and
                          (not state or self.saved.get(r['id'],{}).get('status','unreviewed')==state) and
                          (not query or query in r['path'].lower())]
        total = len(candidates)
        pages = max(1,math.ceil(total/page_size))
        page = min(page,pages)
        offset = (page-1)*page_size
        return dict(items=candidates[offset:offset+page_size],page=page,pages=pages,offset=offset,
                    total=total,reviewed=reviewed,needs_review=needs_review,all_total=len(self.files))

    def annotation(self, fid):
        if fid not in self.images: raise KeyError('Unknown image')
        with self.lock:
            return self.saved.get(fid,dict(id=fid,boxes=[],width=0,height=0,status='unreviewed'))

    def save(self, payload):
        fid=payload.get('id')
        if fid not in self.images: raise ValueError('Unknown image id')
        try:
            width,height = int(payload['width']),int(payload['height'])
            if not (1 <= width <= 100000 and 1 <= height <= 100000): raise ValueError()
        except (ValueError,TypeError,KeyError):
            raise ValueError('Invalid image width or height')
        status=payload.get('status','unreviewed')
        if status not in {'unreviewed','reviewed','needs_review'}:raise ValueError('Invalid status')
        incoming=payload.get('boxes',[])
        if not isinstance(incoming,list) or len(incoming)>10000:raise ValueError('Invalid boxes')
        boxes=[]
        for b in incoming:
            if b.get('label') not in TYPES:raise ValueError('Unknown class')
            vals=[b.get(k) for k in ('x','y','w','h')]
            if any(not isinstance(x,(int,float)) or not math.isfinite(x) for x in vals):raise ValueError('Invalid rectangle')
            x,y,w,h=vals
            x,y,w,h = max(0,round(x)), max(0,round(y)),round(w),round(h)
            if w<2 or h<2 or x>=width or y>=height:raise ValueError('Box too small or outside image')
            w=min(w,width-x);h=min(h,height-y)
            boxes.append(dict(x=x,y=y,w=w,h=h,label=b['label']))
        rec=self.images[fid][1]
        data=dict(id=fid,path=rec['path'],split=rec['split'],slide=rec['slide'],group=rec['group'],width=width,height=height,status=status,boxes=boxes,updated=datetime.now().isoformat(timespec='seconds'))
        with self.lock:
            tmp=self.annotation_dir/(fid+'.json.tmp')
            dest=self.annotation_dir/(fid+'.json')
            tmp.write_text(json.dumps(data,indent=2),encoding='utf8')
            os.replace(tmp,dest)
            self.saved[fid]=data
        return dict(ok=True,boxes=len(boxes),status=status)

    def export(self, output_format='yolo_both', output_directory=''):
        choices={'yolo_both','yolo_detection','yolo_types','coco_detection','coco_types','csv','all'}
        if output_format not in choices:raise ValueError('Unknown export format')
        if not isinstance(output_directory,str) or len(output_directory)>2000:raise ValueError('Invalid export path')
        base=Path(output_directory).expanduser() if output_directory.strip() else self.project_root/'exports'
        base=base.resolve()
        stamp=datetime.now().strftime('%Y%m%d_%H%M%S_%f')
        folder=base/f'{output_format}_{stamp}'
        folder.mkdir(parents=True,exist_ok=False)
        with self.lock:
            records=[dict(a) for a in self.saved.values() if a.get('status')=='reviewed' and a.get('id') in self.images]
        records.sort(key=lambda a:a.get('path',''))
        typed_count=0;skipped_untyped=0;images=0
        manifest=[]
        used_export_stems=set()
        yolo_wanted = {'yolo_both','yolo_detection','yolo_types','all'}
        coco_wanted = {'coco_detection','coco_types','all'}
        do_det = output_format in ('yolo_both','yolo_detection','all','coco_detection')
        do_type = output_format in ('yolo_both','yolo_types','all','coco_types')
        want_csv = output_format in ('csv','all')
        coco_sets={}
        csv_rows=[]
        for a in records:
            fid=a['id']
            orig,info=self.images[fid]
            if not orig.is_file():continue
            width,height=int(a.get('width',0)),int(a.get('height',0))
            if width<=0 or height<=0:continue
            source_split=info['split'];split=MAP_SPLIT.get(source_split.lower(),'unassigned')
            stem=orig.stem
            filename=orig.name
            if len(filename)>210 or (split,stem) in used_export_stems:
                stem=orig.stem[:150]+'__'+fid[:10]
                filename=stem+orig.suffix.lower()
            if (split,stem) in used_export_stems:
                raise RuntimeError('Duplicate export stem: '+stem)
            used_export_stems.add((split,stem))
            boxes=a.get('boxes',[])
            fully_typed=all(b['label'] in TYPES for b in boxes)
            images+=1
            if fully_typed:typed_count+=1
            else:skipped_untyped+=1
            manifest.append(dict(source=info['path'],split=split,slide=info['slide'],image=filename,boxes=len(boxes),fully_typed=fully_typed))
            if output_format in yolo_wanted:
                dests=[]
                if do_det:dests.append(('detection',False))
                if do_type and fully_typed:dests.append(('plaque_types',True))
                for sub,typed in dests:
                    idir=folder/sub/'images'/split;ldir=folder/sub/'labels'/split
                    idir.mkdir(parents=True,exist_ok=True);ldir.mkdir(parents=True,exist_ok=True)
                    shutil.copy2(orig,idir/filename)
                    rows=[]
                    for b in boxes:
                        cls=({'cored':0,'noncored':1}.get(b['label']) if typed else 0)
                        if cls is None:continue
                        x,y,w,h=(float(b[k]) for k in ('x','y','w','h'))
                        rows.append(f'{cls} {(x+w/2)/width:.8f} {(y+h/2)/height:.8f} {w/width:.8f} {h/height:.8f}')
                    (ldir/(stem+'.txt')).write_text(('\n'.join(rows)+'\n') if rows else '',encoding='utf8')
            if output_format in coco_wanted:
                dests=[]
                if do_det:dests.append(('coco_detection',False))
                if do_type and fully_typed:dests.append(('coco_plaque_types',True))
                for sub,typed in dests:
                    dataset=coco_sets.setdefault((sub,split),dict(images=[],annotations=[],categories=([{'id':1,'name':'plaque'}] if not typed else [{'id':1,'name':'cored'},{'id':2,'name':'noncored'}])))
                    im_id=len(dataset['images'])+1
                    idir=folder/sub/'images'/split
                    idir.mkdir(parents=True,exist_ok=True)
                    shutil.copy2(orig,idir/filename)
                    dataset['images'].append(dict(id=im_id,file_name=f'{split}/{filename}',width=width,height=height,source=info['path']))
                    for b in boxes:
                        cat=({'cored':1,'noncored':2}.get(b['label']) if typed else 1)
                        if cat is None:continue
                        x,y,w,h=(float(b[k]) for k in ('x','y','w','h'))
                        dataset['annotations'].append(dict(id=len(dataset['annotations'])+1,image_id=im_id,category_id=cat,bbox=[x,y,w,h],area=w*h,iscrowd=0))
            if want_csv:
                for b in boxes or [None]:
                    csv_rows.append(dict(source=info['path'],slide=info['slide'],split=split,image=filename,
                        image_width=width,image_height=height,plaque_count=len(boxes),
                        label=b['label'] if b else 'negative',x=b['x'] if b else '',y=b['y'] if b else '',
                        width=b['w'] if b else '',height=b['h'] if b else ''))
        for sub,classes in [('detection',['plaque']),('plaque_types',['cored','non_cored'])]:
            if (folder/sub).is_dir():
                config='path: '+json.dumps((folder/sub).as_posix())+'\n'
                for split in ('train','val','test'):
                    if (folder/sub/'images'/split).is_dir():config+=f'{split}: images/{split}\n'
                config+='names:\n'+''.join(f'  {i}: {c}\n' for i,c in enumerate(classes))
                (folder/sub/'data.yaml').write_text(config,encoding='utf8')
        for (sub,split),data in coco_sets.items():
            ann_dir=folder/sub/'annotations';ann_dir.mkdir(parents=True,exist_ok=True)
            (ann_dir/f'instances_{split}.json').write_text(json.dumps(data,indent=2),encoding='utf8')
        if want_csv:
            fields=['source','slide','split','image','image_width','image_height','plaque_count','label','x','y','width','height']
            with (folder/'annotation_boxes.csv').open('w',newline='',encoding='utf8') as fp:
                w=csv.DictWriter(fp,fieldnames=fields);w.writeheader();w.writerows(csv_rows)
        with (folder/'export_manifest.csv').open('w',newline='',encoding='utf8') as fp:
            w=csv.DictWriter(fp,fieldnames=['source','split','slide','image','boxes','fully_typed']);w.writeheader();w.writerows(manifest)
        (folder/'README.txt').write_text('Plaque Annotator v7 export. Reviewed images only.\n'
             'Single class: any annotated plaque box -> plaque. Type-specific: class 0 = cored; class 1 = non_cored.\n'
             'All reviewed images, including verified negatives, export to both tasks.\n'
             'Zero-box images included as verified negatives. Train/val/test source splits preserved.\n'
             'COCO bounding boxes are [x,y,width,height] in pixels.\n'
             'Review annotations for scientific accuracy before manuscript use.\n',encoding='utf8')
        print(f'[EXPORT] {images} reviewed images ({typed_count} fully typed) -> {folder}',flush=True)
        return dict(ok=True,images=images,typed_images=typed_count,skipped_untyped=skipped_untyped,output=str(folder))


# =============================================================
# Selective expert review: independent audited corrections
# =============================================================
class ExpertReviewStore:
    def __init__(self, state):
        self.state = state
        self.lock = threading.RLock()

    @property
    def store(self):
        return self.state.store

    @property
    def root(self):
        path = self.store.project_root / 'expert_review'
        path.mkdir(parents=True,exist_ok=True)
        return path

    def _file(self,name):
        return self.root / name

    def _read(self,filename,default):
        try:
            d=json.loads(self._file(filename).read_text(encoding='utf8'))
            return d if isinstance(d,type(default)) else default
        except (OSError, ValueError):
            return default

    def _write(self,name,data):
        p=self._file(name)
        temp=p.with_suffix('.tmp')
        temp.write_text(json.dumps(data,indent=2),encoding='utf8')
        os.replace(temp,p)

    def _assignments(self):
        return self._read('assignments.json',{})

    def _review(self,fid):
        # A review from an earlier assignment must not count as approval
        # of a newly assigned (possibly changed) annotation snapshot.
        current=self._read(f'review_{fid}.json',{})
        assignment=self._assignments().get(fid)
        if assignment and current.get('reviewed_at','') < assignment.get('assigned_at',''):
            return {}
        return current

    def assign(self,fid,assigned):
        store=self.store
        if fid not in store.images:raise ValueError('Image not found')
        if type(assigned) is not bool:raise ValueError('Invalid assignment')
        with self.lock,store.lock:
            saved=store.saved.get(fid)
            if assigned and (not saved or saved.get('status') not in {'reviewed','needs_review'}):
                raise ValueError('Save the annotations before sending them for expert review')
            all_=self._assignments()
            if assigned:
                if fid not in all_:
                    all_[fid]={'id':fid,'assigned_at':datetime.now(timezone.utc).isoformat(),
                               'original':json.loads(json.dumps(saved))}
            else:
                all_.pop(fid,None)
            self._write('assignments.json',all_)
        return self.status(fid)

    def status(self,fid):
        with self.lock:
            assignments=self._assignments()
            assigned=fid in assignments
            record=self._review(fid) if assigned else {}
            return dict(assigned=assigned,review_status=record.get('decision','pending') if assigned else 'not_assigned',
                        comment=record.get('comment',''),reviewed_at=record.get('reviewed_at',''))

    def reviewer_items(self):
        with self.lock:
            assigned=self._assignments()
            out=[]
            for fid,a in assigned.items():
                if fid not in self.store.images:continue
                r=self._review(fid)
                info=self.store.images[fid][1]
                out.append(dict(id=fid,path=info['path'],slide=info['slide'],split=info['split'],
                                decision=r.get('decision','pending'),boxes=len(a['original'].get('boxes',[])),
                                comment=r.get('comment','')))
        return sorted(out,key=lambda x:(x['decision']!='pending',x['path']))

    def reviewer_item(self,fid):
        with self.lock:
            a=self._assignments().get(fid)
            if not a or fid not in self.store.images:raise KeyError('This image is not assigned to the expert')
            r=self._review(fid)
            original=a['original']
            return dict(id=fid,path=self.store.images[fid][1]['path'],width=original['width'],height=original['height'],
                        original_boxes=original.get('boxes',[]),boxes=r.get('boxes',original.get('boxes',[])),
                        decision=r.get('decision','pending'),comment=r.get('comment',''))

    def submit(self,payload,username):
        fid=payload.get('id','')
        with self.lock:
            a=self._assignments().get(fid)
            if not a or fid not in self.store.images:raise ValueError('Image not assigned to reviewer')
            decision=payload.get('decision')
            if decision not in ('approved','needs_correction'):
                raise ValueError('Choose Approve or Needs correction')
            original=a['original']
            width,height=int(original['width']),int(original['height'])
            submitted=payload.get('boxes',[])
            if not isinstance(submitted,list) or len(submitted)>10000:raise ValueError('Invalid boxes')
            boxes=[]
            for b in submitted:
                if not isinstance(b,dict) or b.get('label') not in TYPES:raise ValueError('Invalid plaque class')
                vals=[b.get(k) for k in ('x','y','w','h')]
                if any(type(v) not in (int,float) or not math.isfinite(v) for v in vals):raise ValueError('Invalid box')
                x,y,w,h=(round(v) for v in vals)
                if x<0 or y<0 or w<2 or h<2 or x+w>width or y+h>height:raise ValueError('Box out of bounds')
                boxes.append(dict(x=x,y=y,w=w,h=h,label=b['label']))
            comment=payload.get('comment','')
            if not isinstance(comment,str) or len(comment)>5000:raise ValueError('Comment too long')
            now=datetime.now(timezone.utc).isoformat()
            record=dict(id=fid,decision=decision,boxes=boxes,comment=comment.strip(),reviewer=username,reviewed_at=now,
                        original_boxes=a['original'].get('boxes',[]))
            # Permanent append-only audit log; each submission also has a current snapshot.
            with self._file('audit.jsonl').open('a',encoding='utf8') as log:
                log.write(json.dumps(record)+'\n')
            self._write(f'review_{fid}.json',record)
        return dict(ok=True,decision=decision,reviewed_at=now)

    def queue_summary(self):
        items=self.reviewer_items()
        return dict(total=len(items),pending=sum(x['decision']=='pending' for x in items),
                    approved=sum(x['decision']=='approved' for x in items),
                    needs_correction=sum(x['decision']=='needs_correction' for x in items),items=items)

    def csv_report(self):
        out=io.StringIO()
        writer=csv.DictWriter(out,fieldnames=['split','slide','image','decision','original_boxes','expert_boxes','original_cored','original_noncored','expert_cored','expert_noncored','comment','reviewed_at'])
        writer.writeheader()
        with self.lock:
            for item in self.reviewer_items():
                a=self._assignments()[item['id']]['original']
                r=self._review(item['id'])
                ori=a.get('boxes',[]); final=r.get('boxes',[])
                writer.writerow(dict(split=item['split'],slide=item['slide'],image=item['path'],decision=item['decision'],
                                     original_boxes=len(ori),expert_boxes=len(final),
                                     original_cored=sum(b['label']=='cored' for b in ori),original_noncored=sum(b['label']=='noncored' for b in ori),
                                     expert_cored=sum(b['label']=='cored' for b in final),expert_noncored=sum(b['label']=='noncored' for b in final),
                                     comment=r.get('comment',''),reviewed_at=r.get('reviewed_at','')))
        return out.getvalue().encode('utf8')

    def export_verified(self):
        """Only expert-approved images; preserve original master annotations untouched."""
        folder=self.root/'verified_exports'/datetime.now().strftime('%Y%m%d_%H%M%S_%f')
        folder.mkdir(parents=True,exist_ok=False)
        n=0; typed=0
        manifest=[]
        with self.lock:
            selected=[(fid,self._review(fid)) for fid in self._assignments() if fid in self.store.images]
        for fid,r in selected:
            if r.get('decision')!='approved':continue
            orig,info=self.store.images[fid]
            original=self._assignments()[fid]['original']
            width,height=int(original['width']),int(original['height'])
            if not width or not height or not orig.is_file():continue
            boxes=r.get('boxes',[])
            split=MAP_SPLIT.get(info['split'].lower(),'unassigned')
            name=orig.stem[:75]+'__'+fid[:10]
            fn=name+orig.suffix.lower()
            full_typed=all(b['label'] in TYPES for b in boxes)
            datasets=[('detection',False)] + ([('plaque_types',True)] if full_typed else [])
            for ds,is_typed in datasets:
                idir=folder/ds/'images'/split;ldir=folder/ds/'labels'/split
                idir.mkdir(parents=True,exist_ok=True);ldir.mkdir(parents=True,exist_ok=True)
                shutil.copy2(orig,idir/fn)
                rows=[]
                for b in boxes:
                    cls={'cored':0,'noncored':1}[b['label']] if is_typed else 0
                    x,y,w,h=(float(b[k]) for k in ('x','y','w','h'))
                    rows.append(f'{cls} {(x+w/2)/width:.8f} {(y+h/2)/height:.8f} {w/width:.8f} {h/height:.8f}')
                (ldir/(name+'.txt')).write_text('\n'.join(rows)+ ('\n' if rows else ''),encoding='utf8')
            n+=1
            typed+=full_typed
            manifest.append(dict(id=fid,path=info['path'],split=split,boxes=len(boxes),typed=full_typed,decision='approved'))
        for ds,classes in [('detection',['plaque']),('plaque_types',['cored','non_cored'])]:
            if not (folder/ds).exists():continue
            yaml='path: '+json.dumps((folder/ds).as_posix())+'\n'
            for s in ('train','val','test','test_cerad'):
                if (folder/ds/'images'/s).is_dir():yaml+=f'{s}: images/{s}\n'
            yaml+='names:\n'+''.join(f'  {i}: {name}\n' for i,name in enumerate(classes))
            (folder/ds/'data.yaml').write_text(yaml,encoding='utf8')
        (folder/'manifest.json').write_text(json.dumps(manifest,indent=2),encoding='utf8')
        return dict(ok=True,folder=str(folder),approved_images=n,typed_images=typed)

LOGIN_HTML=r"""<!doctype html><html><head><meta charset="utf-8"><title>Plaque Annotator Login</title><meta name="viewport" content="width=device-width,initial-scale=1"><style>body{font:16px system-ui;background:#eef3f9;display:grid;place-items:center;min-height:90vh}main{background:white;padding:30px;border-radius:10px;max-width:400px;width:92%;box-shadow:0 4px 28px #0002}input,select,button{width:100%;padding:12px;margin:8px 0;border:1px solid #ccd6e2;border-radius:6px}button{background:#176bb5;color:white;cursor:pointer}</style></head><body><main><h2>Plaque Annotator — Private access</h2><p>Sign in to your assigned role.</p><form id="login"><select id="role"><option value="owner">Researcher / owner</option><option value="reviewer">Expert reviewer</option></select><input id="password" type="password" required placeholder="Password" autocomplete="current-password"><button>Sign in</button></form><p id="error" role="alert"></p></main><script>document.querySelector('#login').onsubmit=async e=>{e.preventDefault();let r=await fetch('/auth/login',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({role:document.querySelector('#role').value,password:document.querySelector('#password').value})});let x=await r.json();if(!r.ok){document.querySelector('#error').textContent=x.error||'Login failed';return;}location.href=x.role==='owner'?'/':'/expert';}</script></body></html>"""

REVIEW_HTML=r"""<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Expert review — Plaque Annotator</title><style>
*{box-sizing:border-box}body{margin:0;font:14px system-ui;background:#eef2f7;color:#1c3146}header{background:#183653;color:#fff;padding:12px 18px;display:flex;justify-content:space-between}main{display:grid;grid-template-columns:230px minmax(450px,1fr) 250px;gap:10px;padding:10px;height:calc(100dvh - 51px)}section{background:#fff;padding:12px;border-radius:9px;overflow:auto}button,select,input,textarea{font:inherit;padding:8px;border:1px solid #b9c9d8;border-radius:5px}button{cursor:pointer;background:white}button.primary{background:#176bb5;color:white}.row{display:flex;gap:6px;align-items:center;flex-wrap:wrap;margin:8px 0}#stage{display:flex;justify-content:center;align-items:center;min-height:250px;background:#263743;overflow:auto;flex:1}#work{display:flex;flex-direction:column}canvas{touch-action:none;cursor:crosshair;max-width:100%;max-height:70vh;object-fit:contain}#list{max-height:60vh;overflow:auto}#list button{display:block;width:100%;text-align:left;margin-bottom:4px}#list button.active{background:#d6ecff}#boxes .row{justify-content:space-between}textarea{width:100%;height:90px} .muted{color:#627487;font-size:12px}@media(max-width:900px){main{grid-template-columns:180px 1fr}main section:last-child{grid-column:1/-1}}
</style></head><body><header><b>Expert verification · Selected slides only</b><a href="/auth/logout" style="color:white">Sign out</a></header><main><section><h3>Assigned tiles</h3><p class="muted">Only images selected by the researcher appear here.</p><div id="stats"></div><div id="list"></div></section><section id="work"><h3 id="name">Choose an assigned image</h3><div class="row"><label>Class for new boxes <select id="class"><option value="cored">Cored</option><option value="noncored">Noncored</option></select></label><button id="reset">Restore researcher boxes</button></div><div id="stage"><canvas id="canvas" width="1024" height="1024"></canvas></div><p class="muted">Drag empty space to add a box. Drag within a box to move it. Drag a corner to resize. Use the right panel to edit a plaque type or delete a box.</p></section><section><h3>Expert verification</h3><div id="boxes"></div><p>Review comments</p><textarea id="comment" placeholder="Describe corrections or questions (optional)"></textarea><div class="row"><button class="primary" id="approve">Approve reviewed image</button><button id="correct">Needs correction</button></div><p id="notice" class="muted"></p></section></main><script>
window.__csrf=__CSRF__;const $=id=>document.getElementById(id);let items=[],current=null,boxes=[],original=[],img=null,act=null,chosen=-1;const canvas=$('canvas'),ctx=canvas.getContext('2d');const colors={cored:'#fb6b46',noncored:'#39b7f6'};
async function get(url){const r=await fetch(url);const o=await r.json();if(!r.ok)throw Error(o.error||r.status);return o}async function post(url,data){const r=await fetch(url,{method:'POST',headers:{'Content-Type':'application/json','X-CSRF-Token':window.__csrf},body:JSON.stringify(data)});const o=await r.json();if(!r.ok)throw Error(o.error||r.status);return o}
function bnd(b){return {x:Math.min(b.x,b.x+b.w),y:Math.min(b.y,b.y+b.h),w:Math.abs(b.w),h:Math.abs(b.h)}}
function mouse(e){const r=canvas.getBoundingClientRect();return {x:Math.max(0,Math.min(canvas.width,(e.clientX-r.left)*canvas.width/r.width)),y:Math.max(0,Math.min(canvas.height,(e.clientY-r.top)*canvas.height/r.height))}}
function hit(p){const rad=14*canvas.width/canvas.getBoundingClientRect().width;for(let i=boxes.length-1;i>=0;i--){let b=bnd(boxes[i]);for(const [corner,x,y] of [['tl',b.x,b.y],['tr',b.x+b.w,b.y],['bl',b.x,b.y+b.h],['br',b.x+b.w,b.y+b.h]]){if(Math.abs(p.x-x)<rad&&Math.abs(p.y-y)<rad)return {i,kind:'resize',corner}}if(p.x>=b.x&&p.x<=b.x+b.w&&p.y>=b.y&&p.y<=b.y+b.h)return {i,kind:'move'}}return null}
function paint(){ctx.clearRect(0,0,canvas.width,canvas.height);if(img)ctx.drawImage(img,0,0,canvas.width,canvas.height);boxes.forEach((b,i)=>{let z=bnd(b);ctx.strokeStyle=colors[b.label]||'#fff';ctx.lineWidth=i===chosen?4:2;ctx.strokeRect(z.x,z.y,z.w,z.h);ctx.font='bold 16px sans-serif';ctx.fillStyle=ctx.strokeStyle;ctx.fillRect(z.x,Math.max(0,z.y-20),Math.max(65,ctx.measureText(b.label).width+12),20);ctx.fillStyle='#142235';ctx.fillText(b.label,z.x+5,Math.max(15,z.y-5));if(i===chosen){ctx.fillStyle='white';for(const [x,y] of [[z.x,z.y],[z.x+z.w,z.y],[z.x,z.y+z.h],[z.x+z.w,z.y+z.h]])ctx.fillRect(x-5,y-5,10,10)}});if(act?.kind==='new'){let z=bnd({x:act.x,y:act.y,w:act.dx,h:act.dy});ctx.strokeStyle='#fff';ctx.strokeRect(z.x,z.y,z.w,z.h)}}
function renderBoxes(){const div=$('boxes');div.replaceChildren();boxes.forEach((b,i)=>{let line=document.createElement('div');line.className='row';let btn=document.createElement('button');btn.textContent='Box '+(i+1);btn.onclick=()=>{chosen=i;paint()};let sel=document.createElement('select');for(const k of ['cored','noncored'])sel.add(new Option(k,k));sel.value=b.label;sel.onchange=()=>{b.label=sel.value;paint()};let del=document.createElement('button');del.textContent='×';del.onclick=()=>{boxes.splice(i,1);chosen=-1;renderBoxes();paint()};line.append(btn,sel,del);div.appendChild(line)})}
canvas.addEventListener('pointerdown',e=>{if(!img)return;let p=mouse(e);canvas.setPointerCapture(e.pointerId);let h=hit(p);if(h){chosen=h.i;act={...h,old:{...boxes[h.i]},start:p}}else{chosen=-1;act={kind:'new',x:p.x,y:p.y,dx:0,dy:0}}paint();renderBoxes()});
canvas.addEventListener('pointermove',e=>{if(!act)return;const p=mouse(e);if(act.kind==='new'){act.dx=p.x-act.x;act.dy=p.y-act.y}else if(act.kind==='move'){const b=act.old;boxes[act.i].x=Math.round(Math.max(0,Math.min(canvas.width-b.w,b.x+p.x-act.start.x)));boxes[act.i].y=Math.round(Math.max(0,Math.min(canvas.height-b.h,b.y+p.y-act.start.y)))}else{const b=bnd(act.old);let l=b.x,t=b.y,r=b.x+b.w,v=b.y+b.h;act.corner.includes('l')?l=p.x:r=p.x;act.corner.includes('t')?t=p.y:v=p.y;boxes[act.i]={...boxes[act.i],x:Math.round(Math.min(l,r)),y:Math.round(Math.min(t,v)),w:Math.round(Math.abs(r-l)),h:Math.round(Math.abs(v-t))}}paint()});
canvas.addEventListener('pointerup',()=>{if(!act)return;const a=act;act=null;if(a.kind==='new'){let b=bnd({x:a.x,y:a.y,w:a.dx,h:a.dy});if(b.w>=5&&b.h>=5){boxes.push({x:Math.round(b.x),y:Math.round(b.y),w:Math.round(b.w),h:Math.round(b.h),label:$('class').value});chosen=boxes.length-1}}else if(boxes[a.i].w<2||boxes[a.i].h<2)boxes[a.i]=a.old;paint();renderBoxes()});
async function load(){let r=await get('/api/expert/items');items=r.items;$('stats').textContent=`${r.pending} pending • ${r.approved} approved • ${r.needs_correction} need correction`;const el=$('list');el.replaceChildren();items.forEach(x=>{let b=document.createElement('button');b.className=x.id===current?.id?'active':'';b.textContent=x.path+' ['+x.decision+']';b.onclick=()=>open(x.id);el.appendChild(b)});if(items.length&&!current)await open(items[0].id)}
async function open(id){const r=await get('/api/expert/item?id='+encodeURIComponent(id));current=r;boxes=structuredClone(r.boxes);original=structuredClone(r.original_boxes);chosen=-1;const i=new Image();i.onload=()=>{img=i;canvas.width=i.naturalWidth;canvas.height=i.naturalHeight;paint();renderBoxes()};i.src='/api/expert/image?id='+encodeURIComponent(id);$('name').textContent=r.path+' • '+r.decision;$('comment').value=r.comment||'';$('notice').textContent='';await loadNoOpen()}
async function loadNoOpen(){let r=await get('/api/expert/items');items=r.items;$('stats').textContent=`${r.pending} pending • ${r.approved} approved • ${r.needs_correction} need correction`;const el=$('list');el.replaceChildren();items.forEach(x=>{let b=document.createElement('button');b.className=x.id===current?.id?'active':'';b.textContent=x.path+' ['+x.decision+']';b.onclick=()=>open(x.id);el.appendChild(b)})}
$('reset').onclick=()=>{if(!current)return;boxes=structuredClone(original);chosen=-1;paint();renderBoxes()};
async function submit(decision){if(!current)return;try{let r=await post('/api/expert/submit',{id:current.id,boxes,comment:$('comment').value,decision});$('notice').textContent='Saved: '+r.decision+' at '+r.reviewed_at;current.decision=decision;await loadNoOpen()}catch(e){$('notice').textContent='Error: '+e.message}}
$('approve').onclick=()=>submit('approved');$('correct').onclick=()=>submit('needs_correction');load().catch(e=>{$('notice').textContent=e.message});
</script></body></html>"""

OWNER_REVIEW_HTML=r"""<!doctype html><html><head><meta charset="utf-8"><title>Expert review queue</title><style>body{font:14px system-ui;max-width:1200px;margin:24px auto;color:#193048;background:#f4f6fa}main{background:#fff;padding:24px;border-radius:12px}table{width:100%;border-collapse:collapse}td,th{padding:9px;border-bottom:1px solid #ddd;text-align:left}button{padding:9px;cursor:pointer}a{margin-right:14px}</style></head><body><main><h2>Selected expert-review queue</h2><p>Assignments are made in the main annotation screen. Expert corrections are kept separate from original annotations.</p><p id="summary"></p><button id="refresh">Refresh</button> <a href="/api/review/report.csv">Download comparison CSV</a> <button id="export">Export expert-approved YOLO datasets</button><span id="status"></span><p><a href="/">Back to annotator</a></p><table><thead><tr><th>Image</th><th>Split</th><th>Expert status</th><th>Boxes sent</th><th>Comments</th></tr></thead><tbody id="rows"></tbody></table></main><script>window.__csrf=__CSRF__;async function refresh(){let r=await fetch('/api/review/queue');let x=await r.json();document.getElementById('summary').textContent=`${x.total} assigned, ${x.pending} pending, ${x.approved} approved, ${x.needs_correction} need corrections`;let rows=document.getElementById('rows');rows.replaceChildren();x.items.forEach(y=>{let tr=document.createElement('tr');for(let v of [y.path,y.split,y.decision,y.boxes,y.comment]){let td=document.createElement('td');td.textContent=v;tr.appendChild(td)}rows.appendChild(tr)})}document.getElementById('refresh').onclick=refresh;document.getElementById('export').onclick=async()=>{let r=await fetch('/api/review/export',{method:'POST',headers:{'Content-Type':'application/json','X-CSRF-Token':window.__csrf},body:'{}'});let x=await r.json();document.getElementById('status').textContent=r.ok?('Exported '+x.approved_images+' approved images into '+x.folder):('Error: '+x.error)};refresh()</script></body></html>"""

def make_handler(app_state):
    """Login-protected local server. Publish ONLY through an HTTPS authenticated reverse proxy."""
    experts=ExpertReviewStore(app_state)
    sessions={}
    failures={}
    session_lock=threading.RLock()
    owner_pw=os.environ.get('PLAQUE_OWNER_PASSWORD','')
    reviewer_pw=os.environ.get('PLAQUE_REVIEWER_PASSWORD','')
    reviewer_name=os.environ.get('PLAQUE_REVIEWER_NAME','Expert')
    secure_cookies=os.environ.get('PLAQUE_COOKIE_SECURE','0')=='1'
    local_only = not owner_pw and not reviewer_pw
    if not local_only and (not owner_pw or not reviewer_pw or len(owner_pw)<12 or len(reviewer_pw)<12 or owner_pw==reviewer_pw):
        raise RuntimeError('For expert access, set two DIFFERENT 12+ character passwords: PLAQUE_OWNER_PASSWORD and PLAQUE_REVIEWER_PASSWORD.')
    owner_local_session = dict(role='owner',csrf=secrets.token_urlsafe(24),active=time.time(),username='Local owner')

    class Handler(BaseHTTPRequestHandler):
        def log_message(self,fmt,*args):
            if not self.path.startswith(('/api/image','/api/expert/image')):
                super().log_message(fmt,*args)

        def security_headers(self):
            self.send_header('X-Content-Type-Options','nosniff')
            self.send_header('X-Frame-Options','DENY')
            self.send_header('Referrer-Policy','no-referrer')
            self.send_header('Cache-Control','no-store')
            self.send_header('Permissions-Policy','camera=(), microphone=(), geolocation=()')

        def send_json(self,obj,code=200,headers=None):
            data=json.dumps(obj).encode('utf8')
            self.send_response(code)
            self.send_header('Content-Type','application/json; charset=utf-8')
            self.send_header('Content-Length',str(len(data)))
            self.security_headers()
            for k,v in headers or []:self.send_header(k,v)
            self.end_headers()
            self.wfile.write(data)

        def send_html(self,html,session=None):
            csrf=json.dumps(session['csrf']) if session else 'null'
            rendered=html.replace('__CSRF__',csrf)
            if html==HTML:
                rendered=rendered.replace('<script>','<script>window.__csrf='+csrf+';</script><script>',1)
            data=rendered.encode('utf8')
            self.send_response(200)
            self.send_header('Content-Type','text/html; charset=utf-8')
            self.send_header('Content-Length',str(len(data)))
            self.security_headers()
            self.end_headers()
            self.wfile.write(data)

        def send_csv(self,buf,filename):
            self.send_response(200)
            self.send_header('Content-Type','text/csv; charset=utf-8')
            self.send_header('Content-Disposition',f'attachment; filename={filename}')
            self.send_header('Content-Length',str(len(buf)))
            self.security_headers()
            self.end_headers()
            self.wfile.write(buf)

        def cookie_token(self):
            try:
                jar=http.cookies.SimpleCookie(self.headers.get('Cookie',''))
                return jar.get('plaque_session').value if 'plaque_session' in jar else None
            except Exception:return None

        def session(self):
            if local_only:return owner_local_session
            token=self.cookie_token()
            if not token:return None
            with session_lock:
                s=sessions.get(token)
                if not s:return None
                if time.time()-s['active']>8*3600:
                    sessions.pop(token,None);return None
                s['active']=time.time()
                return s

        def authorize(self,role):
            s=self.session()
            if s is None:
                self.send_json({'error':'Sign in required'},401)
                return None
            if s['role']!=role:
                self.send_json({'error':'This account cannot access this page'},403)
                return None
            return s

        def read_payload(self):
            size=int(self.headers.get('Content-Length','0'))
            if size<0 or size>2_000_000:raise ValueError('Request too large')
            d=json.loads(self.rfile.read(size) or b'{}')
            if not isinstance(d,dict):raise ValueError('Expected a JSON object')
            return d

        def send_image(self,orig):
            size=orig.stat().st_size
            ctype={'jpg':'image/jpeg','jpeg':'image/jpeg','png':'image/png','webp':'image/webp'}.get(orig.suffix.lower().lstrip('.'),'application/octet-stream')
            self.send_response(200)
            self.send_header('Content-Type',ctype)
            self.send_header('Content-Length',str(size))
            self.security_headers()
            self.end_headers()
            with orig.open('rb') as f:shutil.copyfileobj(f,self.wfile)

        def do_GET(self):
            parsed=urllib.parse.urlsplit(self.path);path=parsed.path
            params=urllib.parse.parse_qs(parsed.query)
            try:
                if path=='/login' and local_only:
                    self.send_response(302);self.send_header('Location','/');self.end_headers();return
                if path=='/login':return self.send_html(LOGIN_HTML)
                if path=='/auth/logout':
                    token=self.cookie_token()
                    if token:
                        with session_lock:sessions.pop(token,None)
                    self.send_response(302);self.send_header('Location','/login')
                    cookie='plaque_session=; HttpOnly; SameSite=Strict; Path=/; Max-Age=0'
                    if secure_cookies:cookie+='; Secure'
                    self.send_header('Set-Cookie',cookie)
                    self.security_headers();self.end_headers();return
                s=self.session()
                if not s:
                    if not path.startswith('/api/'):
                        self.send_response(302);self.send_header('Location','/login');self.security_headers();self.end_headers();return
                    return self.send_json({'error':'Sign in required'},401)
                if path=='/' and s['role']=='owner':return self.send_html(HTML,s)
                if path=='/expert' and s['role']=='reviewer':return self.send_html(REVIEW_HTML,s)
                if path=='/owner/reviews' and s['role']=='owner':return self.send_html(OWNER_REVIEW_HTML,s)
                if s['role']=='reviewer':
                    if path=='/api/expert/items':return self.send_json(experts.queue_summary())
                    if path=='/api/expert/item':return self.send_json(experts.reviewer_item(params.get('id',[''])[0]))
                    if path=='/api/expert/image':
                        fid=params.get('id',[''])[0]
                        experts.reviewer_item(fid) # verify exact assignment before any file read
                        return self.send_image(app_state.store.images[fid][0])
                    return self.send_json({'error':'Not accessible to expert reviewer'},403)
                # Owner-only endpoints below: never return arbitrary images/files to reviewer.
                store=app_state.store
                if path=='/api/meta':return self.send_json(dict(**store.metadata(),source=app_state.description(),project=str(store.project_root)))
                if path=='/api/list':return self.send_json(store.list(params))
                if path=='/api/stats':return self.send_json(store.stats(params.get('split',[''])[0]))
                if path=='/api/stats.csv':return self.send_csv(store.progress_csv(params.get('split',[''])[0]),'annotation_progress.csv')
                if path=='/api/images.csv':return self.send_csv(store.image_breakdown_csv(params.get('split',[''])[0]),'reviewed_image_breakdown.csv')
                if path=='/api/annotation':return self.send_json(store.annotation(params.get('id',[''])[0]))
                if path=='/api/image':
                    fid=params.get('id',[''])[0]
                    if fid not in store.images:raise KeyError('Unknown image')
                    return self.send_image(store.images[fid][0])
                if path=='/api/review/status':return self.send_json(experts.status(params.get('id',[''])[0]))
                if path=='/api/review/queue':return self.send_json(experts.queue_summary())
                if path=='/api/review/report.csv':return self.send_csv(experts.csv_report(),'expert_review_comparison.csv')
                return self.send_json({'error':'Not found'},404)
            except (KeyError,ValueError,TypeError) as e:self.send_json({'error':str(e)},400)
            except (BrokenPipeError,ConnectionResetError):pass
            except Exception as e:self.send_json({'error':str(e)},500)

        def do_POST(self):
            path=urllib.parse.urlsplit(self.path).path
            try:
                if path=='/auth/login':
                    ip=self.client_address[0]
                    now=time.time()
                    with session_lock:
                        recent=[ts for ts in failures.get(ip,[]) if now-ts<600]
                        failures[ip]=recent
                        if len(recent)>=10:return self.send_json({'error':'Too many login attempts. Try again later.'},429)
                    payload=self.read_payload()
                    role=payload.get('role')
                    pw=payload.get('password','')
                    expected=owner_pw if role=='owner' else reviewer_pw if role=='reviewer' else ''
                    if not isinstance(pw,str) or not expected or not hmac.compare_digest(pw,expected):
                        with session_lock:failures[ip].append(now)
                        return self.send_json({'error':'Invalid credentials'},401)
                    token=secrets.token_urlsafe(36)
                    with session_lock:
                        sessions[token]=dict(role=role,csrf=secrets.token_urlsafe(24),active=now,username='Owner' if role=='owner' else reviewer_name)
                        failures.pop(ip,None)
                    cookie='plaque_session='+token+'; HttpOnly; SameSite=Strict; Path=/; Max-Age=28800'
                    if secure_cookies:cookie+='; Secure'
                    return self.send_json({'ok':True,'role':role},headers=[('Set-Cookie',cookie)])
                s=self.session()
                if not s:return self.send_json({'error':'Sign in required'},401)
                if not hmac.compare_digest(self.headers.get('X-CSRF-Token',''),s['csrf']):
                    return self.send_json({'error':'Security check failed; refresh and sign in again'},403)
                payload=self.read_payload()
                if s['role']=='reviewer':
                    if path=='/api/expert/submit':return self.send_json(experts.submit(payload,s['username']))
                    return self.send_json({'error':'Only expert verification is permitted'},403)
                store=app_state.store
                if path=='/api/review/assign':return self.send_json(experts.assign(payload.get('id'),payload.get('assigned')))
                if path=='/api/review/export':return self.send_json(experts.export_verified())
                if path=='/api/save':return self.send_json(store.save(payload))
                if path=='/api/export':return self.send_json(store.export(payload.get('format','yolo_both'),payload.get('directory','')))
                if path=='/api/goals':return self.send_json(store.set_goals(payload))
                if path=='/api/source':
                    mode=payload.get('mode')
                    if mode not in ('folder','files'):raise ValueError('Choose folder or files')
                    selection=pick_source(mode)
                    if selection is None:raise ValueError('No selection made')
                    app_state.switch_source(*selection)
                    return self.send_json(dict(ok=True,total=len(app_state.store.files),source=app_state.description()))
                if path=='/api/browse-export':
                    directory=pick_local_folder('Choose export folder')
                    return self.send_json(dict(directory=str(directory) if directory else ''))
                return self.send_json({'error':'Not found'},404)
            except (KeyError,ValueError,TypeError) as e:self.send_json({'error':str(e)},400)
            except Exception as e:self.send_json({'error':str(e)},500)

    return Handler


def pick_local_folder(title='Select image folder'):
    """Native desktop dialog; not usable across a remote SSH session without display."""
    try:
        import tkinter as tk
        from tkinter import filedialog
        root=tk.Tk();root.withdraw();root.attributes('-topmost',True)
        picked=filedialog.askdirectory(parent=root,title=title)
        root.destroy()
        return Path(picked).resolve() if picked else None
    except Exception as exc:
        raise ValueError(f'No local graphical file picker available ({exc}). Use --images on a remote server.')


def pick_source(mode=None):
    """Returns (root_path, selected_files_or_None)."""
    import tkinter as tk
    from tkinter import filedialog
    if mode is None:
        # A simple start-up chooser, on the local machine where Python is running.
        root=tk.Tk();root.title('Plaque Annotator — choose images');root.geometry('410x175')
        root.resizable(False,False);root.attributes('-topmost',True)
        result={'value':None}
        tk.Label(root,text='Choose how to load your plaque images',font=('Segoe UI',12,'bold')).pack(pady=(17,11))
        def select_folder():
            picked=filedialog.askdirectory(parent=root,title='Select folder with images')
            if picked:result['value']=(Path(picked).resolve(),None);root.destroy()
        def select_files():
            picked=filedialog.askopenfilenames(parent=root,title='Select image files',filetypes=[('Image files','*.jpg *.jpeg *.png *.webp'),('All files','*.*')])
            if picked:
                paths=[Path(p).resolve() for p in picked]
                result['value']=(paths[0].parent,paths);root.destroy()
        tk.Button(root,text='Browse image folder',width=24,command=select_folder).pack(pady=2)
        tk.Button(root,text='Select individual images',width=24,command=select_files).pack(pady=2)
        root.mainloop()
        return result['value']
    try:
        root=tk.Tk();root.withdraw();root.attributes('-topmost',True)
        if mode=='folder':
            picked=filedialog.askdirectory(parent=root,title='Choose folder containing plaque tiles')
            answer=(Path(picked).resolve(),None) if picked else None
        elif mode=='files':
            picked=filedialog.askopenfilenames(parent=root,title='Choose plaque images (Ctrl-click or Shift-click for multiple)',filetypes=[('Images','*.jpg *.jpeg *.png *.webp'),('All files','*.*')])
            paths=[Path(p).resolve() for p in picked]
            answer=(paths[0].parent,paths) if paths else None
        else:raise ValueError('Invalid selection mode')
        root.destroy()
        return answer
    except Exception as exc:
        raise ValueError(f'Cannot open image picker on this computer ({exc}). If using Hawk, specify --images when launching.')


class AppState:
    def __init__(self, source_root, files, project_root):
        self.base_project=Path(project_root).resolve()
        self.base_project.mkdir(parents=True,exist_ok=True)
        self.lock=threading.RLock()
        self.store=None
        self._source_root=None
        self._selected_files=None
        self.switch_source(source_root,files)

    def switch_source(self, source_root, selected_files):
        source_root=Path(source_root).resolve()
        if not source_root.is_dir():raise ValueError('Selected image folder not found')
        files=None if selected_files is None else [Path(p).resolve() for p in selected_files]
        identity=str(source_root)+'|'+('ALL' if files is None else '|'.join(str(p) for p in sorted(files)))
        key=hashlib.sha256(identity.encode('utf8')).hexdigest()[:16]
        project=self.base_project/'sources'/key
        candidate=AnnotationStore(source_root,project,selected_files=files)
        if not candidate.files:raise ValueError('No JPG/PNG/WebP images found; choose another folder.')
        with self.lock:
            self.store=candidate
            self._source_root=source_root
            self._selected_files=files

    def description(self):
        label=str(self._source_root)
        if self._selected_files is not None:label+=f' ({len(self._selected_files)} selected images)'
        return label


def choose_image_folder() -> Path | None:
    """Optional native Windows/Linux picker; falls back to terminal input."""
    try:
        import tkinter as tk
        from tkinter import filedialog
        root=tk.Tk()
        root.withdraw()
        root.attributes('-topmost',True)
        chosen=filedialog.askdirectory(title='Select folder containing plaque image tiles')
        root.destroy()
        if chosen:
            return Path(chosen)
    except Exception as exc:
        print(f'[INFO] Folder picker unavailable: {exc}',flush=True)
    try:
        manual=input('Enter the full path of the tiles folder (or Enter to cancel): ').strip().strip('"')
    except (EOFError,KeyboardInterrupt):
        manual=''
    return Path(manual) if manual else None


def main():
    parser=argparse.ArgumentParser(description='Plaque Annotator v7 — image picker, dashboard, YOLO/COCO/CSV exports (Python standard library only).')
    parser.add_argument('--images',type=Path,default=None,help='Root folder of tiles. Omit to pick a folder or individual images at startup.')
    parser.add_argument('--project',type=Path,default=None,help='Project root. A separate subfolder is used for each image source.')
    parser.add_argument('--host',default='127.0.0.1',help='Keep bound to localhost unless you understand the security implications.')
    parser.add_argument('--port',type=int,default=8765)
    parser.add_argument('--no-browser',action='store_true')
    args=parser.parse_args()
    if args.images is None:
        try:source=pick_source()
        except Exception as exc:parser.error(f'Could not choose files: {exc}. Use --images /path/to/tiles.')
    else:source=(args.images,None)
    if source is None:parser.error('No images selected')
    base_dir=Path(__file__).resolve().parent
    if getattr(sys, 'frozen', False):
        app_data = Path(os.environ.get('LOCALAPPDATA') or Path.home())
        default_project = app_data / 'Plaque Annotator' / 'Projects'
    else:
        default_project = base_dir / 'Plaque_Annotations_v7'
    project = args.project or default_project
    if not (os.environ.get('PLAQUE_OWNER_PASSWORD') or os.environ.get('PLAQUE_REVIEWER_PASSWORD')) and args.host not in ('127.0.0.1','localhost'):
        parser.error('No-password desktop mode must use 127.0.0.1. Configure owner/reviewer passwords before enabling remote access.')
    app=AppState(source[0],source[1],project)
    server=ThreadingHTTPServer((args.host,args.port),make_handler(app))
    url=f'http://127.0.0.1:{args.port}' if args.host in ('127.0.0.1','0.0.0.0','localhost') else f'http://{args.host}:{args.port}'
    print(f'\nPRIVATE APP READY: {url}\nImages: {app.description()}\nAnnotation project: {app.store.project_root}\nPress Ctrl+C to stop.\n',flush=True)
    if not args.no_browser:threading.Timer(1.0,lambda:webbrowser.open(url)).start()
    try:server.serve_forever()
    except KeyboardInterrupt:pass
    finally:server.server_close()


if __name__=='__main__':main()
