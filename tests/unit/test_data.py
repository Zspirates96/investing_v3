from __future__ import annotations

from dataclasses import replace
from decimal import Decimal
from pathlib import Path

import pytest
from nautilus_trader.persistence import ParquetDataCatalog

from nautilus_moomoo.config import BacktestSettings
from nautilus_moomoo.data import (
    BAR_INTERVAL_NS,
    create_nautilus_bars,
    generate_synthetic_bars,
    validate_synthetic_bars,
    write_synthetic_catalog,
)


def test_synthetic_bars_are_deterministic() -> None:
    first = generate_synthetic_bars(bar_count=20, seed=7)
    second = generate_synthetic_bars(bar_count=20, seed=7)

    assert first == second
    validate_synthetic_bars(first)


def test_different_seeds_produce_different_closes() -> None:
    first = generate_synthetic_bars(bar_count=20, seed=7)
    second = generate_synthetic_bars(bar_count=20, seed=8)

    assert [bar.close for bar in first] != [bar.close for bar in second]


def test_synthetic_bars_preserve_ohlcv_and_timestamp_invariants() -> None:
    bars = generate_synthetic_bars(bar_count=50, seed=11)

    validate_synthetic_bars(bars)
    assert all(bar.high >= max(bar.open, bar.close) for bar in bars)
    assert all(bar.low <= min(bar.open, bar.close) for bar in bars)
    assert all(bar.volume > 0 for bar in bars)
    assert all(bar.ts_event_ns > 0 for bar in bars)


@pytest.mark.parametrize("bar_count", [0, 1])
def test_synthetic_bar_generator_rejects_small_series(bar_count: int) -> None:
    with pytest.raises(ValueError, match="at least 2"):
        generate_synthetic_bars(bar_count=bar_count)


def test_validate_synthetic_bars_rejects_bad_high() -> None:
    bars = generate_synthetic_bars(bar_count=3, seed=3)
    invalid = replace(bars[1], high=bars[1].close - Decimal("0.01"))

    with pytest.raises(ValueError, match="close is outside"):
        validate_synthetic_bars([bars[0], invalid, bars[2]])


def test_settings_defaults_are_valid() -> None:
    settings = BacktestSettings()

    settings.validate()
    assert settings.bar_count >= 2
    assert settings.trade_size == Decimal("100")


def test_settings_reject_invalid_trade_size() -> None:
    settings = BacktestSettings(trade_size=Decimal("0"))

    with pytest.raises(ValueError, match="trade_size"):
        settings.validate()


def test_nautilus_bars_use_close_time_as_ts_init() -> None:
    bars = generate_synthetic_bars(bar_count=5, seed=5)

    nautilus_bars = create_nautilus_bars(bars, instrument_id="SYNTH.XNAS")

    assert len(nautilus_bars) == 5
    assert all(
        converted.ts_init == converted.ts_event + BAR_INTERVAL_NS for converted in nautilus_bars
    )
    assert nautilus_bars[0].open.as_decimal() == bars[0].open


def test_write_synthetic_catalog_round_trip(tmp_path: Path) -> None:
    catalog_path = tmp_path / "catalog"
    bars = generate_synthetic_bars(bar_count=5, seed=5)

    write_synthetic_catalog(
        catalog_path=catalog_path,
        instrument_id="SYNTH.XNAS",
        bars=bars,
    )

    catalog = ParquetDataCatalog(str(catalog_path))
    instruments = catalog.instruments(instrument_ids=["SYNTH.XNAS"])
    converted_bars = catalog.query_bars(
        identifiers=["SYNTH.XNAS-1-MINUTE-LAST-EXTERNAL"],
    )

    assert len(instruments) == 1
    assert len(converted_bars) == 5
