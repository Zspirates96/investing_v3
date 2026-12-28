"""Run the minimal synthetic-data NautilusTrader backtest."""

from __future__ import annotations

import shutil
from decimal import Decimal

from nautilus_trader.analysis import create_tearsheet
from nautilus_trader.backtest import BacktestNode, BacktestResult
from nautilus_trader.common import LogLevel
from nautilus_trader.config import (
    BacktestDataConfig,
    BacktestEngineConfig,
    BacktestRunConfig,
    BacktestVenueConfig,
    DataCatalogConfig,
    ImportableStrategyConfig,
    LoggerConfig,
)
from nautilus_trader.execution import MakerTakerFeeModel
from nautilus_trader.model import (
    AccountType,
    BookType,
    Currency,
    InstrumentId,
    NautilusDataType,
    OmsType,
)

from nautilus_moomoo.config import BacktestSettings
from nautilus_moomoo.data import (
    BAR_INTERVAL_NS,
    generate_synthetic_bars,
    validate_synthetic_bars,
    write_synthetic_catalog,
)


def run_backtest(settings: BacktestSettings | None = None) -> list[BacktestResult]:
    """Create the local catalog, run the simulated venue, and write a tearsheet."""

    settings = settings or BacktestSettings()
    settings.validate()

    bars = generate_synthetic_bars(
        bar_count=settings.bar_count,
        seed=settings.seed,
    )
    validate_synthetic_bars(bars)

    # The catalog is generated local output. Replacing it keeps repeated smoke
    # runs deterministic instead of appending overlapping records to old data.
    if settings.catalog_path.exists():
        shutil.rmtree(settings.catalog_path)
    write_synthetic_catalog(
        catalog_path=settings.catalog_path,
        instrument_id=settings.instrument_id,
        bars=bars,
        interval_ns=BAR_INTERVAL_NS,
    )

    bar_type_str = f"{settings.instrument_id}-1-MINUTE-LAST-EXTERNAL"
    venue = BacktestVenueConfig(
        name="XNAS",
        oms_type=OmsType.NETTING,
        account_type=AccountType.CASH,
        starting_balances=[settings.starting_balance],
        book_type=BookType.L1_MBP,
        bar_execution=True,
        base_currency=Currency.from_str("USD"),
        fee_model=MakerTakerFeeModel(
            maker_rate=Decimal("0"),
            taker_rate=Decimal("0.0005"),
        ),
    )
    data = BacktestDataConfig(
        data_type=NautilusDataType.Bar,
        catalog=DataCatalogConfig(path=str(settings.catalog_path)),
        instrument_id=InstrumentId.from_str(settings.instrument_id),
        bar_types=[bar_type_str],
        start_time=bars[0].ts_event_ns,
        end_time=bars[-1].ts_event_ns + BAR_INTERVAL_NS,
    )
    run_config = BacktestRunConfig(
        id="synthetic-ema-cross",
        venues=[venue],
        data=[data],
        engine=BacktestEngineConfig(
            logging=LoggerConfig(stdout_level=LogLevel.ERROR),
        ),
        raise_exception=True,
        dispose_on_completion=False,
    )

    node = BacktestNode(configs=[run_config])
    try:
        node.build()
        node.add_strategy_from_config(
            run_config.id,
            ImportableStrategyConfig(
                strategy_path="nautilus_moomoo.strategies.ema_cross:EMACross",
                config_path="nautilus_moomoo.strategies.ema_cross:EMACrossConfig",
                config={
                    "strategy_id": "SYNTH-EMA-001",
                    "order_id_tag": "SYNTH",
                    "instrument_id": settings.instrument_id,
                    "bar_type": bar_type_str,
                    "trade_size": str(settings.trade_size),
                    "fast_period": 10,
                    "slow_period": 20,
                },
            ),
        )
        results = node.run()
        if not results:
            raise RuntimeError("BacktestNode returned no results")

        settings.artifacts_path.mkdir(parents=True, exist_ok=True)
        tearsheet_path = settings.artifacts_path / "tearsheet.html"
        create_tearsheet(
            results[0],
            output_path=str(tearsheet_path),
            title="Nautilus Moomoo Synthetic EMA Cross",
            node=node,
            run_config_id=run_config.id,
        )
        return results
    finally:
        node.dispose()


def main() -> None:
    settings = BacktestSettings()
    results = run_backtest(settings)
    result = results[0]
    tearsheet_path = settings.artifacts_path / "tearsheet.html"

    print(f"Backtest complete: {result.total_events} events, {result.total_orders} orders")
    print(f"Catalog: {settings.catalog_path}")
    print(f"Tearsheet: {tearsheet_path}")


if __name__ == "__main__":
    main()
