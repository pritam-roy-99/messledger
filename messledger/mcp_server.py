"""NOCA-compatible standard MCP stdio server. Human review stays in local UI."""
from mcp.server.fastmcp import FastMCP
from .service import Ledger
from .core import match_item, validate
from .workbook import DEFAULT_LAYOUT

server=FastMCP("MessLedger")

@server.tool()
def list_bills() -> list[dict]:
    """List local bill proposals, source identifiers and review status."""
    return Ledger().list()

@server.tool()
def import_pink_bill(filename:str, engine:str="tesseract")->dict:
    """Import an image from the configured private inbox; creates an unapproved proposal."""
    ledger=Ledger()
    path=ledger.local("inbox",filename)
    if path.stat().st_size>20_000_000: raise ValueError("Image too large")
    return ledger.ingest(path.read_bytes(),engine)

@server.tool()
def validate_bill(bill_id:str)->dict:
    """Check a bill against exact decimal accounting; does not approve it."""
    bill=next((r for r in Ledger().list() if r["id"]==bill_id),None)
    if bill is None: raise ValueError("Unknown bill")
    return validate(bill)

@server.tool()
def list_templates()->list[str]:
    """List locally uploaded workbook templates."""
    return Ledger().templates()

@server.tool()
def suggest_item(item:str,template:str,layout:dict|None=None)->dict:
    """Suggest catalog entries without modifying historical rates."""
    return match_item(item,Ledger().catalog(template,layout or DEFAULT_LAYOUT))

@server.tool()
def generate_monthly_ld(month:str,template:str,layout:dict)->dict:
    """Export only reviewed and reconciled bills, using an explicit approved template mapping. New file only."""
    return Ledger().export(month,template,layout)

def main():
    server.run(transport="stdio")
if __name__=="__main__": main()
