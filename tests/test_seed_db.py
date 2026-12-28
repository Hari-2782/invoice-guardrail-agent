"""Integrity tests for data/seed_db.py."""

import sqlite3
import tempfile
import unittest
from pathlib import Path

from data.seed_db import seed


class TestSeedDb(unittest.TestCase):
    def test_seed_contains_core_tables_and_fixtures(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            db = seed(Path(tmp) / "invoices.db")
            conn = sqlite3.connect(db)
            try:
                vendors = conn.execute("SELECT COUNT(*) FROM vendors").fetchone()[0]
                invoices = conn.execute("SELECT COUNT(*) FROM invoices").fetchone()[0]
                missing_po = conn.execute("SELECT COUNT(*) FROM invoices WHERE po_id IS NULL").fetchone()[0]
            finally:
                conn.close()
            self.assertEqual(vendors, 10)
            self.assertGreaterEqual(invoices, 14)
            self.assertGreaterEqual(missing_po, 1)


if __name__ == "__main__":
    unittest.main()
