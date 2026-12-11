"""Checks: extraction, corrected deterministic pricing (only the fulfillable
steel valve is billed: 40*850 = 34000; no discount below 50000; 18% GST),
back-order handling, PVC/inch extraction, SKU matching, approval gate."""
import json
import subprocess
import sys
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(BASE_DIR))
from main import build_quotation, extract_items, sku_lookup, load_json  # noqa: E402


def check(name, cond):
    print(("PASS" if cond else "FAIL"), "-", name); return cond


inv = load_json("inventory.json")
with open(BASE_DIR / "data" / "enquiry.txt", encoding="utf-8") as f:
    enquiry = f.read()
q = build_quotation(enquiry, inv)
ok = True
ok &= check("1 fulfillable line item", len(q["lines"]) == 1)
ok &= check("subtotal is 34000 (steel valve only)", q["subtotal_inr"] == 34000)
ok &= check("no discount below the 50000 threshold", q["discount_inr"] == 0)
ok &= check("GST 18% on 34000 = 6120", q["gst_inr"] == 6120)
ok &= check("total is 40120", q["total_inr"] == 40120)
ok &= check("out-of-stock brass fitting flagged", any("BRASS-FITTING" in w for w in q["warnings"]))
ok &= check("out-of-stock line is back-ordered, not billed",
            len(q["backordered"]) == 1 and q["backordered"][0]["sku"] == "BRASS-FITTING-15MM")
ok &= check("total excludes the back-ordered line",
            q["total_inr"] != 61655 and q["backordered"][0]["line_total_inr"] == 21000)

# Partial-stock edge: if the valve's stock drops below the request, the whole
# line is back-ordered and the total is 0 — never a partial bill.
low_stock = {k: dict(v) for k, v in inv.items()}
low_stock["STEEL-VALVE-25MM"]["stock"] = 10
q_low = build_quotation(enquiry, low_stock)
ok &= check("partial stock: valve moves to back-order, total is 0",
            len(q_low["lines"]) == 0 and q_low["total_inr"] == 0
            and len(q_low["backordered"]) == 2)

# PVC enquiry: the previously unmatchable "PVC pipe 2 inch" item.
with open(BASE_DIR / "data" / "enquiry_pvc.txt", encoding="utf-8") as f:
    pvc_enquiry = f.read()
q_pvc = build_quotation(pvc_enquiry, inv)
ok &= check("PVC enquiry: 1 line, subtotal 1900, GST 342, total 2242",
            len(q_pvc["lines"]) == 1 and q_pvc["subtotal_inr"] == 1900
            and q_pvc["gst_inr"] == 342 and q_pvc["total_inr"] == 2242)

# Unknown item: a warning and zero lines, not a crash.
q_unknown = build_quotation("Hi, we need 5 titanium bolt 10mm urgently. — Sharma Traders", inv)
ok &= check("unknown item warns and bills nothing",
            len(q_unknown["lines"]) == 0 and q_unknown["total_inr"] == 0
            and any("unknown item" in w for w in q_unknown["warnings"]))

# Messy enquiry: extra spaces, mixed case, comma-separated list.
q_messy = build_quotation(
    "Hi, we need   40  STEEL VALVE 25MM, and 100 brass fitting 15mm. Please quote. — Sharma Traders",
    inv)
ok &= check("messy enquiry (spaces/case/commas) gives the same totals as the original",
            len(q_messy["lines"]) == 1 and q_messy["total_inr"] == 40120
            and len(q_messy["backordered"]) == 1)

# Zero quantity: a warning and no line, not a Rs 0 line in the totals.
q_zero = build_quotation("we need 0 steel valve 25mm", inv)
ok &= check("zero quantity warns and bills nothing",
            len(q_zero["lines"]) == 0 and any("invalid quantity" in w for w in q_zero["warnings"]))

# SKU lookup: full-name scoring, not first/last-word substring matching.
ok &= check("steel valve 25mm matches STEEL-VALVE-25MM",
            sku_lookup("STEEL VALVE 25MM", inv)[0] == "STEEL-VALVE-25MM")
ok &= check("brass fitting 20mm does not match the 15mm SKU",
            sku_lookup("BRASS FITTING 20MM", inv)[0] is None)

# Approval gate (subprocess, run from the repo directory).
no_approve = subprocess.run([sys.executable, "main.py"], capture_output=True, text=True, cwd=BASE_DIR)
ok &= check("without --approve nothing is released",
            "Awaiting human approval" in no_approve.stdout and no_approve.returncode == 0)
approved = subprocess.run([sys.executable, "main.py", "--approve"], capture_output=True, text=True, cwd=BASE_DIR)
ok &= check("with --approve the release line prints",
            "APPROVED by human" in approved.stdout and approved.returncode == 0)
released = list((BASE_DIR / "out" / "quotations").glob("Q-*.json"))
ok &= check("approved run wrote a released quotation record",
            bool(released) and json.loads(released[-1].read_text())["total_inr"] == 40120)

print("ALL PASS" if ok else "SOME FAILED")
sys.exit(0 if ok else 1)
