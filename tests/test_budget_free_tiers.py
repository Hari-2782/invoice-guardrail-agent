"""Free-tier pricing tests for RunBudget."""

import unittest

from src.budget import RunBudget


class TestFreeTierPricing(unittest.TestCase):
    def test_free_providers_cost_zero(self) -> None:
        for key in ("mock", "ollama", "openrouter:free", "groq:free", "gemini:free"):
            budget = RunBudget(pricing_key=key)
            budget.record_step(tokens_in=100_000, tokens_out=50_000)
            self.assertEqual(budget.cost_usd, 0.0, f"Expected $0 for {key}")


if __name__ == "__main__":
    unittest.main()
