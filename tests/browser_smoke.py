"""Run against the static site with Playwright and installed Chromium."""
import os, tempfile, threading
from http.server import ThreadingHTTPServer, SimpleHTTPRequestHandler
from functools import partial
from pathlib import Path
from playwright.sync_api import sync_playwright
from openpyxl import load_workbook

root=Path(__file__).resolve().parents[1]/"site"
server=ThreadingHTTPServer(("127.0.0.1",0),partial(SimpleHTTPRequestHandler,directory=str(root)))
thread=threading.Thread(target=server.serve_forever,daemon=True);thread.start()
try:
    with sync_playwright() as p:
        browser=p.chromium.launch(executable_path=os.getenv("CHROMIUM_PATH") or None, args=["--no-sandbox"])
        page=browser.new_page(viewport={"width":1440,"height":1000},accept_downloads=True)
        errors=[];page.on("pageerror",lambda e:errors.append(str(e)))
        page.goto(f"http://127.0.0.1:{server.server_port}")
        assert page.locator("#reviewMetric").inner_text()=="2"
        page.get_by_role("button",name="Day 3 Draft",exact=True).click()
        page.locator("#approve").click()
        assert page.locator("#reviewMetric").inner_text()=="3"
        assert page.locator("#finalExport").is_disabled()
        with page.expect_download() as dl: page.locator("#draftExport").click()
        with tempfile.TemporaryDirectory() as tmp:
            f=Path(tmp)/"download.xlsx";dl.value.save_as(f)
            w=load_workbook(f,data_only=True);assert w["Book1 (3)"]["F4"].value==960;assert w["Summary"]["C34"].value==4815;w.close()
        page.screenshot(path="/tmp/messledger-desktop.png",full_page=False)
        page.set_viewport_size({"width":390,"height":844})
        page.screenshot(path="/tmp/messledger-mobile.png",full_page=False)
        overflow=page.evaluate("""() => ({width: innerWidth, scroll: document.documentElement.scrollWidth, elements: [...document.querySelectorAll('body *')].filter(e=>e.getBoundingClientRect().right>innerWidth+1 && !e.closest('.table-wrap, nav')).map(e=>[e.tagName,e.className,e.getBoundingClientRect().right])})""")
        assert overflow["scroll"] <= overflow["width"], overflow
        assert not errors,errors
        browser.close()
finally: server.shutdown();server.server_close()
