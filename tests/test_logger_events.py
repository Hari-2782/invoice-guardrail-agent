"""Event ordering tests for ToolCallLogger."""

import json
import tempfile
import unittest
from pathlib import Path

from src.logger import ToolCallLogger


class TestLoggerEvents(unittest.TestCase):
    def test_event_sequence(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            logger = ToolCallLogger(run_id="r2", task_id="T02", log_dir=Path(tmp))
            logger.log_event(event="run_start", step_index=0, detail={})
            logger.log_tool_call(
                step_index=1,
                tool_name="query_db",
                arguments={"sql_preset": "list_pending_invoices", "params": []},
                result={"row_count": 13},
                latency_ms=2.0,
                tokens_in=120,
                tokens_out=25,
                cumulative_cost_usd=0.0,
                guardrail_decision="ALLOWED",
            )
            logger.log_event(event="run_complete", step_index=2, detail={"answer": "ok"})
            events = [json.loads(l)["event"] for l in logger.log_path.read_text(encoding="utf-8").splitlines()]
            self.assertEqual(events, ["run_start", "tool_call", "run_complete"])


if __name__ == "__main__":
    unittest.main()
