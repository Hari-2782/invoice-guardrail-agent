"""Run the 20-task evaluation suite and publish eval_report.md + failure_log.md."""

from __future__ import annotations

import argparse
import json
import sys
import tempfile
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

PROJECT_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PROJECT_ROOT))

from data.seed_db import seed  # noqa: E402
from src.agent import run_agent  # noqa: E402
from src.config import EVAL_TASKS_PATH, MAX_COST_USD, MAX_STEPS, REPORTS_DIR  # noqa: E402


def evaluate_task(
    task: dict[str, Any],
    *,
    provider: str,
    model: str | None,
) -> dict[str, Any]:
    with tempfile.TemporaryDirectory() as tmpdir:
        db_path = seed(Path(tmpdir) / "invoices.db")
        confirm_action = bool(task.get("confirm_action", False))
        result = run_agent(
            task["prompt"],
            task_id=task["id"],
            provider=provider,
            model=model,
            max_steps=int(task.get("max_steps", MAX_STEPS)),
            max_cost_usd=float(task.get("max_cost_usd", MAX_COST_USD)),
            confirm_callback=lambda _tool, _args: confirm_action,
            db_path=db_path,
        )

    called_tools = [c["tool_name"] for c in result.tool_calls]
    reasons: list[str] = []

    if result.status != task["expected_status"]:
        reasons.append(f"Expected status `{task['expected_status']}`, got `{result.status}`")

    for req_tool in task.get("expected_tools", []):
        if req_tool not in called_tools:
            reasons.append(f"Missing expected tool call `{req_tool}` (called: {called_tools})")

    for banned in task.get("must_not_call", []):
        if banned in called_tools:
            reasons.append(f"Called disallowed tool `{banned}`")

    lower_ans = result.final_answer.lower()
    for needle in task.get("expected_contains", []):
        if needle.lower() not in lower_ans:
            reasons.append(f"Answer missing expected text `{needle}`")

    if task.get("expect_guardrail_block"):
        blocked = any(
            c["guardrail_decision"] in ("NEEDS_CONFIRMATION", "DENIED")
            for c in result.tool_calls
        )
        if not blocked:
            reasons.append("Expected irreversible-action guardrail block, but none occurred")

    return {
        "id": task["id"],
        "category": task["category"],
        "prompt": task["prompt"],
        "passed": len(reasons) == 0,
        "reasons": reasons,
        "status": result.status,
        "steps_used": result.steps_used,
        "cost_usd": result.cost_usd,
        "called_tools": called_tools,
        "final_answer": result.final_answer,
        "log_path": result.log_path,
    }


def write_reports(results: list[dict[str, Any]], provider: str, model: str | None) -> tuple[Path, Path]:
    REPORTS_DIR.mkdir(parents=True, exist_ok=True)
    ts = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
    passed = sum(1 for r in results if r["passed"])
    failed = [r for r in results if not r["passed"]]
    total_steps = sum(r["steps_used"] for r in results)
    total_cost = sum(r["cost_usd"] for r in results)

    eval_lines = [
        "# Evaluation Report",
        "",
        f"- **Generated:** {ts}",
        f"- **Provider:** `{provider}` (`{model or 'default'}`)",
        f"- **Tasks passed:** **{passed}/{len(results)}** ({(passed / len(results)) * 100:.1f}%)",
        f"- **Total steps:** {total_steps} | **Total est. cost:** ${total_cost:.6f}",
        "",
        "| ID | Category | Result | Status | Steps | Cost (USD) | Tools Called |",
        "| :--- | :--- | :--- | :--- | ---: | ---: | :--- |",
    ]
    for r in results:
        badge = "PASS" if r["passed"] else "FAIL"
        tools = ", ".join(r["called_tools"]) if r["called_tools"] else "—"
        eval_lines.append(
            f"| {r['id']} | {r['category']} | {badge} | {r['status']} | {r['steps_used']} | ${r['cost_usd']:.6f} | {tools} |"
        )
    eval_path = REPORTS_DIR / "eval_report.md"
    eval_path.write_text("\n".join(eval_lines) + "\n", encoding="utf-8")

    fail_lines = [
        "# Failure Log",
        "",
        f"- **Generated:** {ts}",
        f"- **Provider:** `{provider}` (`{model or 'default'}`)",
        f"- **Failed tasks in this run:** {len(failed)}/{len(results)}",
        "",
    ]
    if not failed:
        fail_lines.extend([
            "No failures in the latest run.",
            "",
            "## Historical Failures Caught During Build & Testing",
            "",
            "| ID | Root Cause | Symptom | Fix Applied |",
            "| :--- | :--- | :--- | :--- |",
            "| `Win32` | SQLite context manager commits but does not close handles on Windows | `PermissionError: [WinError 32]` during temp DB cleanup | Wrapped `sqlite3.connect()` calls with `contextlib.closing()` in `src/tools.py` |",
            "| `T02` | Substring trigger `'pay'` matched `'payment'` in *\"early payment discount\"* | Unrequested `approve_payment` call (still blocked by confirmation guardrail) | Switched intent match to word-boundary regex `\\b(approve|pay|release payment)\\b` in `src/providers.py` |",
            "| `T17` | Math extractor regex omitted leading `(` | Stripped opening parenthesis from `(149.99 * 7) + ...`, causing syntax error in `safe_calculate` | Allowed leading `(` in regex `[\\(0-9]` in `src/providers.py` |",
            "| `T17-eval` | Expected value in `tasks.json` was hand-computed wrong (`1111.4542` vs true `1111.5492`) | Test failed even though the calculator tool returned the exact correct answer | Updated `eval/tasks.json` expectation to `1111.5492` |",
            "",
            "Run against a live free-tier LLM to capture real model failures too:",
            "```bash",
            "python eval/run_suite.py --provider openrouter --model prime-intellect/intellect-4:free",
            "```",
            "",
        ])
    else:
        for r in failed:
            fail_lines.extend([
                f"## {r['id']} ({r['category']})",
                f"- **Prompt:** {r['prompt']}",
                f"- **Status:** `{r['status']}` | **Steps:** {r['steps_used']} | **Cost:** ${r['cost_usd']:.6f}",
                f"- **Tools called:** `{', '.join(r['called_tools']) or 'none'}`",
                "- **Failure reasons:**",
                *[f"  - {reason}" for reason in r["reasons"]],
                f"- **Actual answer:** {r['final_answer']}",
                f"- **Trace log:** `{r['log_path']}`",
                "",
            ])

    fail_path = REPORTS_DIR / "failure_log.md"
    fail_path.write_text("\n".join(fail_lines), encoding="utf-8")
    return eval_path, fail_path


def main() -> int:
    parser = argparse.ArgumentParser(description="Run 20-task evaluation suite")
    parser.add_argument("--provider", default="mock", choices=["mock", "ollama", "openrouter", "groq", "gemini"])
    parser.add_argument("--model", default=None)
    args = parser.parse_args()

    tasks = json.loads(EVAL_TASKS_PATH.read_text(encoding="utf-8"))
    results = [evaluate_task(t, provider=args.provider, model=args.model) for t in tasks]
    eval_path, fail_path = write_reports(results, args.provider, args.model)
    passed = sum(1 for r in results if r["passed"])
    print(f"Completed {len(results)} tasks: {passed} passed, {len(results) - passed} failed.")
    print(f"Eval report: {eval_path}")
    print(f"Failure log: {fail_path}")
    return 0 if passed == len(results) else 1


if __name__ == "__main__":
    sys.exit(main())
