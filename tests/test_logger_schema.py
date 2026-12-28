"""Schema tests for ToolCallLogger JSONL entries."""

import json
import tempfile
import unittest
from pathlib import Path

from src.logger import ToolCallLogger


class TestLoggerSchema(unittest.TestCase):
    def test_tool_call_fields_persisted(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            logger = ToolCallLogger(run_id="r1", task_id="T01", log_dir=Path(tmp))
            logger.log_tool_call(
                step_index=1,
                tool_name="calculate",
                arguments={"expression": "2+2"},
                result={"result": 4},
                latency_ms=1.2,
                tokens_in=100,
                tokens_out=20,
                cumulative_cost_usd=0.0,
                guardrail_decision="ALLOWED",
            )
            line = logger.log_path.read_text(encoding="utf-8").strip()
            entry = json.loads(line)
            for field in (
                "event", "run_id", "task_id", "step_index", "timestamp",
                "tool_name", "arguments", "result", "latency_ms",
                "tokens_in", "tokens_out", "cumulative_cost_usd", "guardrail_decision",
            ):
                self.assertIn(field, entry)


if __name__ == "__main__":
    unittest.main()
