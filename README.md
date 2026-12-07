# Enquiry-to-Quotation Agent — WorkReady Labs

Built for Amit Sahu's application — IIT Madras, Computer Science, Bengaluru, India. Available full-time now, remote from India.

## The problem
WorkReady Labs builds production AI for multi-crore manufacturers and exporters: sales agents, AI inside their existing ERPs, automation across purchasing, production, marketing and leadership reporting. The messiest process is the sales enquiry: unstructured enquiries arrive, quotations are built by hand, inventory lookups mean asking someone. The agent must read/write the client's existing ERP, not replace it.

## What this does
See `main.py` — runnable with the Python standard library only, no API keys needed.
A deterministic mock stands in where a real LLM API would plug in (marked `LLM_SEAM` in the code); swap that function for an OpenAI/Gemini/Claude call and nothing else changes.

## Run it
```bash
python3 main.py        # demo on the sample data in data/
python3 eval.py        # runs the checks and prints a pass/fail report
```

## Push it to GitHub
```bash
cd workready-enquiry-to-quotation
git init
git add .
git commit -m "Initial commit: Enquiry-to-Quotation Agent — WorkReady Labs"
git branch -M main
git remote add origin https://github.com/zach-1o/workready-enquiry-to-quotation.git
git push -u origin main
```
Repo name: `workready-enquiry-to-quotation` — create it on github.com/zach-1o first (empty repo, no README).
