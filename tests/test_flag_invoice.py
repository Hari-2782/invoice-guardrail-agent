"""Persistence tests for reversible flag_invoice tool."""

import tempfile
import unittest
from pathlib import Path

from data.seed_db import seed
from src.tools import ToolRunner


class TestFlagInvoice(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.db_path = seed(Path(self._tmp.name) / "invoices.db")
        self.runner = ToolRunner(db_path=self.db_path)

    def tearDown(self) -> None:
        self._tmp.cleanup()

    def test_flag_updates_status(self) -> None:
        out = self.runner.execute("flag_invoice", {"invoice_id": "INV-1003", "reason": "Tax mismatch"})
        self.assertEqual(out.decision, "ALLOWED")
        row = self.runner.execute("query_db", {"sql_preset": "get_invoice", "params": ["INV-1003"]}).result["rows"][0]
        self.assertEqual(row["status"], "NEEDS_REVIEW")
        self.assertEqual(row["flag_reason"], "Tax mismatch")

    def test_unknown_invoice_returns_error(self) -> None:
        res = self.runner.execute("flag_invoice", {"invoice_id": "INV-9999", "reason": "Test"}).result
        self.assertIn("error", res)


if __name__ == "__main__":
    unittest.main()
