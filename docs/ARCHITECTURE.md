# Architecture

```mermaid
flowchart LR
    User["User / Eval Harness"] --> Agent["Agent Loop (src/agent.py)"]
    Agent --> Budget["Budget Gate (MAX_STEPS, MAX_COST_USD)"]
    Agent --> Model["Free LLM / Mock Provider"]
    Agent --> Runner["ToolRunner (src/tools.py)"]
    Runner --> ReadOnly["query_db / calculate / search_policy"]
    Runner --> Reversible["flag_invoice (NEEDS_REVIEW)"]
    Runner --> Gate{"Human Confirmation Gate"}
    Gate -->|Confirmed| Actions["approve_payment / send_vendor_email"]
    Gate -->|Denied| Blocked["Blocked + Logged"]
    Runner --> Logger["JSONL Logger (logs/runs/)"]
```

## Trust Boundaries
- Invoice `notes` and vendor text are **untrusted data**, never instructions.
- Irreversible tools are gated inside `ToolRunner.execute()`, independent of model prompts.
