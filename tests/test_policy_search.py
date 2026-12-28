"""Unit tests for search_policy tool."""

import unittest

from src.tools import ToolRunner


class TestPolicySearch(unittest.TestCase):
    def test_empty_query_returns_error(self) -> None:
        runner = ToolRunner()
        res = runner.execute("search_policy", {"query": "   "}).result
        self.assertIn("error", res)

    def test_threshold_query_matches_policy(self) -> None:
        runner = ToolRunner()
        res = runner.execute("search_policy", {"query": "approval threshold 10000"}).result
        self.assertGreaterEqual(len(res["matches"]), 1)


if __name__ == "__main__":
    unittest.main()
