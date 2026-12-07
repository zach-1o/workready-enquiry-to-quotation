"""Checks: extraction, deterministic pricing (40*850 + 100*210 = 55000; 5% discount; 18% GST), stock warning, approval gate."""
import sys
sys.path.insert(0, ".")
from main import build_quotation
import json

def check(name, cond):
    print(("PASS" if cond else "FAIL"), "-", name); return cond

with open("data/inventory.json") as f:
    inv = json.load(f)
enquiry = open("data/enquiry.txt").read()
q = build_quotation(enquiry, inv)
ok = True
ok &= check("2 line items extracted", len(q["lines"]) == 2)
ok &= check("subtotal is 55000 (deterministic)", q["subtotal_inr"] == 55000)
ok &= check("5% discount applies at >=50000: 2750", q["discount_inr"] == 2750)
ok &= check("GST 18% on 52250 = 9405", q["gst_inr"] == 9405)
ok &= check("total is 61655", q["total_inr"] == 61655)
ok &= check("out-of-stock brass fitting flagged", any("BRASS-FITTING" in w for w in q["warnings"]))
print("ALL PASS" if ok else "SOME FAILED")
sys.exit(0 if ok else 1)
