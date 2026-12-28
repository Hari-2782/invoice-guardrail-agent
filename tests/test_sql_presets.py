"""Parameter validation tests for query_db SQL presets."""

import tempfile
import unittest
from pathlib import Path

from data.seed_db import seed
from src.tools import ToolRunner


class TestSqlPresets(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.db_path = seed(Path(self._tmp.name) / "invoices.db")
        self.runner = ToolRunner(db_path=self.db_path)

    def tearDown(self) -> None:
        self._tmp.cleanup()

    def test_wrong_param_count_rejected(self) -> None:
        res = self.runner.execute("query_db", {"sql_preset": "get_invoice", "params": []}).result
        self.assertIn("error", res)

    def test_pending_preset_returns_rows(self) -> None:
        res = self.runner.execute("query_db", {"sql_preset": "list_pending_invoices", "params": []}).result
        self.assertGreater(res["row_count"], 0)


if __name__ == "__main__":
    unittest.main()
