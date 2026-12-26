"""Explicit template mapping. No inferred or destructive workbook edits."""
import calendar
from datetime import date
from pathlib import Path
from decimal import Decimal
from openpyxl import load_workbook, Workbook
from openpyxl.utils import get_column_letter, column_index_from_string
from .core import validate, number, safe_item

DEFAULT_LAYOUT = {"sheet_pattern":"Book1 ({day})", "first_row":4, "last_row":33,
                  "item_col":"C","quantity_col":"D","rate_col":"E","amount_col":"F",
                  "date_cell":"B1","total_cell":"F34","catalog_sheet":"Database",
                  "catalog_first_row":2,"catalog_item_col":"A","catalog_rate_col":"B"}

def read_catalog(template, layout):
    wb=load_workbook(template, read_only=True, data_only=True, keep_links=False)
    try:
        ws=wb[layout["catalog_sheet"]]
        out=[]
        for row in ws.iter_rows(min_row=int(layout["catalog_first_row"])):
            a=column_index_from_string(layout["catalog_item_col"])-1
            b=column_index_from_string(layout["catalog_rate_col"])-1
            if a>=len(row) or row[a].value is None: continue
            item=safe_item(row[a].value)
            try: rate=str(number(row[b].value))
            except (ValueError, IndexError): rate=None
            out.append({"item":item,"rate":rate})
        return out
    finally: wb.close()

def export_month(template, destination, month, approved, no_purchase, layout):
    if Path(template).resolve()==Path(destination).resolve() or Path(destination).exists():
        raise ValueError("Refuse to overwrite existing file")
    import re
    if not re.fullmatch(r"\d{4}-(0[1-9]|1[0-2])",month): raise ValueError("Month must be YYYY-MM")
    y,m=map(int,month.split("-"))
    days=calendar.monthrange(y,m)[1]
    groups={d:[] for d in range(1,days+1)}
    ids=set()
    for r in approved:
        result=validate(r)
        if result["errors"]: raise ValueError("Unreconciled approved bill: "+str(result["errors"]))
        dt=date.fromisoformat(result["date"])
        if (dt.year,dt.month)!=(y,m): continue
        if r["id"] in ids: raise ValueError("Duplicate bill")
        ids.add(r["id"])
        groups[dt.day].extend(result["rows"])
    zero=set(no_purchase)
    if any(d<1 or d>days for d in zero): raise ValueError("Invalid no-purchase day")
    missing=[d for d in groups if not groups[d] and d not in zero]
    conflicts=[d for d in zero if groups[d]]
    if missing or conflicts: raise ValueError(f"Missing days: {missing}; conflicting no-purchase days: {conflicts}")
    lo,hi=int(layout["first_row"]),int(layout["last_row"])
    if not 1<=lo<=hi<=10000: raise ValueError("Invalid row bounds")
    cols=[column_index_from_string(layout[k]) for k in ("item_col","quantity_col","rate_col","amount_col")]
    if len(set(cols))!=4: raise ValueError("Columns overlap")
    wb=load_workbook(template,keep_links=False)
    try:
        for d in range(1,32):
            name=layout["sheet_pattern"].format(day=d)
            if name not in wb.sheetnames:
                if d<=days: raise ValueError(f"Missing template sheet {name}")
                continue
            ws=wb[name]
            rows=groups.get(d,[])
            if len(rows)>hi-lo+1: raise ValueError(f"Day {d} exceeds mapped template capacity")
            for key in ("date_cell","total_cell"):
                if layout.get(key):
                    c=ws[layout[key]]
                    if lo<=c.row<=hi and c.column in cols:
                        raise ValueError(f"{key} overlaps purchase rows")
            # Only explicitly mapped cells are overwritten. Existing summary formulas stay intact.
            for i in range(lo,hi+1):
                for c in cols: ws.cell(i,c).value=None
            for i,r in enumerate(rows,lo):
                for c,v in zip(cols[:3],(r["item"], float(Decimal(r["quantity"])),float(Decimal(r["rate"])))):
                    ws.cell(i,c).value=v
                q,p=map(get_column_letter,cols[1:3])
                ws.cell(i,cols[3]).value=f"=ROUND({q}{i}*{p}{i},2)"
            if layout.get("date_cell"): ws[layout["date_cell"]]=date(y,m,d) if d<=days else None
            if layout.get("total_cell"):
                c=get_column_letter(cols[3])
                ws[layout["total_cell"]]=f"=SUM({c}{lo}:{c}{hi})"
        wb.calculation.fullCalcOnLoad=True
        wb.calculation.forceFullCalc=True
        wb.save(destination)
    finally: wb.close()
    return {"file":str(destination),"days":days,"bills":len(ids),
            "total":format(sum((Decimal(r["calculated"]) for rows in groups.values() for r in rows),Decimal(0)), ".2f")}

def synthetic_template(path):
    wb=Workbook(); db=wb.active; db.title="Database"
    db.append(["Item","Rate"]); db.append(["alu",20.5]); db.append(["chicken",280]); db.append(["পেঁয়াজ",40])
    for d in range(1,32):
        ws=wb.create_sheet(f"Book1 ({d})")
        ws["A1"]="Date"; ws["C3"]="Item"; ws["D3"]="Quantity"; ws["E3"]="Rate"; ws["F3"]="Amount"
        ws["E34"]="Daily total"; ws["F34"]="=SUM(F4:F33)"
    summary=wb.create_sheet("Summary"); summary["A1"]="Monthly total"
    summary["B1"]="=SUM("+",".join(f"'Book1 ({d})'!F34" for d in range(1,32))+")"
    wb.save(path)
