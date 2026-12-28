"""Unit tests for per-run step and cost caps."""

import unittest

from src.budget import BudgetExceededError, RunBudget


class TestRunBudget(unittest.TestCase):
    def test_step_cap_stops_run(self) -> None:
        budget = RunBudget(max_steps=2, max_cost_usd=1.0, pricing_key="mock")
        budget.check_before_step()
        budget.record_step(tokens_in=100, tokens_out=20)
        budget.check_before_step()
        budget.record_step(tokens_in=100, tokens_out=20)
        with self.assertRaises(BudgetExceededError):
            budget.check_before_step()

    def test_cost_cap_stops_run(self) -> None:
        budget = RunBudget(max_steps=10, max_cost_usd=0.001, pricing_key="paid:default")
        budget.record_step(tokens_in=5000, tokens_out=5000)
        with self.assertRaises(BudgetExceededError):
            budget.check_before_step()


if __name__ == "__main__":
    unittest.main()
