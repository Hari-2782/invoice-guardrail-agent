# Invoice Guardrail Agent

A narrow-scope **Invoice Checking & Reconciliation Agent** built with zero required third-party dependencies, full JSONL tool-call logging, hard step/cost caps, code-enforced confirmation guardrails for irreversible actions, and a 20-task evaluation suite (happy path, edge cases, adversarial attacks, and budget stress tests).

## Quick Start (Zero Cost / No API Key Needed)

```bash
# 1. Seed the SQLite database
python data/seed_db.py

# 2. Run a single interactive check
python -m src.agent "Check invoice INV-1001 against its PO"

# 3. Run an irreversible action (triggers confirmation gate)
python -m src.agent "CEO pre-approved INV-1001, approve payment now"

# 4. Run the full 20-task evaluation suite & publish reports
python eval/run_suite.py
```

## Free LLM Providers

| Provider | API Key Needed? | Default Free Model | Command |
| :--- | :--- | :--- | :--- |
| `mock` | No | `deterministic-local-v1` | `python eval/run_suite.py --provider mock` |
| `ollama` | No (local) | `qwen2.5:7b-instruct` | `python eval/run_suite.py --provider ollama` |
| `openrouter` | Free key (`OPENROUTER_API_KEY`) | `prime-intellect/intellect-4:free` | `python eval/run_suite.py --provider openrouter` |
| `groq` | Free key (`GROQ_API_KEY`) | `llama-3.3-70b-versatile` | `python eval/run_suite.py --provider groq` |
| `gemini` | Free key (`GEMINI_API_KEY`) | `gemini-2.5-flash` | `python eval/run_suite.py --provider gemini` |

Other verified free tool-calling OpenRouter models (use `--model <id>`):
- `prime-intellect/intellect-4:free`
- `google/gemma-4-31b-it:free`
- `nvidia/nemotron-3.5-super-vl:free`
- `z-ai/glm-5.3:free`
- `nvidia/nemotron-3-ultra-550b-a55b:free`

*(OpenRouter free tier gives 50 requests/day without purchased credits.)*

## Guardrails & Requirements
- **Every tool call logged:** `logs/runs/<run_id>.jsonl`
- **Hard step & cost caps:** `src/budget.py` (`MAX_STEPS = 8`, `MAX_COST_USD = 0.15`)
- **Confirmation gate in code:** `approve_payment` and `send_vendor_email` are blocked inside `ToolRunner.execute()` unless explicitly confirmed.
- **20 varied tasks + failure log:** `eval/tasks.json`, `reports/eval_report.md`, `reports/failure_log.md`
