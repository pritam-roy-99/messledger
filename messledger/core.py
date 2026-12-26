"""Accounting primitives. No model output is trusted as an accounting result."""
from decimal import Decimal, InvalidOperation, ROUND_HALF_UP
from datetime import date
import re
import unicodedata
import difflib

CENT = Decimal("0.01")
BN = str.maketrans("০১২৩৪৫৬৭৮৯", "0123456789")

def number(value):
    if isinstance(value, bool) or value is None:
        raise ValueError("Missing or invalid number")
    try:
        n = Decimal(str(value).translate(BN).strip().replace(",", ""))
    except InvalidOperation as e:
        raise ValueError("Invalid number") from e
    if not n.is_finite() or n < 0 or n > Decimal("1000000000"):
        raise ValueError("Number outside allowed range")
    if n.as_tuple().exponent < -6:
        raise ValueError("At most six decimal places")
    return n

def money(value):
    return number(value).quantize(CENT, rounding=ROUND_HALF_UP)

def normalize(name):
    return " ".join(unicodedata.normalize("NFKC", str(name)).casefold().split())

def safe_item(name):
    name = str(name).strip()
    if not name or len(name) > 200 or name[0] in "=+-@" or any(ord(c) < 32 for c in name):
        raise ValueError("Invalid item name")
    return name

def match_item(name, catalog):
    key = normalize(name)
    exact = [x for x in catalog if normalize(x["item"]) == key]
    if len(exact) == 1:
        return {"status": "exact", "matches": exact}
    if exact:
        return {"status": "ambiguous", "matches": exact}
    for canonical, names in ALIASES.items():
        all_names = {normalize(canonical), *(normalize(x) for x in names)}
        if key in all_names:
            candidates = [x for x in catalog if normalize(x["item"]) in all_names]
            if candidates:
                return {"status": "suggestion" if len(candidates)==1 else "ambiguous", "matches": candidates}
    names = difflib.get_close_matches(key, [normalize(x["item"]) for x in catalog], n=3, cutoff=.55)
    return {"status": "suggestion" if names else "unknown",
            "matches": [x for x in catalog if normalize(x["item"]) in names][:8]}

def validate(record, require_total=True):
    """Return normalized rows and blocking errors; retain historic transaction rate."""
    errors, rows = [], []
    try:
        d = date.fromisoformat(record.get("date", ""))
    except (TypeError, ValueError):
        errors.append("Specify a valid ISO date.")
        d = None
    for i, row in enumerate(record.get("rows", []), 1):
        try:
            item = safe_item(row.get("item", ""))
            qty, rate = number(row.get("quantity")), number(row.get("rate"))
            if qty <= 0:
                raise ValueError("Quantity must be positive")
            calculated = (qty * rate).quantize(CENT, rounding=ROUND_HALF_UP)
            reported = money(row.get("amount"))
            if calculated != reported:
                errors.append(f"Row {i}: recorded {reported} differs from quantity × rate {calculated}.")
            if rate == 0 and not str(row.get("note", "")).strip():
                errors.append(f"Row {i}: explain zero rate in note.")
            rows.append({"item": item, "quantity": str(qty), "rate": str(rate),
                         "amount": str(reported), "calculated": str(calculated), "unit": str(row.get("unit",""))[:30],
                         "note": str(row.get("note", ""))[:500]})
        except (ValueError, TypeError, AttributeError) as e:
            errors.append(f"Row {i}: {e}.")
    if not rows:
        errors.append("No purchase lines.")
    total = sum((Decimal(x["calculated"]) for x in rows), Decimal(0))
    try:
        if money(record.get("bill_total")) != total:
            errors.append(f"Bill total does not reconcile with {total:.2f}.")
    except ValueError:
        if require_total:
            errors.append("Enter the original bill total to reconcile.")
    return {"date": d.isoformat() if d else None, "rows": rows,
            "total": f"{total:.2f}", "errors": errors}


# Common Bengali and English aliases; always preserve the OCR spelling for review.
ALIASES = {
    "potato": ("alu", "aloo", "আলু"), "onion": ("peyaj", "piyaj", "পেঁয়াজ", "পেঁয়াজ"),
    "tomato": ("টমেটো",), "rice": ("chal", "চাল"), "egg": ("eggs", "dim", "ডিম"),
    "chicken": ("মুরগি",), "fish": ("mach", "মাছ"), "brinjal": ("begun", "বেগুন"),
    "cauliflower": ("fulkopi", "ফুলকপি"), "mustard oil": ("সরিষার তেল", "সরষের তেল"),
    "salt": ("nun", "লবণ", "নুন"), "sugar": ("chini", "চিনি"),
}
MONTHS = ("jan january জানুয়ারি জানুয়ারি", "feb february ফেব্রুয়ারি ফেব্রুয়ারি",
          "mar march মার্চ", "apr april এপ্রিল", "may মে", "jun june জুন",
          "jul july জুলাই", "aug august আগস্ট", "sep sept september সেপ্টেম্বর",
          "oct october অক্টোবর", "nov november নভেম্বর", "dec december ডিসেম্বর")

def parse_date(text):
    text = text.translate(BN).casefold()
    candidates = []
    for y, m, d in re.findall(r"\b(20\d{2})[-/.](\d{1,2})[-/.](\d{1,2})\b", text):
        candidates.append((y, m, d))
    for d, m, y in re.findall(r"\b(\d{1,2})\s*[-/.]\s*(\d{1,2})\s*[-/.]\s*(20\d{2})\b", text):
        candidates.append((y, m, d))
    for d, m, y in re.findall(r"(\d{1,2})\s+([^\W\d_]+(?:[\u0980-\u09ff]*))\.?\s+(20\d{2})", text):
        for i, names in enumerate(MONTHS, 1):
            if m in names.split():
                candidates.append((y, i, d))
    valid = set()
    for y, m, d in candidates:
        try: valid.add(date(int(y), int(m), int(d)).isoformat())
        except ValueError: pass
    return next(iter(valid)) if len(valid) == 1 else ""

NUM = r"[0-9]+(?:,[0-9]{3})*(?:[.:][0-9]+)?"
UNIT = r"kg|kgs|g|gm|gms|ltr|litre|litres|l|pcs|pes|pc|pe|nos|no|tray|কেজি|গ্রাম|লিটার|টি"
def parse_ocr(text):
    """Extract only explicit values. Unparsed lines and originals remain available."""
    rows, leftovers, totals = [], [], []
    day = parse_date(text)
    for line in text.translate(BN).splitlines():
        line = line.strip()
        if not line: continue
        clean = re.sub(r"[|₹]", " ", line)
        clean = re.sub(r"(?<=\d)[-:](?=\d{2}(?:\s|$))", ".", clean)
        clean = re.sub(r"\s+", " ", clean).strip()
        clean = re.sub(r"^[^\w\u0980-\u09ff]+", "", clean)
        clean = re.sub(r"[\s)\];:]+(?:[EF]|=|—|&|©|§|~)?\s*$", "", clean).strip()
        clean = re.sub(r"(?<=\d)[,](?=\d{2}(?:\s|$))", ".", clean)
        if parse_date(line): continue
        m = re.search(r"(?:grand\s+)?(?:total|মোট)\s*[:=–-]?\s*("+NUM+r")\s*$", clean, re.I)
        if m:
            totals.append(m.group(1).replace(",", "")); continue
        line = re.sub(r"^\d{1,3}[.)]\s*", "", clean)
        m = re.fullmatch(r"(.+?)\s+("+NUM+r")\s*("+UNIT+r")?\s+("+NUM+r")\s+("+NUM+r")", line, re.I)
        if m:
            item, qty, unit, rate, amount = m.groups()
            if not any(c.isalpha() for c in item):
                leftovers.append(clean); continue
            rows.append({"item":item.strip(), "quantity":qty.replace(",",""), "unit":unit or "",
                         "rate":rate.replace(",",""),"amount":amount.replace(",",""),"note":""})
        else: leftovers.append(clean)
    return {"date":day,"bill_total":totals[0] if len(set(totals))==1 else "", "rows":rows,"unparsed":leftovers}
