"""Shared local application service, used by UI and MCP."""
import hashlib
import json
import os
import sqlite3
import uuid
from contextlib import contextmanager
from pathlib import Path
from .core import validate, match_item
from .ocr import normalize_image, extract
from .workbook import DEFAULT_LAYOUT, read_catalog, export_month

class Ledger:
    def __init__(self, root=None):
        self.root=Path(root or os.environ.get("MESSLEDGER_HOME","private")).resolve()
        self.root.mkdir(parents=True, exist_ok=True)
        for d in ("bills","inbox","exports","templates"): (self.root/d).mkdir(exist_ok=True)
        with self.db() as c:
            c.execute("CREATE TABLE IF NOT EXISTS bills (id TEXT PRIMARY KEY, record TEXT NOT NULL, approved INTEGER NOT NULL DEFAULT 0)")
            c.execute("CREATE TABLE IF NOT EXISTS zero_days (day TEXT PRIMARY KEY)")
    @contextmanager
    def db(self):
        c=sqlite3.connect(self.root/"ledger.sqlite3",timeout=30)
        try:
            with c:
                yield c
        finally:
            c.close()
    def local(self, folder, name):
        if Path(name).name!=name or name in {"",".",".."}: raise ValueError("Only a workspace filename is allowed")
        p=(self.root/folder/name).resolve()
        if p.parent!=(self.root/folder).resolve(): raise ValueError("Outside workspace")
        return p
    def ingest(self, raw, engine="tesseract"):
        if len(raw)>20_000_000: raise ValueError("Image exceeds 20 MB")
        image=normalize_image(raw)
        id=hashlib.sha256(image).hexdigest()
        with self.db() as c:
            if c.execute("SELECT id FROM bills WHERE id=?",(id,)).fetchone():
                return {"id":id,"duplicate":True}
        try:
            proposal=extract(image,engine) if engine!="manual" else {"rows":[]}
            if not isinstance(proposal,dict) or not isinstance(proposal.get("rows"),list): raise ValueError("Invalid proposal")
        except Exception as e:
            proposal={"rows":[],"ocr_warning":type(e).__name__+": OCR unavailable; use manual review."}
        proposal.update({"id":id,"source_hash":id})
        self.local("bills",id+".png").write_bytes(image)
        with self.db() as c:
            c.execute("INSERT OR IGNORE INTO bills(id,record) VALUES (?,?)",(id,json.dumps(proposal,ensure_ascii=False)))
        return {"id":id,"duplicate":False}
    def list(self):
        with self.db() as c:
            return [dict(json.loads(r),approved=bool(a)) for r,a in c.execute("SELECT record,approved FROM bills ORDER BY rowid")]
    def review(self,id,record,approve=False):
        # Only human-facing UI invokes approval. OCR proposals never approve themselves.
        with self.db() as c:
            c.execute("BEGIN IMMEDIATE")
            row=c.execute("SELECT record FROM bills WHERE id=?",(id,)).fetchone()
            if not row: raise ValueError("Unknown bill")
            old=json.loads(row[0]); result=validate(record)
            if approve and result["errors"]: return result
            clean={k:record.get(k) for k in ("date","bill_total","rows")}
            old.update(clean); old["id"]=id
            if approve:
                old["rows"]=result["rows"]
                from datetime import datetime, timezone
                old["reviewed_at"]=datetime.now(timezone.utc).isoformat()
            c.execute("UPDATE bills SET record=?,approved=? WHERE id=?",(json.dumps(old,ensure_ascii=False),int(approve),id))
        return result
    def zero(self,day,enabled):
        from datetime import date
        day=date.fromisoformat(day).isoformat()
        with self.db() as c:
            if enabled: c.execute("INSERT OR IGNORE INTO zero_days VALUES (?)",(day,))
            else: c.execute("DELETE FROM zero_days WHERE day=?",(day,))
    def zero_days(self):
        with self.db() as c: return [r[0] for r in c.execute("SELECT day FROM zero_days ORDER BY day")]
    def template(self,raw):
        if len(raw)>20_000_000: raise ValueError("Template exceeds 20 MB")
        import io, zipfile
        with zipfile.ZipFile(io.BytesIO(raw)) as z:
            if sum(i.file_size for i in z.infolist())>150_000_000: raise ValueError("Expanded template too large")
            if "xl/vbaProject.bin" in z.namelist(): raise ValueError("Macro-enabled files are not supported")
        from openpyxl import load_workbook
        wb=load_workbook(io.BytesIO(raw),read_only=True,keep_links=False); wb.close()
        name=hashlib.sha256(raw).hexdigest()+".xlsx"
        self.local("templates",name).write_bytes(raw)
        return name
    def templates(self):
        return [p.name for p in sorted((self.root/"templates").glob("*.xlsx")) if p.is_file()]
    def catalog(self,template,layout):
        return read_catalog(self.local("templates",template),layout)
    def export(self,month,template,layout):
        records=self.list()
        # Every unreviewed bill must be resolved, even if date is unknown: avoid omitted expenses.
        from datetime import date
        def relevant(r):
            try: return date.fromisoformat(r.get("date") or "").isoformat().startswith(month+"-")
            except (TypeError, ValueError): return True
        pending=[r["id"] for r in records if not r["approved"] and relevant(r)]
        if pending: raise ValueError(f"{len(pending)} unapproved bills for this month or unknown date")
        days=[int(x[-2:]) for x in self.zero_days() if x.startswith(month+"-")]
        name=f"LD-{month}-{uuid.uuid4().hex[:8]}.xlsx"
        result=export_month(self.local("templates",template),self.local("exports",name),month,
                            [r for r in records if r["approved"]],days,layout)
        result["file"]=name
        return result
