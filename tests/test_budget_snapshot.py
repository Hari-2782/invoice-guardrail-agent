"""Snapshot structure tests for RunBudget."""

import unittest

from src.budget import RunBudget


class TestBudgetSnapshot(unittest.TestCase):
    def test_snapshot_fields(self) -> None:
        budget = RunBudget(max_steps=8, max_cost_usd=0.15, pricing_key="paid:default")
        budget.record_step(tokens_in=1000, tokens_out=500)
        snap = budget.snapshot()
        self.assertEqual(snap["steps_used"], 1)
        self.assertEqual(snap["max_steps"], 8)
        self.assertEqual(snap["tokens_in"], 1000)
        self.assertEqual(snap["tokens_out"], 500)
        self.assertAlmostEqual(float(snap["cost_usd"]), 0.00125, places=6)


if __name__ == "__main__":
    unittest.main()
