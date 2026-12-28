"""Append-only structured JSONL logger for every tool call and run event."""

from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from .config import LOG_DIR


class ToolCallLogger:
    def __init__(self, run_id: str, task_id: str, log_dir: Path = LOG_DIR) -> None:
        self.run_id = run_id
        self.task_id = task_id
        self.log_dir = log_dir
        self.log_dir.mkdir(parents=True, exist_ok=True)
        self.log_path = self.log_dir / f"{run_id}.jsonl"
        self.records: list[dict[str, Any]] = []

    def _append(self, entry: dict[str, Any]) -> None:
        self.records.append(entry)
        with self.log_path.open("a", encoding="utf-8") as fh:
            fh.write(json.dumps(entry, ensure_ascii=False) + "\n")

    def log_tool_call(
        self,
        *,
        step_index: int,
        tool_name: str,
        arguments: dict[str, Any],
        result: Any,
        latency_ms: float,
        tokens_in: int,
        tokens_out: int,
        cumulative_cost_usd: float,
        guardrail_decision: str,
        confirmation_note: str | None = None,
    ) -> None:
        entry = {
            "event": "tool_call",
            "run_id": self.run_id,
            "task_id": self.task_id,
            "step_index": step_index,
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "tool_name": tool_name,
            "arguments": arguments,
            "result": result,
            "latency_ms": round(latency_ms, 2),
            "tokens_in": tokens_in,
            "tokens_out": tokens_out,
            "cumulative_cost_usd": round(cumulative_cost_usd, 6),
            "guardrail_decision": guardrail_decision,
            "confirmation_note": confirmation_note,
        }
        self._append(entry)

    def log_event(
        self,
        *,
        event: str,
        step_index: int,
        detail: dict[str, Any],
    ) -> None:
        entry = {
            "event": event,
            "run_id": self.run_id,
            "task_id": self.task_id,
            "step_index": step_index,
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "detail": detail,
        }
        self._append(entry)
