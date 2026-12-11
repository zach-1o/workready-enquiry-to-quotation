# Enquiry-to-Quotation Agent — WorkReady Labs

Built for Amit Sahu's application — IIT Madras — Data Science and AI, Bengaluru, India. Available full-time now, remote from India.

## The problem
WorkReady Labs builds production AI for multi-crore manufacturers and exporters: sales agents, AI inside their existing ERPs, automation across purchasing, production, marketing and leadership reporting. The messiest process is the sales enquiry: unstructured enquiries arrive, quotations are built by hand, inventory lookups mean asking someone. The agent must read/write the client's existing ERP, not replace it.

> The quoted phrases above are the company's own words, not measurements from this repo — nothing in this demo measures them.

## What this does
An enquiry-to-quotation draft builder. Input: an unstructured enquiry in `data/enquiry.txt` ("we need 40 steel valve 25mm and 100 brass fitting 15mm…") and an inventory snapshot in `data/inventory.json` (SKU, name, unit price in ₹, stock on hand). Behaviour: it extracts (quantity, item) pairs, looks each item up in the inventory, and builds a quotation — lines that are in stock are billed; lines with insufficient stock are listed as back-order and are **not** billed. Pricing is deterministic code, never an LLM: subtotal, then a 5% discount when the fulfillable subtotal is ₹50,000 or more, then 18% GST on the discounted amount. Output: a printed draft quotation; with `--approve` the quotation is released to `out/quotations/Q-<date>-001.json` (the ERP-write seam — demo only, no email is sent).
Standard library only — no API keys, no live LLM call. Item extraction is a deterministic stand-in (marked `LLM_SEAM` on `extract_items()` in `main.py`) for the LLM extraction a production system would use; it handles known inventory names and `<qty> <words> <number>mm|inch` phrasings only.

## Pricing rules
- GST: 18% on the discounted subtotal.
- Discount: 5% when the fulfillable subtotal is ₹50,000 or more, else 0%.
- Out-of-stock lines are never billed; they are listed as back-order.
(Source for the rates: demo assumptions for this pitch — confirm the client's actual GST/discount schedule before using these numbers commercially.)

## Limits
The eval checks this repo's own deterministic code against cases written in `data/` — it proves the code does what was written, not that it handles unseen real input. Held-out cases (the PVC enquiry, an unknown item, a messy enquiry, a partial-stock edge) live in `eval.py` and are reported separately from the main enquiry.

## Run it
```bash
python3 main.py        # demo on the sample data in data/
python3 main.py --approve   # release the quotation to out/quotations/ (demo only, no email sent)
python3 eval.py        # runs the checks and prints a pass/fail report
python3 -m pytest      # tests/ smoke tests (or: python3 tests/test_smoke.py)
```

Repo: https://github.com/zach-1o/workready-enquiry-to-quotation

Licence: MIT — see LICENSE.
