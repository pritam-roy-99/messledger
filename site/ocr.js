/* Local Tesseract.js OCR and conservative parser. No image network requests. */
(function(root){
"use strict";
const digits=s=>String(s??"").replace(/[০-৯]/g,c=>String(c.charCodeAt(0)-2534));
const months=["jan january জানুয়ারি জানুয়ারি","feb february ফেব্রুয়ারি ফেব্রুয়ারি","mar march মার্চ","apr april এপ্রিল","may মে","jun june জুন","jul july জুলাই","aug august আগস্ট","sep sept september সেপ্টেম্বর","oct october অক্টোবর","nov november নভেম্বর","dec december ডিসেম্বর"];
function date(text){
 const values=new Set(), add=(y,m,d)=>{y=+y;m=+m;d=+d;const x=new Date(Date.UTC(y,m-1,d));if(y>=2000&&y<=2099&&x.getUTCFullYear()===y&&x.getUTCMonth()===m-1&&x.getUTCDate()===d)values.add(x.toISOString().slice(0,10))};
 text=digits(text).toLowerCase();
 for(const m of text.matchAll(/\b(20\d{2})[-/.](\d{1,2})[-/.](\d{1,2})\b/g))add(m[1],m[2],m[3]);
 for(const m of text.matchAll(/\b(\d{1,2})\s*[-/.]\s*(\d{1,2})\s*[-/.]\s*(20\d{2})\b/g))add(m[3],m[2],m[1]);
 for(const m of text.matchAll(/(\d{1,2})\s+([\p{L}\p{M}]+)\.?\s+(20\d{2})/gu)){const i=months.findIndex(v=>v.split(" ").includes(m[2]));if(i>=0)add(m[3],i+1,m[1])}
 return values.size===1?[...values][0]:"";
}
const num="[0-9]+(?:,[0-9]{3})*(?:[.:][0-9]+)?";
const unit="kgs?|gms?|g|ltr|litres?|l|pcs?|pes|pe|nos?|tray|কেজি|গ্রাম|লিটার|টি";
const rowRe=new RegExp("^(.+?)\\s+("+num+")\\s*("+unit+")?\\s+("+num+")\\s+("+num+")$","iu");
const totalRe=new RegExp("(?:grand\\s+)?(?:total|মোট)\\s*[:=–-]?\\s*("+num+")\\s*$","iu");
const numeric=s=>s.replace(/,/g,"").replace(":","."), aliases={potato:["alu","aloo","আলু"],onion:["peyaj","piyaj","পেঁয়াজ","পেঁয়াজ"],tomato:["টমেটো"],rice:["chal","চাল"],egg:["eggs","dim","ডিম"],chicken:["মুরগি"],fish:["mach","মাছ"],brinjal:["begun","বেগুন"],cauliflower:["fulkopi","ফুলকপি"],"mustard oil":["সরিষার তেল","সরষের তেল"],salt:["nun","লবণ","নুন"],sugar:["chini","চিনি"],ginger:["ada","আদা"],garlic:["rosun","রসুন"],"green chilli":["কাঁচা লঙ্কা"],lentil:["dal","ডাল"]};
function suggest(item){const k=item.normalize("NFKC").toLowerCase().trim();return Object.keys(aliases).find(x=>x===k||aliases[x].includes(k))||""}
function parse(text){
 const totals=new Set(),rows=[],unparsed=[];
 for(const line of digits(text).split(/\r?\n/)){
   let s=line.replace(/[|₹]/g," ").replace(/(?<=\d)[-:](?=\d{2}(?:\s|$))/g,".").replace(/\s+/g," ").trim();
   s=s.replace(/^[^\p{L}\p{N}]+/u,"").replace(/[\s)\];:]+(?:[EF]|=|—|&|©|§|~)?\s*$/,"").trim().replace(/(?<=\d),(?=\d{2}(?:\s|$))/g,".");
   if(!s||date(line))continue;
   const t=s.match(totalRe);if(t){totals.add(numeric(t[1]));continue}
   s=s.replace(/^\d{1,3}[.)]\s*/,"");
   const r=s.match(rowRe);
   if(r&&/\p{L}/u.test(r[1]))rows.push({item:r[1].trim(),qty:numeric(r[2]),unit:r[3]||"",rate:numeric(r[4]),reported:numeric(r[5])});
   else unparsed.push(s);
 }
 return {date:date(text),bill:totals.size===1?[...totals][0]:"",rows,unparsed,raw:text};
}
async function enhance(file){
 const bmp=await createImageBitmap(file);try{
 if(bmp.width*bmp.height>30e6)throw Error("Image exceeds 30 megapixels");
 const ratio=Math.min(1,2400/Math.max(bmp.width,bmp.height)),c=document.createElement("canvas");
 c.width=Math.round(bmp.width*ratio);c.height=Math.round(bmp.height*ratio);const ctx=c.getContext("2d");ctx.drawImage(bmp,0,0,c.width,c.height);
 const d=ctx.getImageData(0,0,c.width,c.height);for(let i=0;i<d.data.length;i+=4){const v=Math.max(0,Math.min(255,(d.data[i]-75)*255/115));d.data[i]=d.data[i+1]=d.data[i+2]=v}const w=c.width,h=c.height,mask=new Uint8Array(w*h),remove=new Uint8Array(w*h);
 for(let i=0;i<mask.length;i++)mask[i]=d.data[i*4]<170?1:0;
 function scan(rows,cols,idx,min){for(let a=0;a<rows;a++){let start=-1;for(let b=0;b<=cols;b++){if(b<cols&&mask[idx(a,b)]){if(start<0)start=b}else if(start>=0){if(b-start>=min)for(let j=start;j<b;j++)remove[idx(a,j)]=1;start=-1}}}}
 scan(h,w,(a,b)=>a*w+b,Math.floor(w*.13));scan(w,h,(a,b)=>b*w+a,Math.floor(h*.10));
 for(let i=0;i<remove.length;i++)if(remove[i])d.data[i*4]=d.data[i*4+1]=d.data[i*4+2]=255;
 ctx.putImageData(d,0,0);
 return c;
 }finally{bmp.close()}
}
async function worker(lang,progress){
 const module=await import("./ocr-assets/tesseract.esm.min.js");
 const T=module.default||module;
 if(typeof T.createWorker!=="function")throw Error("OCR runtime did not load.");
 const url=p=>new URL(p,location.href).href;
 return T.createWorker(lang,1,{workerPath:url("ocr-assets/worker.min.js"),corePath:url("ocr-assets/core"),langPath:url("ocr-assets/lang"),workerBlobURL:false,cacheMethod:"none",gzip:false,logger:m=>progress(m.status+(m.progress===undefined?"":" "+Math.round(m.progress*100)+"%"))});
}
async function recognize(w,file){
 const canvas=await enhance(file);
 await w.setParameters({tessedit_pageseg_mode:"6"});
 const first=parse((await w.recognize(file)).data.text),second=parse((await w.recognize(canvas)).data.text);
 const best=second.rows.length>first.rows.length?second:first;
 for(const key of ["date","bill"]){const v=new Set([first[key],second[key]].filter(Boolean));best[key]=v.size===1?[...v][0]:""}
 return best;
}
root.BillOCR={parse,date,suggest,worker,recognize};
})(typeof globalThis!=="undefined"?globalThis:this);
