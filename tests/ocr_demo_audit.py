"""Private benchmark: point at a directory of synthetic or locally authorized bills.
No image or OCR output is uploaded; print only aggregate proposal counts and validation status.
"""
import sys
from pathlib import Path
from messledger.ocr import normalize_image, extract
from messledger.core import validate

for f in sorted(Path(sys.argv[1]).iterdir()):
    if f.suffix.lower() not in (".png",".jpg",".jpeg",".webp"): continue
    p = extract(normalize_image(f.read_bytes()))
    print(f.name, "date:", p["date"] or "unknown", "rows:", len(p["rows"]),
          "total:", p["bill_total"] or "unknown", "issues:", len(validate(p)["errors"]))
