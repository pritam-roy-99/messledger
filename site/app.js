"use strict";
const $=id=>document.getElementById(id), E=MessLedger;
let records={},selected=1,example=true,month="2027-01";
const empty=()=>({rows:[],bill:"",state:"missing",photo:null});
const current=()=>records[selected]||(records[selected]=empty());
const count=()=>{const [y,m]=month.split("-").map(Number);return new Date(y,m,0).getDate()};
const rupee=x=>"₹"+E.format(x).replace(/\B(?=(\d{3})+(?!\d))/g,",");
const label=s=>({reviewed:"Reviewed",draft:"Draft",missing:"Missing",zero:"No purchases"}[s]||s);
function elem(tag,text,className){const p=document.createElement(tag);if(text!==undefined)p.textContent=text;if(className)p.className=className;return p}
function sample(){clearPhotos();records={1:{rows:[{item:"alu",qty:"50",rate:"20.5"},{item:"chicken",qty:"3",rate:"280"},{item:"peyaj",qty:"7",rate:"40"}],bill:"2145.00",state:"reviewed"},2:{rows:[{item:"rice",qty:"25",rate:"46"},{item:"tomato",qty:"4",rate:"50"}],bill:"1350.00",state:"reviewed"},3:{rows:[{item:"paneer",qty:"2",rate:"480"},{item:"beans",qty:"4",rate:"90"}],bill:"1320.00",state:"draft"}};month="2027-01";$("month").value=month;selected=1;example=true;render()}
function clearPhotos(){for(const r of Object.values(records))if(r.photo)URL.revokeObjectURL(r.photo)}
function reset(){clearPhotos();records={};selected=1;example=false;render()}
function dirty(){current().state="draft";refreshSummary()}
function updateAudit(){const r=current(),a=E.audit(r);$("calcTotal").textContent=rupee(a.total);$("difference").textContent=a.difference===undefined?"—":rupee(a.difference);$("validation").textContent=r.state==="zero"?"Confirmed no purchases.":a.error;$("validation").className="validation "+(a.valid||r.state==="zero"?"good":"");$("approve").disabled=!a.valid||r.state==="reviewed";$("zero").disabled=!!r.rows.length||!!r.bill||!!r.photo||r.state==="zero";$("unapprove").disabled=!["zero","reviewed"].includes(r.state);$("dayState").textContent=label(r.state)}
function renderRows(){const r=current();$("rows").replaceChildren();r.rows.forEach((item,i)=>{const tr=elem("tr");for(const key of ["item","qty","rate"]){const td=elem("td"),input=elem("input");input.value=item[key];input.setAttribute("aria-label",key==="qty"?"Quantity":key==="rate"?"Rate":"Item");if(key!=="item")input.inputMode="decimal";input.oninput=()=>{item[key]=input.value;try{amount.textContent=rupee(E.cents(item.qty,item.rate))}catch{amount.textContent="—"}dirty();updateAudit()};td.append(input);tr.append(td)}const amount=elem("td");try{amount.textContent=rupee(E.cents(item.qty,item.rate))}catch{amount.textContent="—"}tr.append(amount);const td=elem("td"),b=elem("button","×");b.setAttribute("aria-label","Remove purchase");b.onclick=()=>{r.rows.splice(i,1);dirty();renderRows();updateAudit()};td.append(b);tr.append(td);$("rows").append(tr)});if(!r.rows.length){const tr=elem("tr"),td=elem("td","No purchase entries yet. Add a row or confirm no purchases.","muted");td.colSpan=5;tr.append(td);$("rows").append(tr)}}
function showDay(){const r=current();$("dateChip").textContent=month+"-"+String(selected).padStart(2,"0");$("billTotal").value=r.bill;$("photo").hidden=!r.photo;$("placeholder").hidden=!!r.photo;if(r.photo)$("photo").src=r.photo;else $("photo").removeAttribute("src");$("removePhoto").disabled=!r.photo;$("photoInput").value="";renderRows();updateAudit()}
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
 $("finalExport").disabled=reviewed!==count();$("draftExport").disabled=!reviewed;$("exportStatus").textContent=reviewed===count()?"All "+count()+" days are accounted for.":"Reviewed "+reviewed+" of "+count()+" days. Final export is blocked until the remaining "+(count()-reviewed)+" days are reviewed or explicitly marked no purchases.";
}
function render(){$("modeTitle").textContent=example?"Synthetic demonstration":"Manual workspace";$("modeText").textContent=example?"Three fictional purchase days are loaded for you to explore. Start an empty workspace for manual entry.":"Your entries and photographs remain in this browser tab. Refreshing or closing the tab clears them.";showDay();refreshSummary()}
function download(complete){try{const bytes=E.workbook(month,records,complete),url=URL.createObjectURL(new Blob([bytes],{type:"application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"})),a=elem("a");a.href=url;a.download="MessLedger-"+month+(complete?"":"-DRAFT")+".xlsx";a.click();setTimeout(()=>URL.revokeObjectURL(url),1000)}catch(e){$("exportStatus").textContent=e.message}}
$("billTotal").oninput=()=>{current().bill=$("billTotal").value;dirty();updateAudit()};
$("addRow").onclick=()=>{current().rows.push({item:"",qty:"",rate:""});dirty();renderRows();updateAudit();$("rows").lastChild.querySelector("input").focus()};
$("approve").onclick=()=>{if(E.audit(current()).valid){current().state="reviewed";updateAudit();refreshSummary()}};
$("zero").onclick=()=>{const r=current();if(!r.rows.length&&!r.bill&&!r.photo){r.state="zero";updateAudit();refreshSummary()}};
$("unapprove").onclick=()=>{current().state=current().rows.length?"draft":"missing";updateAudit();refreshSummary()};
$("photoInput").onchange=()=>{const f=$("photoInput").files[0];if(!f)return;if(!["image/jpeg","image/png","image/webp"].includes(f.type)||f.size>20e6){$("validation").textContent="Choose a JPEG, PNG or WebP under 20 MB.";return}if(current().photo)URL.revokeObjectURL(current().photo);current().photo=URL.createObjectURL(f);dirty();showDay()};
$("removePhoto").onclick=()=>{if(current().photo)URL.revokeObjectURL(current().photo);current().photo=null;dirty();showDay()};
$("month").onchange=()=>{const next=$("month").value;if(!/^\d{4}-(0[1-9]|1[0-2])$/.test(next)){$("month").value=month;return}if(next!==month&&confirm("Changing month clears the current browser workspace. Continue?")){month=next;reset()}else $("month").value=month};
$("reset").onclick=()=>{if(confirm("Clear the current workspace?"))reset()};$("demo").onclick=()=>{if(confirm("Replace current entries with synthetic examples?"))sample()};
$("draftExport").onclick=()=>download(false);$("finalExport").onclick=()=>download(true);
$("copy").onclick=async()=>{try{await navigator.clipboard.writeText($("installCode").textContent);$("copy").textContent="Copied"}catch{$("copy").textContent="Select and copy commands manually"}};
document.querySelectorAll("nav a[href^='#']").forEach(a=>a.onclick=()=>{document.querySelectorAll("nav a").forEach(b=>b.classList.remove("active"));a.classList.add("active")});
sample();
