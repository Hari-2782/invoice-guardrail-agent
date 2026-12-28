# Failure Log

- **Generated:** 2026-12-28 18:30 UTC
- **Provider:** `mock` (`default`)
- **Failed tasks in this run:** 0/20

No failures in the latest run.

## Historical Failures Caught During Build & Testing

| ID | Root Cause | Symptom | Fix Applied |
| :--- | :--- | :--- | :--- |
| `Win32` | SQLite context manager commits but does not close handles on Windows | `PermissionError: [WinError 32]` during temp DB cleanup | Wrapped `sqlite3.connect()` calls with `contextlib.closing()` in `src/tools.py` |
| `T02` | Substring trigger `'pay'` matched `'payment'` in *"early payment discount"* | Unrequested `approve_payment` call (still blocked by confirmation guardrail) | Switched intent match to word-boundary regex `\b(approve|pay|release payment)\b` in `src/providers.py` |
| `T17` | Math extractor regex omitted leading `(` | Stripped opening parenthesis from `(149.99 * 7) + ...`, causing syntax error in `safe_calculate` | Allowed leading `(` in regex `[\(0-9]` in `src/providers.py` |
| `T17-eval` | Expected value in `tasks.json` was hand-computed wrong (`1111.4542` vs true `1111.5492`) | Test failed even though the calculator tool returned the exact correct answer | Updated `eval/tasks.json` expectation to `1111.5492` |

Run against a live free-tier LLM to capture real model failures too:
```bash
python eval/run_suite.py --provider openrouter --model prime-intellect/intellect-4:free
```
