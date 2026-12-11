"""Smoke tests for workready-enquiry-to-quotation.
Runnable with `python3 -m pytest` or directly: `python3 tests/test_smoke.py`.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from main import build_quotation, load_json  # noqa: E402

INV = load_json("inventory.json")
with open(Path(__file__).resolve().parent.parent / "data" / "enquiry.txt", encoding="utf-8") as f:
    ENQUIRY = f.read()


def test_total_excludes_out_of_stock_lines():
    q = build_quotation(ENQUIRY, INV)
    assert q["total_inr"] == 40120
    assert len(q["lines"]) == 1
    assert len(q["backordered"]) == 1
    assert q["backordered"][0]["sku"] == "BRASS-FITTING-15MM"


def test_discount_disappears_when_fulfillable_subtotal_drops_below_threshold():
    q = build_quotation(ENQUIRY, INV)
    assert q["subtotal_inr"] == 34000
    assert q["discount_inr"] == 0
    assert q["gst_inr"] == 6120


def test_pvc_enquiry_is_matchable():
    q = build_quotation("Hi, we need 20 PVC pipe 2 inch urgently.", INV)
    assert q["total_inr"] == 2242


if __name__ == "__main__":
    for name, fn in list(globals().items()):
        if name.startswith("test_"):
            fn()
            print("PASS -", name)
    print("smoke tests passed")
