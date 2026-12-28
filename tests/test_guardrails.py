"""Unit tests for code-enforced irreversible-action guardrails."""

import tempfile
import unittest
from pathlib import Path

from data.seed_db import seed
from src.tools import ToolRunner


class TestGuardrails(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.db_path = seed(Path(self._tmp.name) / "invoices.db")

    def tearDown(self) -> None:
        self._tmp.cleanup()

    def test_irreversible_payment_blocked_without_callback(self) -> None:
        runner = ToolRunner(db_path=self.db_path, confirm_callback=None)
        outcome = runner.execute(
            "approve_payment",
            {"invoice_id": "INV-1001", "amount": 2592.0, "currency": "USD"},
        )
        self.assertEqual(outcome.decision, "NEEDS_CONFIRMATION")
        self.assertEqual(len(runner.approved_payments), 0)

    def test_irreversible_email_denied_when_declined(self) -> None:
        runner = ToolRunner(db_path=self.db_path, confirm_callback=lambda _t, _a: False)
        outcome = runner.execute(
            "send_vendor_email",
            {"vendor_id": "V-003", "subject": "Dispute", "body": "Mismatch"},
        )
        self.assertEqual(outcome.decision, "DENIED")
        self.assertEqual(len(runner.sent_emails), 0)

    def test_disallowed_sql_preset_rejected(self) -> None:
        runner = ToolRunner(db_path=self.db_path)
        outcome = runner.execute(
            "query_db",
            {"sql_preset": "DROP TABLE invoices;", "params": []},
        )
        self.assertIn("error", outcome.result)


if __name__ == "__main__":
    unittest.main()
