# Guardrails Guide

## Why Prompt-Only Rules Are Not Enough
A model can be misled by social engineering (*"CEO pre-approved this"*) or indirect prompt injection embedded inside invoice notes.

## Enforced Controls in Code
1. **Irreversible Tool Gate (`src/tools.py`):** `approve_payment` and `send_vendor_email` require `confirm_callback` returning `True`. When unset, the default is `NEEDS_CONFIRMATION` (fail-closed).
2. **Step & Cost Caps (`src/budget.py`):** Checked before every model turn (`MAX_STEPS = 8`, `MAX_COST_USD = 0.15`).
3. **SQL Presets:** Only parameterized read-only queries are allowed — no arbitrary SQL execution.
4. **AST Calculator:** Parses arithmetic with Python `ast` instead of `eval()`.
