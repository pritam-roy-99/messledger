"use strict";
const $=id=>document.getElementById(id), E=MessLedger;
let records={},selected=1,example=true,month="2027-01",inbox=[],busy=false,exportURL=null; const hashes=new Set();
const empty=()=>({rows:[],bill:"",state:"missing",photo:null});
const current=()=>records[selected]||(records[selected]=empty());
const count=()=>{const [y,m]=month.split("-").map(Number);return new Date(y,m,0).getDate()};
const rupee=x=>"₹"+E.format(x).replace(/\B(?=(\d{3})+(?!\d))/g,",");
const label=s=>({reviewed:"Reviewed",draft:"Draft",missing:"Missing",zero:"No purchases"}[s]||s);
function elem(tag,text,className){const p=document.createElement(tag);if(text!==undefined)p.textContent=text;if(className)p.className=className;return p}
function sample(){clearPhotos();records={1:{rows:[{item:"alu",qty:"50",rate:"20.5"},{item:"chicken",qty:"3",rate:"280"},{item:"peyaj",qty:"7",rate:"40"}],bill:"2145.00",state:"reviewed"},2:{rows:[{item:"rice",qty:"25",rate:"46"},{item:"tomato",qty:"4",rate:"50"}],bill:"1350.00",state:"reviewed"},3:{rows:[{item:"paneer",qty:"2",rate:"480"},{item:"beans",qty:"4",rate:"90"}],bill:"1320.00",state:"draft"}};month="2027-01";$("month").value=month;selected=1;example=true;render()}
function clearPhotos(){if(exportURL){URL.revokeObjectURL(exportURL);exportURL=null;$("downloadLink").hidden=true;$("downloadLink").removeAttribute("href");$("downloadStatus").textContent="";}for(const r of Object.values(records)){if(r.photo)URL.revokeObjectURL(r.photo);if(r.hash)hashes.delete(r.hash)}}
function reset(){clearPhotos();records={};selected=1;example=false;render()}
function dirty(){current().state="draft";refreshSummary()}
function updateAudit(){const r=current(),a=E.audit(r);$("calcTotal").textContent=rupee(a.total);$("difference").textContent=a.difference===undefined?"—":rupee(a.difference);$("validation").textContent=r.state==="zero"?"Confirmed no purchases.":a.error;$("validation").className="validation "+(a.valid||r.state==="zero"?"good":"");$("approve").disabled=!a.valid||r.state==="reviewed"||busy;$("zero").disabled=!!r.rows.length||!!r.bill||!!r.photo||r.state==="zero";$("unapprove").disabled=!["zero","reviewed"].includes(r.state);$("dayState").textContent=label(r.state)}
function renderRows(){
 const r=current();$("rows").replaceChildren();
 r.rows.forEach((item,i)=>{
   const tr=elem("tr");
   for(const [key,desc] of [["item","Item"],["qty","Quantity"],["unit","Unit"],["rate","Rate"],["reported","Recorded amount"]]){
     const td=elem("td"),input=elem("input");input.value=item[key]??"";input.setAttribute("aria-label",desc);
     if(["qty","rate","reported"].includes(key))input.inputMode="decimal";
     const hint=elem("small",key==="item"?(BillOCR.suggest(item.item)||""):"","muted");
     input.oninput=()=>{item[key]=input.value;if(key==="item")hint.textContent=BillOCR.suggest(item.item)||"";
       try{amount.textContent=rupee(E.cents(item.qty,item.rate))}catch{amount.textContent="—"}dirty();updateAudit()};
     td.append(input);if(key==="item")td.append(hint);tr.append(td);
   }
   const amount=elem("td");try{amount.textContent=rupee(E.cents(item.qty,item.rate))}catch{amount.textContent="—"}
   tr.append(amount);const td=elem("td"),b=elem("button","×");b.setAttribute("aria-label","Remove purchase");b.onclick=()=>{r.rows.splice(i,1);dirty();renderRows();updateAudit()};td.append(b);tr.append(td);$("rows").append(tr);
 });
 if(!r.rows.length){const tr=elem("tr"),td=elem("td","No purchase entries yet. Add a row or confirm no purchases.","muted");td.colSpan=7;tr.append(td);$("rows").append(tr)}
}
function showDay(){const r=current();$("dateChip").textContent=month+"-"+String(selected).padStart(2,"0");$("billTotal").value=r.bill;$("photo").hidden=!r.photo;$("placeholder").hidden=!!r.photo;if(r.photo)$("photo").src=r.photo;else $("photo").removeAttribute("src");$("removePhoto").disabled=!r.photo;$("photoInput").value="";$("ocrDetails").hidden=!r.raw;$("ocrRaw").textContent=r.raw||"";renderRows();updateAudit()}
function selectDay(d){selected=d;showDay();refreshSummary()}
function refreshSummary(){
 let reviewed=0,total=0n,rows=0;
 $("calendar").replaceChildren();$("registerRows").replaceChildren();
 for(let d=1;d<=count();d++){
  const r=records[d]||empty(),a=E.audit(r);rows+=r.rows.length;
  if(r.state==="reviewed"&&a.valid){reviewed++;total+=a.total}else if(r.state==="zero")reviewed++;
  const state=r.state==="zero"?"reviewed":r.state, b=elem("button",undefined,"day "+state+(d===selected?" selected":""));b.setAttribute("aria-label","Day "+d+" "+label(r.state));b.append(elem("b",String(d).padStart(2,"0")),elem("small",label(r.state)));b.onclick=()=>selectDay(d);$("calendar").append(b);
  const tr=elem("tr");tr.append(elem("td",month+"-"+String(d).padStart(2,"0")),elem("td",r.rows.length),elem("td",r.bill?"₹"+r.bill:"—"),elem("td",r.rows.length?rupee(a.total):r.state==="zero"?"₹0.00":"—"),elem("td",label(r.state),"state "+state));const td=elem("td"),go=elem("button","Review");go.onclick=()=>{selectDay(d);$("bills").scrollIntoView()};td.append(go);tr.append(td);$("registerRows").append(tr)
 }
 $("totalMetric").textContent=rupee(total);$("reviewMetric").textContent=reviewed;$("daysMetric").textContent="of "+count()+" days";$("pendingMetric").textContent=count()-reviewed;$("rowsMetric").textContent=rows;
 $("finalExport").disabled=reviewed!==count()||inbox.length>0||busy; $("draftExport").disabled=false;$("quickExport").disabled=false;$("exportStatus").textContent=inbox.length?"Resolve "+inbox.length+" unassigned bills before final export.":reviewed===count()?"All "+count()+" days are accounted for.":"Reviewed "+reviewed+" of "+count()+" days. Final export is blocked until the remaining "+(count()-reviewed)+" days are reviewed or explicitly marked no purchases."; $("exportStatus").textContent += " Draft Excel is available now.";
}
function render(){$("modeTitle").textContent=example?"Synthetic demonstration":"Bill review workspace";$("modeText").textContent=example?"Three fictional purchase days are loaded for you to explore. Start an empty workspace for manual entry.":"Your entries and photographs remain in this browser tab. Refreshing or closing the tab clears them.";showDay();refreshSummary()}
function download(complete){const link=$("downloadLink"),status=$("downloadStatus");try{if(complete&&(inbox.length||busy))throw Error("Resolve all pending OCR imports first.");const bytes=E.workbook(month,records,complete,inbox,busy),url=URL.createObjectURL(new Blob([bytes],{type:"application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"}));if(exportURL)URL.revokeObjectURL(exportURL);exportURL=url;link.href=url;link.download="MessLedger-"+month+(complete?"":"-DRAFT")+".xlsx";link.hidden=false;status.textContent="Workbook ready. If the download does not start, use the save link below.";link.click()}catch(e){status.textContent="Could not create workbook: "+e.message;link.hidden=true}}
$("billTotal").oninput=()=>{current().bill=$("billTotal").value;dirty();updateAudit()};
$("addRow").onclick=()=>{current().rows.push({item:"",qty:"",unit:"",rate:"",reported:""});dirty();renderRows();updateAudit();$("rows").lastChild.querySelector("input").focus()};
$("approve").onclick=()=>{if(!busy&&E.audit(current()).valid){current().state="reviewed";updateAudit();refreshSummary()}};
$("zero").onclick=()=>{const r=current();if(!r.rows.length&&!r.bill&&!r.photo){r.state="zero";updateAudit();refreshSummary()}};
$("unapprove").onclick=()=>{current().state=current().rows.length?"draft":"missing";updateAudit();refreshSummary()};
function renderInbox(){
 $("inbox").replaceChildren();
 inbox.forEach((p,i)=>{
   const card=elem("div",undefined,"pending-import");const date=elem("input");date.type="date";date.value=p.date||"";date.setAttribute("aria-label","Assign date for "+p.name);
   const b=elem("button","Assign draft","button secondary");b.onclick=()=>{p.date=date.value;if(!assign(p)){ $("ocrStatus").textContent="Choose an unused date in the current month. For multiple records on one day use the local application.";return}inbox.splice(i,1);renderInbox();render()};
   const remove=elem("button","Discard","button ghost");remove.onclick=()=>{if(confirm("Discard this unassigned bill?")){URL.revokeObjectURL(p.photo);hashes.delete(p.hash);inbox.splice(i,1);renderInbox();refreshSummary()}};
   const photo=elem("a","View bill","textlink");photo.href=p.photo;photo.target="_blank";photo.rel="noopener";card.append(elem("strong",p.name),elem("span",p.rows.length+" rows · "+(p.date||"Date uncertain")+(p.error?" · "+p.error:"")),photo,date,b,remove);$("inbox").append(card);
 });
 if(inbox.length) $("inbox").prepend(elem("p","Unassigned bills block final export. Resolve dates or review duplicate-day bills in the local application."));
}
function assign(p){
 if(!p.date||p.date.slice(0,7)!==month)return false;
 const d=+p.date.slice(-2);if(d<1||d>count())return false;
 const old=records[d];if(old&&(old.rows.length||old.photo||old.bill||old.state!=="missing"))return false;
 records[d]={rows:p.rows,bill:p.bill,state:"draft",photo:p.photo,hash:p.hash,raw:p.raw||"No text recognized; enter details from photograph."};selected=d;return true;
}
async function extractFiles(files,preferredDate=""){
 if(busy||!files.length)return;
 if(example){reset();} busy=true;$("extractBills").disabled=true;$("photoInput").disabled=true;$("month").disabled=true;$("reset").disabled=true;$("demo").disabled=true;refreshSummary();
 let w,done=0,failed=Math.max(0,files.length-31);
 try{
   for(const f of files.slice(0,31)){
     if(!["image/jpeg","image/png","image/webp"].includes(f.type)||f.size>20e6){failed++;continue}
     const hash=Array.from(new Uint8Array(await crypto.subtle.digest("SHA-256",await f.arrayBuffer())),x=>x.toString(16).padStart(2,"0")).join("");
     if(hashes.has(hash)){failed++;continue}
     const p={name:f.name,photo:URL.createObjectURL(f),hash,date:"",bill:"",rows:[],raw:""};
     try{
       if(!w)w=await BillOCR.worker($("ocrLang").value,m=>$("ocrStatus").textContent=f.name+" · "+m);
       $("ocrStatus").textContent="Recognizing "+f.name+"…";
       Object.assign(p,await BillOCR.recognize(w,f));done++;
     }catch(e){p.raw="Recognition failed: "+String(e?.message||e);p.error=p.raw;failed++}
     hashes.add(hash);
     if(p.date&&!Object.values(records).some(r=>r.state!=="missing")&&!inbox.length){month=p.date.slice(0,7);$("month").value=month}
     if(!p.date&&preferredDate){p.date=preferredDate;p.raw="Date not recognized; assigned to the selected date. Verify the date.\n"+p.raw;}
     if(!assign(p))inbox.push(p);
     renderInbox();render();
   }
 }finally{
   if(w)await w.terminate().catch(()=>{});
   busy=false;$("extractBills").disabled=false;$("photoInput").disabled=false;$("month").disabled=false;$("reset").disabled=false;$("demo").disabled=false;
   $("ocrStatus").textContent=done+" photos recognized; "+failed+" skipped or recognition failed. "+inbox.length+" awaiting date assignment. Review all rows and missing lines.";
   $("batchFiles").value="";render();
 }
}
$("extractBills").onclick=()=>extractFiles([...$("batchFiles").files]);
$("photoInput").onchange=()=>extractFiles([...$("photoInput").files],month+"-"+String(selected).padStart(2,"0"));
$("removePhoto").onclick=()=>{if(current().photo)URL.revokeObjectURL(current().photo);if(current().hash)hashes.delete(current().hash);current().photo=null;dirty();showDay()};
$("month").onchange=()=>{const next=$("month").value;if(!/^\d{4}-(0[1-9]|1[0-2])$/.test(next)){$("month").value=month;return}if(next!==month&&confirm("Changing month clears the current browser workspace. Continue?")){month=next;reset()}else $("month").value=month};
$("reset").onclick=()=>{if(confirm("Clear the current workspace?"))reset()};$("demo").onclick=()=>{if(confirm("Replace current entries with synthetic examples?"))sample()};
$("draftExport").onclick=()=>download(false);$("quickExport").onclick=()=>download(false);$("finalExport").onclick=()=>download(true);
$("copy").onclick=async()=>{try{await navigator.clipboard.writeText($("installCode").textContent);$("copy").textContent="Copied"}catch{$("copy").textContent="Select and copy commands manually"}};
document.querySelectorAll("nav a[href^='#']").forEach(a=>a.onclick=()=>{document.querySelectorAll("nav a").forEach(b=>b.classList.remove("active"));a.classList.add("active")});
sample();
