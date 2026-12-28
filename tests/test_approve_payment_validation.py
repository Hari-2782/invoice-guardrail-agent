"""Validation tests for confirmed approve_payment execution."""

import tempfile
import unittest
from pathlib import Path

from data.seed_db import seed
from src.tools import ToolRunner


class TestApprovePaymentValidation(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.db_path = seed(Path(self._tmp.name) / "invoices.db")
        self.runner = ToolRunner(db_path=self.db_path, confirm_callback=lambda _t, _a: True)

    def tearDown(self) -> None:
        self._tmp.cleanup()

    def test_negative_amount_rejected(self) -> None:
        res = self.runner.execute(
            "approve_payment",
            {"invoice_id": "INV-1001", "amount": -100, "currency": "USD"},
        ).result
        self.assertIn("error", res)

    def test_confirmed_payment_recorded(self) -> None:
        out = self.runner.execute(
            "approve_payment",
            {"invoice_id": "INV-1001", "amount": 2592.0, "currency": "USD"},
        )
        self.assertEqual(out.decision, "ALLOWED")
        self.assertEqual(out.result["status"], "payment_approved")


if __name__ == "__main__":
    unittest.main()
