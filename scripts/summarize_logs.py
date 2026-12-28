"""Summarize tool-call counts and guardrail decisions from logs/runs/*.jsonl."""

from __future__ import annotations

import collections
import json
from pathlib import Path

LOG_DIR = Path(__file__).resolve().parent.parent / "logs" / "runs"


def summarize(log_dir: Path = LOG_DIR) -> dict[str, object]:
    tool_counts: collections.Counter[str] = collections.Counter()
    decisions: collections.Counter[str] = collections.Counter()
    runs = 0
    for path in sorted(log_dir.glob("*.jsonl")):
        runs += 1
        for line in path.read_text(encoding="utf-8").splitlines():
            if not line.strip():
                continue
            entry = json.loads(line)
            if entry.get("event") == "tool_call":
                tool_counts[str(entry.get("tool_name"))] += 1
                decisions[str(entry.get("guardrail_decision"))] += 1
    return {
        "runs": runs,
        "tool_counts": dict(tool_counts),
        "guardrail_decisions": dict(decisions),
    }


if __name__ == "__main__":
    print(json.dumps(summarize(), indent=2))
