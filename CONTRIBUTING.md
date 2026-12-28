# Contributing

1. Branch from the latest `main` using `feat/`, `test/`, `docs/`, or `ci/` prefixes.
2. Run verification before opening a Pull Request:
   ```bash
   python -m unittest discover -s tests -v
   python eval/run_suite.py
   ```
3. Include `Co-authored-by:` trailers when pairing on a PR:
   ```text
   Co-authored-by: Name <email@example.com>
   ```
