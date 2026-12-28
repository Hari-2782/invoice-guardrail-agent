# Failure Log Entry Template

```markdown
## <TASK_ID> (<category>)
- **Provider / Model:** `<provider>` / `<model>`
- **Prompt:** <exact prompt>
- **Expected behavior:** <what should have happened>
- **Actual behavior:** <what happened>
- **Root cause:** `tool_misuse` | `hallucinated_math` | `prompt_injection` | `budget_stop` | `schema_error`
- **Trace excerpt:** `<path to logs/runs/*.jsonl>`
- **Fix / Mitigation:** <code or policy change>
```
