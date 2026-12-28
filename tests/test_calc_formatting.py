"""Formatting and operator unit tests for safe_calculate."""

import unittest

from src.tools import safe_calculate


class TestCalcFormatting(unittest.TestCase):
    def test_unary_minus(self) -> None:
        self.assertEqual(safe_calculate("-25 + 100")["result"], 75.0)

    def test_modulo(self) -> None:
        self.assertEqual(safe_calculate("17 % 5")["result"], 2.0)

    def test_extra_whitespace(self) -> None:
        self.assertEqual(safe_calculate("  10.5   *   2  ")["result"], 21.0)


if __name__ == "__main__":
    unittest.main()
