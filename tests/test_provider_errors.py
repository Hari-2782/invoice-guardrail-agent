"""Error-handling tests for src/providers.py."""

import os
import unittest

from src.providers import call_model


class TestProviderErrors(unittest.TestCase):
    def test_unknown_provider_raises(self) -> None:
        with self.assertRaises(ValueError):
            call_model("nonexistent", None, [{"role": "user", "content": "hi"}])

    def test_missing_openrouter_key_raises(self) -> None:
        old = os.environ.pop("OPENROUTER_API_KEY", None)
        try:
            with self.assertRaises(RuntimeError):
                call_model("openrouter", None, [{"role": "user", "content": "hi"}])
        finally:
            if old is not None:
                os.environ["OPENROUTER_API_KEY"] = old


if __name__ == "__main__":
    unittest.main()
