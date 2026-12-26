"""Create a synthetic template and sample bill image inside private/inbox."""
from PIL import Image, ImageDraw, ImageFont
from messledger.service import Ledger
from messledger.workbook import synthetic_template
import tempfile
from pathlib import Path
ledger=Ledger()
with tempfile.TemporaryDirectory() as d:
    p=Path(d)/"sample.xlsx"; synthetic_template(p); template=ledger.template(p.read_bytes())
im=Image.new("RGB",(1000,500),"#f8c9cf"); draw=ImageDraw.Draw(im)
try: font=ImageFont.truetype("DejaVuSans.ttf",36)
except OSError: font=ImageFont.load_default(size=36)
draw.multiline_text((35,35),"2027-01-01\nalu 50 20.50 1025.00\nchicken 3 280 840.00\nTotal 1865.00",fill="black",font=font,spacing=18)
im.save(ledger.local("inbox","synthetic-pink-bill.png"))
print("Synthetic template:",template)
print("Synthetic bill:",ledger.local("inbox","synthetic-pink-bill.png"))
