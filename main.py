"""Enquiry-to-Quotation Agent (WorkReady Labs pitch demo).
Reads an unstructured sales enquiry, extracts line items, looks up inventory
in an ERP-style store, and builds a quotation.
PRICING MATH IS DETERMINISTIC CODE — no LLM in the pricing math. The LLM
(LLM_SEAM) only extracts text; totals, discount and GST are computed here.
Nothing is sent without human approval: run with --approve to release it.
"""
import argparse
import datetime
import difflib
import json
import re
import sys
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent
DATA_DIR = BASE_DIR / "data"

GST_RATE, DISCOUNT_THRESHOLD, DISCOUNT_RATE = 0.18, 50000, 0.05


def load_json_file(path):
    """Load a JSON file, exiting with a named one-line error (not a traceback)."""
    try:
        with open(path, encoding="utf-8") as f:
            return json.load(f)
    except FileNotFoundError:
        print(f"error: data file not found: {path}", file=sys.stderr)
        sys.exit(2)
    except json.JSONDecodeError as e:
        print(f"error: {path} is not valid JSON: {e}", file=sys.stderr)
        sys.exit(2)


def load_json(name, data_dir=None):
    return load_json_file((data_dir or DATA_DIR) / name)


def _normalise(name):
    return " ".join(name.lower().replace("(", " ").replace(")", " ").split())


def extract_items(text, inventory=None):
    """LLM_SEAM: in production an LLM extracts items; here a deterministic
    lookup does it. Matches known inventory names in the text; the regex
    below is only a fallback for unseen items, and it handles mm and inch.
    It does NOT handle quantities written as words (e.g. 'forty')."""
    found = []
    low = text.lower()
    if inventory:
        for sku, item in inventory.items():
            name = item["name"].lower()
            # "pvc pipe 2 inch (per metre)" -> match on "pvc pipe 2 inch"
            core = re.sub(r"\s*\(.*?\)\s*$", "", name)
            m = re.search(r"(\d+)\s+" + re.escape(core), low)
            if m:
                found.append((int(m.group(1)), item["name"].upper()))
        if found:
            return found
    for qty, sku in re.findall(
            r"(\d+)\s+([A-Za-z]+(?:\s+[A-Za-z]+)?\s+\d+\s*(?:mm|inch|in\b))", text, re.I):
        found.append((int(qty), sku.strip().upper()))
    return found


def sku_lookup(name, inventory):
    """Return (sku, item) for the unique best full-name match, or
    (None, None) when there is no match or the match is ambiguous.
    Numeric tokens (sizes) must match exactly: "brass fitting 20mm" must
    never match the 15mm SKU, however similar the words are."""
    target = _normalise(name)
    target_nums = re.findall(r"\d+", target)
    scored = []
    for sku, item in inventory.items():
        cand = _normalise(item["name"])
        if target_nums and re.findall(r"\d+", cand) != target_nums:
            continue  # size numbers differ — not the same item
        scored.append((difflib.SequenceMatcher(None, target, cand).ratio(), sku, item))
    scored.sort(key=lambda t: t[0], reverse=True)
    if not scored or scored[0][0] < 0.8:
        return None, None
    if len(scored) > 1 and scored[0][0] == scored[1][0]:
        return None, None  # ambiguous — caller warns "unknown item"
    return scored[0][1], scored[0][2]


def build_quotation(enquiry_text, inventory):
    """Lines with insufficient stock are NEVER billed: they go to
    `backordered` and are listed separately. Policy: a short line is not
    partially billed either — the whole requested quantity is back-ordered."""
    lines, backordered, warnings = [], [], []
    for qty, name in extract_items(enquiry_text, inventory):
        sku, item = sku_lookup(name, inventory)
        if not item:
            warnings.append(f"unknown item: {name}"); continue
        if qty <= 0:
            warnings.append(f"invalid quantity for {name}: {qty}"); continue
        if item["unit_price_inr"] < 0 or item["stock"] < 0:
            warnings.append(f"invalid inventory data for {sku}"); continue
        if item["stock"] < qty:
            warnings.append(f"{sku}: only {item['stock']} in stock, requested {qty}")
            backordered.append({"sku": sku, "name": item["name"], "qty": qty,
                                "unit_price_inr": item["unit_price_inr"],
                                "line_total_inr": qty * item["unit_price_inr"],
                                "available": item["stock"]})
            continue  # <-- do not bill what cannot be supplied
        lines.append({"sku": sku, "name": item["name"], "qty": qty,
                      "unit_price_inr": item["unit_price_inr"],
                      "line_total_inr": qty * item["unit_price_inr"]})
    subtotal = sum(l["line_total_inr"] for l in lines)
    discount = round(subtotal * DISCOUNT_RATE, 2) if subtotal >= DISCOUNT_THRESHOLD else 0.0
    taxable = subtotal - discount
    gst = round(taxable * GST_RATE, 2)
    return {"lines": lines, "backordered": backordered,
            "subtotal_inr": subtotal, "discount_inr": discount,
            "gst_inr": gst, "total_inr": round(taxable + gst, 2), "warnings": warnings}


def release_quotation(q, enquiry_text):
    """ERP-write seam: in production this writes the quotation back to the
    client's ERP; here it writes a JSON record to out/quotations/."""
    out_dir = BASE_DIR / "out" / "quotations"
    out_dir.mkdir(parents=True, exist_ok=True)
    qid = "Q-" + datetime.date.today().isoformat() + "-001"
    record = {"quotation_id": qid, "status": "released",
              "released_at": datetime.datetime.now(datetime.timezone.utc).isoformat(),
              "enquiry": enquiry_text.strip(), **q}
    path = out_dir / f"{qid}.json"
    with open(path, "w", encoding="utf-8") as f:
        json.dump(record, f, indent=2, ensure_ascii=False)
    return path


def main():
    parser = argparse.ArgumentParser(description="Draft a quotation from an enquiry and an inventory snapshot.")
    parser.add_argument("--approve", action="store_true",
                        help="release the quotation (writes out/quotations/Q-<date>-001.json; demo only, no email sent)")
    parser.add_argument("--enquiry-file", type=Path, default=DATA_DIR / "enquiry.txt",
                        help="enquiry text file (default: data/enquiry.txt)")
    parser.add_argument("--inventory-file", type=Path, default=DATA_DIR / "inventory.json",
                        help="inventory JSON file (default: data/inventory.json)")
    parser.add_argument("--data-dir", type=Path, default=DATA_DIR,
                        help="directory holding the input files")
    args = parser.parse_args()

    inventory = load_json_file(args.inventory_file)
    for sku, item in inventory.items():
        for field in ("name", "unit_price_inr", "stock"):
            if field not in item:
                print(f"error: inventory item {sku!r} is missing required field: {field!r}", file=sys.stderr)
                sys.exit(2)
    try:
        with open(args.enquiry_file, encoding="utf-8") as f:
            enquiry = f.read()
    except FileNotFoundError:
        print(f"error: data file not found: {args.enquiry_file}", file=sys.stderr)
        sys.exit(2)

    q = build_quotation(enquiry, inventory)
    print("Quotation (draft — NOT sent)")
    for l in q["lines"]:
        print(f"  {l['qty']} x {l['name']} @ ₹{l['unit_price_inr']} = ₹{l['line_total_inr']}")
    for l in q.get("backordered", []):
        print(f"  BACK-ORDER (not billed): {l['qty']} x {l['name']} @ ₹{l['unit_price_inr']} = ₹{l['line_total_inr']} (only {l['available']} in stock)")
    print(f"  Subtotal ₹{q['subtotal_inr']:g}  Discount ₹{q['discount_inr']:g}  GST ₹{q['gst_inr']:g}  TOTAL ₹{q['total_inr']:g}")
    for w in q["warnings"]:
        print("  WARNING:", w)
    if args.approve:
        path = release_quotation(q, enquiry)
        print(f"APPROVED by human — quotation released to {path} (demo: no email sent).")
    else:
        print("Awaiting human approval — run with --approve to release.")


if __name__ == "__main__":
    main()
