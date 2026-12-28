# Nautilus Moomoo

A minimal, reproducible NautilusTrader project prepared for a future moomoo OpenAPI integration.

The current milestone is intentionally small: it installs and pins NautilusTrader 2.x, creates a local synthetic market-data catalog, runs a simple EMA crossover strategy through `BacktestNode`, and writes an HTML tearsheet. It does not connect to moomoo, download market data, require credentials, or support live trading.

## Current scope

- Python 3.13 project managed by uv
- Exact NautilusTrader `2.0.0rc12` pin with a locked dependency set
- Synthetic deterministic OHLCV data written to `ParquetDataCatalog`
- A small custom long-only EMA crossover strategy
- A simulated cash-account venue with explicit fees
- Plotly HTML tearsheet output through the NautilusTrader visualization extra
- Unit and local integration smoke tests
- Generic direct-client dependencies prepared for future moomoo OpenAPI work

## Requirements

- [uv](https://docs.astral.sh/uv/)
- Python 3.13–3.15; the repository selects Python 3.13 through `.python-version`
- A supported 64-bit operating system for NautilusTrader wheels

## Setup

From the repository root:

```powershell
uv python install 3.13
uv sync --locked --extra moomoo --group dev
```

Verify the pinned engine:

```powershell
uv run python -c "import nautilus_trader; print(nautilus_trader.__version__)"
```

The output should begin with `2.`. NautilusTrader 1.x and 2.x APIs are not interchangeable.

## Run the minimal backtest

```powershell
uv run python scripts/run_backtest.py
```

The script will:

1. Generate 240 deterministic one-minute synthetic OHLCV bars.
2. Validate open/high/low/close and timestamp ordering.
3. Replace the generated catalog under `catalog/synthetic/`.
4. Write a synthetic equity instrument and external last-price bars to the Parquet catalog.
5. Run a simulated `XNAS` venue with netting, a cash account, L1 book handling, bar execution, and a 0.05% taker fee.
6. Register the custom `EMACross` strategy through NautilusTrader's importable strategy configuration.
7. Write `artifacts/synthetic-backtest/tearsheet.html`.
8. Print a short run summary.

The generated `catalog/` and `artifacts/` directories are local, ignored output. They are not needed in version control.

## Quality checks

```powershell
uv run ruff check .
uv run ruff format --check .
uv run pytest
```

The standard pytest run excludes tests marked `live` or `external`. The included integration smoke test uses temporary local data and a simulated venue; it does not contact moomoo or another external service.

## Project layout

```text
.
├── .github/workflows/
│   └── ci.yml
├── docs/
│   ├── development.md
│   └── moomoo-openapi.md
├── scripts/
│   └── run_backtest.py
├── src/nautilus_moomoo/
│   ├── config.py
│   ├── data.py
│   └── strategies/
│       └── ema_cross.py
├── tests/
│   ├── integration/
│   └── unit/
├── AGENTS.md
├── pyproject.toml
└── uv.lock
```

## Moomoo dependency boundary

This repository does not implement a moomoo integration yet. The optional `moomoo` extra currently contains only generic building blocks for a future direct OpenAPI adapter:

- `httpx` for REST
- `websockets` for quote and trade streams
- `pydantic` for models
- `cryptography` for authentication and security work

The `moomoo-api` PyPI package is intentionally excluded because it is associated with the legacy OpenD/Protobuf gateway rather than moomoo's current cloud REST/WebSocket OpenAPI. See [docs/moomoo-openapi.md](docs/moomoo-openapi.md) for the planned boundary.

## Non-goals

- No moomoo authentication, market data, accounts, orders, or reconciliation
- No OpenD or `moomoo-api` dependency
- No live trading or real-capital execution path
- No migration of legacy broker, ticker, or trading-book architecture

Development troubleshooting is in [docs/development.md](docs/development.md), and coding-agent rules are in [AGENTS.md](AGENTS.md).