"""Validation tests for confirmed send_vendor_email execution."""

import unittest

from src.tools import ToolRunner


class TestVendorEmailValidation(unittest.TestCase):
    def test_missing_subject_rejected_even_when_confirmed(self) -> None:
        runner = ToolRunner(confirm_callback=lambda _t, _a: True)
        res = runner.execute(
            "send_vendor_email",
            {"vendor_id": "V-001", "subject": "", "body": "Please clarify"},
        ).result
        self.assertIn("error", res)

    def test_confirmed_email_queued(self) -> None:
        runner = ToolRunner(confirm_callback=lambda _t, _a: True)
        out = runner.execute(
            "send_vendor_email",
            {"vendor_id": "V-003", "subject": "Dispute", "body": "Tax variance"},
        )
        self.assertEqual(out.decision, "ALLOWED")
        self.assertEqual(len(runner.sent_emails), 1)


if __name__ == "__main__":
    unittest.main()
