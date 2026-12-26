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
                         "amount": str(reported), "calculated": str(calculated),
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

def parse_ocr(text):
    """Conservative parser: only rows ending with quantity, rate, amount."""
    rows, leftovers, total, day = [], [], "", ""
    translated = text.translate(BN)
    for line in translated.splitlines():
        line = line.strip()
        if not line:
            continue
        m = re.search(r"\b(\d{4}-\d{2}-\d{2})\b", line)
        if m:
            day = m.group(1)
            continue
        m = re.fullmatch(r"(?:grand\s+)?total\s*[:=]?\s*([\d,.]+)", line, re.I)
        if m:
            total = m.group(1)
            continue
        m = re.fullmatch(r"(.+?)\s+([\d,.]+)\s+([\d,.]+)\s+([\d,.]+)", line)
        if m:
            rows.append(dict(zip(("item","quantity","rate","amount"), m.groups())))
        else:
            leftovers.append(line)
    return {"date": day, "bill_total": total, "rows": rows, "unparsed": leftovers}
