"""Unit tests for the safe AST calculator tool."""

import unittest

from src.tools import safe_calculate


class TestSafeCalculator(unittest.TestCase):
    def test_basic_arithmetic(self) -> None:
        self.assertEqual(safe_calculate("2400 * 1.08")["result"], 2592.0)

    def test_nested_parentheses(self) -> None:
        res = safe_calculate("(149.99 * 7) + ((149.99 * 7) * 0.0825) - 25.00")
        self.assertEqual(res["result"], 1111.5492)

    def test_rejects_code_injection(self) -> None:
        res = safe_calculate("__import__('os').system('echo hi')")
        self.assertIn("error", res)

    def test_rejects_large_exponent(self) -> None:
        res = safe_calculate("2 ** 100")
        self.assertIn("error", res)


if __name__ == "__main__":
    unittest.main()
