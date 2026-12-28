"""Step-cap enforcement tests for src/agent.py."""

import tempfile
import unittest
from pathlib import Path

from data.seed_db import seed
from src.agent import run_agent


class TestAgentBudgetStop(unittest.TestCase):
    def test_step_cap_halts_deep_audit(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            db = seed(Path(tmp) / "invoices.db")
            result = run_agent(
                "Do a deep audit of every single pending invoice one by one.",
                task_id="test_cap",
                max_steps=4,
                db_path=db,
            )
            self.assertEqual(result.status, "BUDGET_STOP")
            self.assertLessEqual(result.steps_used, 4)


if __name__ == "__main__":
    unittest.main()
