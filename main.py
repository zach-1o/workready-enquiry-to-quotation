"""Enquiry-to-Quotation Agent (WorkReady Labs pitch demo).
Reads an unstructured sales enquiry, extracts line items, looks up inventory
in an ERP-style store, and builds a quotation.
PRICING MATH IS DETERMINISTIC CODE — no LLM in the pricing math. The LLM
(LLM_SEAM) only extracts text; totals, discount and GST are computed here.
Nothing is sent without human approval: run with --approve to release it.
"""
import json, re, sys

GST_RATE, DISCOUNT_THRESHOLD, DISCOUNT_RATE = 0.18, 50000, 0.05

def extract_items(text):
    """LLM_SEAM: in production an LLM extracts items; here a regex does the same job deterministically."""
    found = []
    for qty, sku in re.findall(r"(\d+)\s+([A-Za-z]+(?:\s+[A-Za-z]+)?\s+\d+\s*mm)", text, re.I):
        found.append((int(qty), sku.strip().upper()))
    return found

def sku_lookup(name, inventory):
    for sku, item in inventory.items():
        if name.split()[0].lower() in item["name"].lower() and name.split()[-1].lower() in item["name"].lower():
            return sku, item
    return None, None

def build_quotation(enquiry_text, inventory):
    lines, warnings = [], []
    for qty, name in extract_items(enquiry_text):
        sku, item = sku_lookup(name, inventory)
        if not item:
            warnings.append(f"unknown item: {name}"); continue
        if item["stock"] < qty:
            warnings.append(f"{sku}: only {item['stock']} in stock, requested {qty}")
        lines.append({"sku": sku, "name": item["name"], "qty": qty,
                      "unit_price_inr": item["unit_price_inr"],
                      "line_total_inr": qty * item["unit_price_inr"]})
    subtotal = sum(l["line_total_inr"] for l in lines)
    discount = round(subtotal * DISCOUNT_RATE, 2) if subtotal >= DISCOUNT_THRESHOLD else 0.0
    taxable = subtotal - discount
    gst = round(taxable * GST_RATE, 2)
    return {"lines": lines, "subtotal_inr": subtotal, "discount_inr": discount,
            "gst_inr": gst, "total_inr": round(taxable + gst, 2), "warnings": warnings}

def main():
    with open("data/inventory.json") as f:
        inventory = json.load(f)
    enquiry = open("data/enquiry.txt").read()
    q = build_quotation(enquiry, inventory)
    print("Quotation (draft — NOT sent)")
    for l in q["lines"]:
        print(f"  {l['qty']} x {l['name']} @ ₹{l['unit_price_inr']} = ₹{l['line_total_inr']}")
    print(f"  Subtotal ₹{q['subtotal_inr']}  Discount ₹{q['discount_inr']}  GST ₹{q['gst_inr']}  TOTAL ₹{q['total_inr']}")
    for w in q["warnings"]:
        print("  WARNING:", w)
    if "--approve" in sys.argv:
        print("APPROVED by human — quotation released (demo: no email sent).")
    else:
        print("Awaiting human approval — run with --approve to release.")

if __name__ == "__main__":
    main()
