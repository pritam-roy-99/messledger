"""Run against the static site with Playwright and installed Chromium."""
import os, tempfile, threading
from http.server import ThreadingHTTPServer, SimpleHTTPRequestHandler
from functools import partial
from pathlib import Path
from playwright.sync_api import sync_playwright
from openpyxl import load_workbook
from PIL import Image, ImageDraw, ImageFont

root=Path(__file__).resolve().parents[1]/"site"
server=ThreadingHTTPServer(("127.0.0.1",0),partial(SimpleHTTPRequestHandler,directory=str(root)))
thread=threading.Thread(target=server.serve_forever,daemon=True);thread.start()
try:
    with sync_playwright() as p:
        browser=p.chromium.launch(executable_path=os.getenv("CHROMIUM_PATH") or None, args=["--no-sandbox"])
        page=browser.new_page(viewport={"width":1440,"height":1000},accept_downloads=True)
        errors=[];page.on("pageerror",lambda e:errors.append(str(e)));page.on("console",lambda msg:print("BROWSER",msg.text,flush=True) if msg.type=="error" else None)
        page.goto(f"http://127.0.0.1:{server.server_port}")
        assert page.locator("#reviewMetric").inner_text()=="2"
        # Draft always works, even before approval or after a blank reset.
        with page.expect_download() as dl: page.locator("#quickExport").click()
        with tempfile.TemporaryDirectory() as tmp:
            f=Path(tmp)/"draft.xlsx";dl.value.save_as(f)
            w=load_workbook(f,data_only=True)
            assert w["Book1 (3)"]["C4"].value=="paneer"
            assert w["Summary"]["C5"].value is None
            assert w["Summary"]["D5"].value==1320
            assert w["Summary"]["C34"].value==3495
            w.close()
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
        # Real browser OCR, not preloaded JSON: render two new synthetic bills.
        page.set_viewport_size({"width":1440,"height":1000})
        with tempfile.TemporaryDirectory() as tmp:
            img_files=[]
            font=ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",42)
            for day in (7,8):
                f=Path(tmp)/f"bill-{day}.png"
                im=Image.new("RGB",(1000,470),(245,191,211))
                draw=ImageDraw.Draw(im)
                draw.text((40,30),f"Date: 2027-01-{day:02d}\n\nPotato 2 kg 20.00 40.00\nOnion 3 kg 30.00 90.00\nTotal: 130.00",font=font,fill=(20,20,40),spacing=22)
                im.save(f);img_files.append(str(f))
            external=[]
            page.on("request",lambda req: external.append(req.url) if req.url.startswith(("http:","https:")) and not req.url.startswith(f"http://127.0.0.1:{server.server_port}/") else None)
            page.locator("#batchFiles").set_input_files(img_files)
            page.locator("#extractBills").click()
            page.locator("#ocrStatus").filter(has_text="photos recognized;").wait_for(timeout=180000)
            assert "2 photos recognized; 0" in page.locator("#ocrStatus").inner_text(),page.locator("#ocrStatus").inner_text()+" "+page.locator("#inbox").inner_text()
            assert page.get_by_role("button",name="Day 7 Draft",exact=True).count()==1
            assert page.get_by_role("button",name="Day 8 Draft",exact=True).count()==1
            page.get_by_role("button",name="Day 7 Draft",exact=True).click()
            assert page.locator("#rows input[aria-label=Item]").count()==2
            assert page.locator("#billTotal").input_value()=="130.00"
            assert page.locator("#approve").is_enabled()
            page.locator("#rows input[aria-label='Recorded amount']").first.fill("41.00")
            assert page.locator("#approve").is_disabled()
            with page.expect_download() as dl: page.locator("#draftExport").click()
            f=Path(tmp)/"unreconciled.xlsx";dl.value.save_as(f)
            w=load_workbook(f,data_only=True)
            assert w["Book1 (7)"]["H4"].value==41
            assert w["Summary"]["C9"].value is None
            assert w["Summary"]["D9"].value==130
            w.close()
            assert not external,external
            assert page.evaluate("BillOCR.parse('তারিখ: ২০২৭-০১-০৯\\nআলু ২ কেজি ২০ ৪০\\nমোট ৪০').rows.length")==1
        page.once("dialog",lambda d:d.accept())
        page.locator("#reset").click()
        assert page.locator("#draftExport").is_enabled()
        assert page.locator("#quickExport").is_enabled()
        with page.expect_download() as dl: page.locator("#draftExport").click()
        assert page.locator("#downloadLink").is_visible()
        assert "DRAFT.xlsx" in page.locator("#downloadLink").get_attribute("download")
        with page.expect_download() as dl: page.locator("#downloadLink").click()
        with tempfile.TemporaryDirectory() as tmp:
            f=Path(tmp)/"empty.xlsx";dl.value.save_as(f)
            w=load_workbook(f,data_only=True)
            assert w["Summary"]["C34"].value==0
            assert w["Summary"]["B3"].value=="missing"
            w.close()
        assert not errors,errors
        browser.close()
finally: server.shutdown();server.server_close()
