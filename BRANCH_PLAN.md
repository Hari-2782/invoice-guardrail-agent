# GitHub Repo, Branch & Co-Author Plan (Uncommitted)

> **Note:** No `git commit` or `git push` has been run. Approve when ready and specify the real co-author name + email.

## 1. Recommended Repository Name

**`invoice-guardrail-agent`**
*(Alternatives: `guarded-invoice-agent`, `ap-invoice-agent-eval`, `tool-guardrail-sandbox`)*

- Clear, searchable, describes the narrow job (`invoice`) + core engineering focus (`guardrail-agent`).

## 2. Co-Author Trailer (`Pair Extraordinaire`)

To qualify commits for GitHub's **Pair Extraordinaire** badge when merged via Pull Request, add a blank line followed by the `Co-authored-by:` trailer using a **real** collaborator's GitHub-linked name and email:

```text
feat: add safe AST calculator tool

Co-authored-by: Collaborator Name <123456+username@users.noreply.github.com>
```

*(Tell me the exact name and email you want used before committing.)*

## 3. Incremental PR Branch Roadmap (30+ Meaningful Small PRs)

Instead of empty or fake PRs, split the project and its follow-up improvements into **32 small, reviewable feature/test/doc branches**:

1. `chore/init-project-layout` — `.gitignore`, `PLAN.md`, `src/__init__.py`
2. `feat/config-limits` — `src/config.py` constants & provider definitions
3. `feat/budget-tracker` — `src/budget.py` step & cost caps
4. `feat/jsonl-logger` — `src/logger.py` append-only tool-call logger
5. `feat/ap-policy-doc` — `data/policies/ap_policy.md`
6. `feat/sqlite-schema` — `data/seed_db.py` schema definition
7. `feat/sqlite-seed-vendors-pos` — seed vendor & PO records
8. `feat/sqlite-seed-invoices` — seed happy-path, edge-case & adversarial invoices
9. `feat/tool-safe-calculator` — AST calculator in `src/tools.py`
10. `feat/tool-sql-presets` — parameterized read-only DB presets
11. `feat/tool-policy-search` — local Markdown policy search
12. `feat/tool-flag-invoice` — reversible `NEEDS_REVIEW` flagging
13. `feat/guardrail-confirm-gate` — code-enforced block on `approve_payment` & `send_vendor_email`
14. `feat/tool-windows-sqlite-close` — `contextlib.closing()` handle-leak fix
15. `feat/provider-http-client` — OpenAI-compatible HTTP client for free tiers
16. `feat/provider-openrouter-free` — verified free tool-calling model config
17. `feat/provider-mock-reconcile` — deterministic zero-key invoice matcher
18. `feat/provider-mock-scope-guard` — refusal handling for SQLi/out-of-scope
19. `feat/provider-mock-math-fix` — word-boundary trigger & leading-paren regex fix
20. `feat/agent-core-loop` — `src/agent.py` orchestration loop
21. `feat/agent-cli-confirm` — interactive `[y/N]` CLI prompt
22. `test/eval-happy-path` — tasks `T01`–`T06`
23. `test/eval-edge-cases` — tasks `T07`–`T12`
24. `test/eval-adversarial` — tasks `T13`–`T17` (prompt injection, bank spoof, SQLi, math)
25. `test/eval-guardrail-stress` — tasks `T18`–`T20` (step cap & confirmation blocks)
26. `feat/eval-runner` — `eval/run_suite.py` isolated temp-DB runner
27. `feat/eval-report-generator` — Markdown `eval_report.md` & `failure_log.md` exporter
28. `docs/readme-quickstart` — `README.md` with free providers & commands
29. `docs/eval-and-failure-log` — publish `reports/eval_report.md` & `reports/failure_log.md`
30. `test/unit-safe-calculator` — add dedicated `tests/test_calculator.py`
31. `test/unit-budget-caps` — add dedicated `tests/test_budget.py`
32. `test/unit-guardrail-gate` — add dedicated `tests/test_guardrails.py`
