"""Edge-case unit tests for safe_calculate."""

import unittest

from src.tools import safe_calculate


class TestCalcEdgeCases(unittest.TestCase):
    def test_division_by_zero(self) -> None:
        self.assertIn("error", safe_calculate("100 / 0"))

    def test_invalid_syntax(self) -> None:
        self.assertIn("error", safe_calculate("10 + * 5"))

    def test_empty_expression(self) -> None:
        self.assertIn("error", safe_calculate("   "))

    def test_over_length_expression(self) -> None:
        self.assertIn("error", safe_calculate("1+" * 70 + "1"))


if __name__ == "__main__":
    unittest.main()
