/* Browser-only accounting and minimal OOXML workbook writer. MIT. */
(function(root){
  "use strict";
  const enc=new TextEncoder();
  const bn=s=>String(s).replace(/[০-৯]/g,c=>String(c.charCodeAt(0)-2534)).trim();
  function decimal(s,places=6){
    const v=bn(s);
    if(!/^\d{1,10}(\.\d{1,6})?$/.test(v)) throw Error("Use a non-negative decimal (up to six decimal places).");
    const [whole,frac=""]=v.split(".");
    if(frac.length>places) throw Error("Too many decimal places.");
    return BigInt(whole)*10n**BigInt(places)+BigInt((frac+"0".repeat(places)).slice(0,places));
  }
  const cents=(q,r)=>(decimal(q)*decimal(r)+5000000000n)/10000000000n;
  const format=n=>{let sign=n<0n?"-":"";n=n<0n?-n:n;return sign+(n/100n).toString()+"."+(n%100n).toString().padStart(2,"0")};
  function audit(record){
    try {
      if(!record.rows.length) return {valid:false,total:0n,error:"Add at least one purchase or confirm no purchases."};
      let sum=0n;
      for(const r of record.rows){
        if(!r.item.trim()||r.item.length>200||/^[=+@-]/.test(r.item.trim())||/[\u0000-\u001f]/.test(r.item))throw Error("Enter a valid item name (not a formula).");
        if(decimal(r.qty)===0n)throw Error("Quantity must be positive.");
        if(decimal(r.rate)===0n)throw Error("Zero-rate items require review in the local application.");
        const computed=cents(r.qty,r.rate);
        if(r.reported!==undefined){if(decimal(r.reported,2)!==computed)throw Error("A recorded line amount does not match quantity × rate. Check the original bill.");}
        sum+=computed;
      }
      let reported;
      try{reported=decimal(record.bill,2)}catch{return {valid:false,total:sum,error:"Enter the original bill total."}}
      return {valid:sum===reported,total:sum,difference:reported-sum,error:sum===reported?"Amounts reconcile. Compare each entry against its original bill before approving.":"Original bill total does not match the calculation."};
    }catch(e){return {valid:false,total:0n,error:e.message}}
  }
  const xml=s=>String(s).replace(/[\u0000-\u0008\u000b\u000c\u000e-\u001f\ufffe\uffff]/g,"�").replace(/[&<>"']/g,x=>({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&apos;"}[x]));
  const head='<?xml version="1.0" encoding="UTF-8" standalone="yes"?>';
  const ns='http://schemas.openxmlformats.org/spreadsheetml/2006/main';
  const rel='http://schemas.openxmlformats.org/officeDocument/2006/relationships';
  const pkg='http://schemas.openxmlformats.org/package/2006/relationships';
  const str=(a,v)=>'<c r="'+a+'" t="inlineStr"><is><t xml:space="preserve">'+xml(v)+'</t></is></c>';
  const num=(a,v)=>'<c r="'+a+'"><v>'+v+'</v></c>';
  const formula=(a,f,v)=>'<c r="'+a+'"><f>'+xml(f)+'</f><v>'+v+'</v></c>';
  const row=(i,c)=>'<row r="'+i+'">'+c+'</row>';
  const sheet=rows=>head+'<worksheet xmlns="'+ns+'"><cols><col min="1" max="1" width="18" customWidth="1"/><col min="2" max="2" width="20" customWidth="1"/><col min="3" max="3" width="26" customWidth="1"/><col min="4" max="6" width="16" customWidth="1"/></cols><sheetData>'+rows+'</sheetData></worksheet>';
  const crcTable=Array.from({length:256},(_,n)=>{for(let k=0;k<8;k++)n=(n&1)?(0xedb88320^(n>>>1)):(n>>>1);return n>>>0});
  function crc(data){let c=0xffffffff;for(const b of data)c=crcTable[(c^b)&255]^(c>>>8);return(c^0xffffffff)>>>0}
  function zip(entries){
    const chunks=[],central=[];let offset=0,cd=0;
    for(const [name,content] of Object.entries(entries)){
      const n=enc.encode(name),data=enc.encode(content),checksum=crc(data);
      let h=new Uint8Array(30+n.length),v=new DataView(h.buffer);
      v.setUint32(0,0x04034b50,true);v.setUint16(4,20,true);v.setUint32(14,checksum,true);v.setUint32(18,data.length,true);v.setUint32(22,data.length,true);v.setUint16(26,n.length,true);h.set(n,30);
      let ch=new Uint8Array(46+n.length),cv=new DataView(ch.buffer);cv.setUint32(0,0x02014b50,true);cv.setUint16(4,20,true);cv.setUint16(6,20,true);cv.setUint32(16,checksum,true);cv.setUint32(20,data.length,true);cv.setUint32(24,data.length,true);cv.setUint16(28,n.length,true);cv.setUint32(42,offset,true);ch.set(n,46);
      chunks.push(h,data);central.push(ch);offset+=h.length+data.length;cd+=ch.length;
    }
    const end=new Uint8Array(22),ev=new DataView(end.buffer),count=central.length;
    ev.setUint32(0,0x06054b50,true);ev.setUint16(8,count,true);ev.setUint16(10,count,true);ev.setUint32(12,cd,true);ev.setUint32(16,offset,true);
    const all=new Uint8Array(offset+cd+22);let p=0;for(const c of [...chunks,...central,end]){all.set(c,p);p+=c.length}return all;
  }
  // Draft cells preserve uncertain OCR verbatim as inline strings (never formulas).
  const field=(address,value,places=6)=>{
    if(value===undefined||value===null||String(value).trim()==="")return "";
    try{decimal(value,places);return num(address,bn(value))}catch{return str(address,String(value).slice(0,32767))}
  };
  const draftText=(address,value)=>str(address,String(value??"").slice(0,32767));
  function workbook(month,records,complete=false,pending=[],processing=false){
    if(!/^\d{4}-(0[1-9]|1[0-2])$/.test(month))throw Error("Choose valid month.");
    if(complete&&(pending.length||processing))throw Error("Resolve outstanding OCR imports before final export.");
    const [y,m]=month.split("-").map(Number),count=new Date(y,m,0).getDate();
    const entries={},names=["Summary"],summary=[];let monthly=0n;
    summary.push(row(1,str("A1",complete?"Complete month":"DRAFT — current workspace, not final accounts")+str("B1",month)+str("D1",processing?"OCR in progress: only processed entries included":pending.length+" unassigned bills")));
    summary.push(row(2,str("A2","Date")+str("B2","Status")+str("C2","Reviewed amount")+str("D2","Unverified calculated amount")+str("E2","Reported bill total")+str("F2","Validation")));
    for(let d=1;d<=count;d++){
      const date=month+"-"+String(d).padStart(2,"0"),r=records[d],a=r?.rows?.length?audit(r):null;
      let state=r?.state||"missing";
      if(state==="reviewed"&&!a?.valid){if(complete)throw Error("Day "+d+" is not reconciled.");state="draft"}
      if(state==="zero"&&(r.rows.length||r.bill||r.photo)){if(complete)throw Error("Day "+d+" has entries but is marked zero.");state="draft"}
      if(complete&&!["reviewed","zero"].includes(state))throw Error("Complete all dates before final export.");
      const checked=state==="reviewed",draft=state==="draft";
      const warning=state==="zero"?"Confirmed no purchases":state==="missing"?"No bill entered":checked?"Reviewed":a?.error||"No purchase rows yet";
      let rows=row(1,str("A1","Date")+str("B1",date))+row(2,str("A2","Status")+str("B2",state)+str("D2","Reported bill total")+field("E2",r?.bill,2)+str("G2","Validation")+draftText("H2",warning));
      rows+=row(3,str("C3","Item")+str("D3","Quantity")+str("E3","Rate")+str("F3","Calculated amount")+str("G3","Unit")+str("H3","Recorded amount")+str("I3","Review status"));
      let n=4,total=0n,allNumeric=!!r?.rows?.length;
      if(checked||draft){for(const item of r?.rows||[]){
        let amount="";try{const v=cents(item.qty,item.rate);total+=v;amount=formula("F"+n,"ROUND(D"+n+"*E"+n+",2)",format(v))}catch{allNumeric=false}
        rows+=row(n,draftText("C"+n,item.item)+field("D"+n,item.qty)+field("E"+n,item.rate)+amount+draftText("G"+n,item.unit)+field("H"+n,item.reported,2)+str("I"+n,checked?"Reviewed":"Unverified"));n++;
      }}
      const hasTotal=state==="zero"||allNumeric;
      rows+=row(n,str("E"+n,checked||state==="zero"?"Reviewed daily total":draft?"Unverified calculated total":"Missing bill")+ (hasTotal?formula("F"+n,n===4?"0":"SUM(F4:F"+(n-1)+")",format(total)):""));
      if(r?.raw&&!complete)rows+=row(n+2,str("A"+(n+2),"OCR source text")+draftText("B"+(n+2),r.raw));
      const name="Book1 ("+d+")";names.push(name);entries["xl/worksheets/sheet"+(d+1)+".xml"]=sheet(rows);
      if(checked)monthly+=total;
      const i=d+2,ref="'"+name+"'!F"+n;
      summary.push(row(i,str("A"+i,date)+str("B"+i,state)+(checked||state==="zero"?formula("C"+i,ref,format(total)):"")+(draft&&hasTotal?formula("D"+i,ref,format(total)):"")+field("E"+i,r?.bill,2)+draftText("F"+i,warning)));
    }
    summary.push(row(count+3,str("B"+(count+3),"Reviewed total")+formula("C"+(count+3),"SUM(C3:C"+(count+2)+")",format(monthly))));
    if(!complete&&pending.length){
      const pendingRows=[row(1,str("A1","UNASSIGNED — excluded from reviewed totals")),row(2,["Source file","Proposed date","Item","Quantity","Unit","Rate","Recorded amount","Reported bill total","OCR source / warning"].map((v,i)=>str(String.fromCharCode(65+i)+"2",v)).join(""))];
      let n=3;
      for(const p of pending){const list=p.rows?.length?p.rows:[{}];list.forEach((item,i)=>{
        pendingRows.push(row(n,draftText("A"+n,p.name)+draftText("B"+n,p.date||"Unknown")+draftText("C"+n,item.item)+field("D"+n,item.qty)+draftText("E"+n,item.unit)+field("F"+n,item.rate)+field("G"+n,item.reported,2)+(i===0?field("H"+n,p.bill,2)+draftText("I"+n,p.raw||p.error):"")));n++;
      })}
      names.push("Unassigned bills");entries["xl/worksheets/sheet"+names.length+".xml"]=sheet(pendingRows.join(""));
    }
    entries["xl/worksheets/sheet1.xml"]=sheet(summary.join(""));
    entries["[Content_Types].xml"]=head+'<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types"><Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/><Default Extension="xml" ContentType="application/xml"/><Override PartName="/xl/workbook.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet.main+xml"/>'+names.map((_,i)=>'<Override PartName="/xl/worksheets/sheet'+(i+1)+'.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.worksheet+xml"/>').join("")+'</Types>';
    entries["_rels/.rels"]=head+'<Relationships xmlns="'+pkg+'"><Relationship Id="rId1" Type="'+rel+'/officeDocument" Target="xl/workbook.xml"/></Relationships>';
    entries["xl/workbook.xml"]=head+'<workbook xmlns="'+ns+'" xmlns:r="'+rel+'"><sheets>'+names.map((n,i)=>'<sheet name="'+xml(n)+'" sheetId="'+(i+1)+'" r:id="rId'+(i+1)+'"/>').join("")+'</sheets><calcPr fullCalcOnLoad="1"/></workbook>';
    entries["xl/_rels/workbook.xml.rels"]=head+'<Relationships xmlns="'+pkg+'">'+names.map((n,i)=>'<Relationship Id="rId'+(i+1)+'" Type="'+rel+'/worksheet" Target="worksheets/sheet'+(i+1)+'.xml"/>').join("")+'</Relationships>';
    return zip(entries);
  }
  root.MessLedger={decimal,cents,format,audit,workbook};
})(typeof globalThis!=="undefined"?globalThis:this);
