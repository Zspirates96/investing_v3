# Coding-agent instructions

## Environment and commands

- Use uv for all Python environment and command operations.
- Python must satisfy `>=3.13,<3.16`; `.python-version` selects 3.13.
- Preserve the exact NautilusTrader pin and committed `uv.lock`; do not introduce floating NautilusTrader ranges.
- Install and verify with:
  - `uv lock`
  - `uv sync --locked --extra moomoo --group dev`
  - `uv run ruff check .`
  - `uv run ruff format --check .`
  - `uv run pytest`
  - `uv run python scripts/run_backtest.py`

## Implementation rules

- Keep generated catalog, report, cache, and credential files untracked.
- Never put credentials, tokens, private keys, or account data in source, tests, documentation, or logs.
- Maintain the existing unit-test convention and exclude live-server and real-external-system tests from the standard test run.

## Change safety

- Inspect existing work before replacing it.
- Run the relevant tests after each meaningful change and fix failures before committing.
- Commit and push only the issue branch, never push `master`.