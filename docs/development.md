# Development

## Environment

Use Python 3.13 with uv:

```powershell
uv python install 3.13
uv sync --locked --extra moomoo --group dev
```

The repository pins NautilusTrader to an exact 2.x pre-release. Do not change it to a floating range. Verify the installed engine with:

```powershell
uv run python -c "import nautilus_trader; print(nautilus_trader.__version__)"
```

The output must start with `2.`.

## Quality checks

Run all standard checks from the repository root:

```powershell
uv run ruff check .
uv run ruff format --check .
uv run pytest
```

`pytest` is configured to exclude tests marked `live` or `external`. Add explicit opt-in documentation if either category is ever used.

## Local output

- `.venv/` contains the uv environment.
- `catalog/` contains generated Parquet data catalogs.
- `artifacts/` contains generated backtest reports and visualizations.

These directories are ignored by git and can be deleted between experiments.

## Troubleshooting

### Import errors or missing API symbols

Confirm that the active environment was synchronized with the lockfile and that `nautilus_trader.__version__` starts with `2.`. NautilusTrader 1.x and 2.x APIs are not interchangeable.

### No compatible wheel

Use a supported 64-bit platform and Python 3.13–3.15. Python 3.13 is the project's declared development version.

### Backtest data issues

The first backtest creates deterministic synthetic bars locally. It should not require moomoo credentials, sample-data downloads, market entitlements, or network access. Delete `catalog/` and `artifacts/`, then rerun the backtest if a previous partial output is suspected.

### Optional moomoo packages

The `moomoo` extra is dependency preparation only. It contains generic direct HTTP, WebSocket, validation, and cryptography packages; it does not make this repository connect to moomoo. See `docs/moomoo-openapi.md`.