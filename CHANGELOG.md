# Changelog

## 0.1.0 — 2026-12-29
- Initial narrow-scope **Invoice Checking & Reconciliation Agent** (`src/agent.py`, `src/tools.py`, `src/budget.py`, `src/logger.py`, `src/providers.py`).
- Added free-tier LLM provider support (`mock`, `ollama`, `openrouter`, `groq`, `gemini`).
- Added code-enforced confirmation gates for irreversible actions (`approve_payment`, `send_vendor_email`).
- Added hard per-run caps (`MAX_STEPS = 8`, `MAX_COST_USD = 0.15`) and append-only JSONL tool-call logging.
- Added 20-task evaluation suite (`eval/tasks.json`), evaluation report, and honest failure log (`reports/failure_log.md`).
- Expanded unit tests, docs, CI workflow, PR template, and log-summary CLI via independent pull requests.
