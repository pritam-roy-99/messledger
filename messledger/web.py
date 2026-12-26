"""Loopback-only web review application. No cloud requests."""
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import argparse, base64, json, secrets
from pathlib import Path
from urllib.parse import urlparse
from .service import Ledger
from .workbook import DEFAULT_LAYOUT
from .core import match_item

def make_server(ledger,port):
    token=secrets.token_urlsafe(32)
    class Handler(BaseHTTPRequestHandler):
        def log_message(self,*args): pass
        def allowed(self):
            return self.headers.get("Host") in {f"127.0.0.1:{self.server.server_port}",f"localhost:{self.server.server_port}"}
        def send(self,data,typ="application/json",status=200,download=None):
            if not isinstance(data,bytes): data=json.dumps(data,ensure_ascii=False).encode()
            self.send_response(status); self.send_header("Content-Type",typ)
            self.send_header("Content-Length",str(len(data))); self.send_header("Cache-Control","no-store")
            self.send_header("X-Content-Type-Options","nosniff"); self.send_header("Referrer-Policy","no-referrer")
            self.send_header("X-Frame-Options","DENY")
            if download:self.send_header("Content-Disposition",f'attachment; filename="{download}"')
            self.end_headers(); self.wfile.write(data)
        def do_GET(self):
            if not self.allowed(): return self.send({"error":"Invalid host"},status=403)
            path=urlparse(self.path).path
            try:
                if path=="/":
                    html=Path(__file__).with_name("index.html").read_text(encoding="utf-8").replace("__TOKEN__",token)
                    return self.send(html.encode(),"text/html; charset=utf-8")
                if path=="/api/state": return self.send({"bills":ledger.list(),"templates":ledger.templates(),"zero":ledger.zero_days(),"layout":DEFAULT_LAYOUT})
                if path.startswith("/image/"): return self.send(ledger.local("bills",path.split("/")[-1]+".png").read_bytes(),"image/png")
                if path.startswith("/export/"):
                    name=path.split("/")[-1]; return self.send(ledger.local("exports",name).read_bytes(),"application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",download=name)
                self.send({"error":"Not found"},status=404)
            except Exception as e: self.send({"error":str(e)},status=400)
        def do_POST(self):
            if not self.allowed() or self.headers.get("X-MessLedger-Token")!=token:
                return self.send({"error":"Forbidden"},status=403)
            try:
                n=int(self.headers.get("Content-Length","0"))
                if not 0<n<=30_000_000: raise ValueError("Request too large or empty")
                j=json.loads(self.rfile.read(n)); path=self.path
                if path=="/api/ingest": result=ledger.ingest(base64.b64decode(j["data"],validate=True),j.get("engine","tesseract"))
                elif path=="/api/review": result=ledger.review(j["id"],j["record"],bool(j.get("approve")))
                elif path=="/api/template": result={"file":ledger.template(base64.b64decode(j["data"],validate=True))}
                elif path=="/api/catalog": result=ledger.catalog(j["template"],j["layout"])
                elif path=="/api/match": result=match_item(j["item"],ledger.catalog(j["template"],j["layout"]))
                elif path=="/api/zero": ledger.zero(j["date"],bool(j["enabled"])); result={"ok":True}
                elif path=="/api/export": result=ledger.export(j["month"],j["template"],j["layout"])
                else: return self.send({"error":"Not found"},status=404)
                self.send(result)
            except Exception as e: self.send({"error":str(e)},status=400)
    return ThreadingHTTPServer(("127.0.0.1",port),Handler)

def main():
    parser=argparse.ArgumentParser(description="Local MessLedger review workspace")
    parser.add_argument("--home"); parser.add_argument("--port",type=int,default=8765)
    args=parser.parse_args(); server=make_server(Ledger(args.home),args.port)
    print(f"Open http://127.0.0.1:{server.server_port} in your browser",flush=True)
    try: server.serve_forever()
    except KeyboardInterrupt: pass
    finally: server.server_close()
if __name__=="__main__": main()
