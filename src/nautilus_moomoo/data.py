"""Deterministic synthetic market data for the local backtest smoke test."""

from __future__ import annotations

import random
from collections.abc import Sequence
from dataclasses import dataclass
from datetime import UTC, datetime
from decimal import ROUND_HALF_UP, Decimal
from pathlib import Path

from nautilus_trader.core.datetime import dt_to_unix_nanos
from nautilus_trader.model import (
    Bar,
    BarType,
    Currency,
    Equity,
    InstrumentId,
    Price,
    Quantity,
    Symbol,
)
from nautilus_trader.persistence import ParquetDataCatalog

BAR_INTERVAL_NS = 60 * 1_000_000_000
DEFAULT_BAR_COUNT = 240
DEFAULT_SEED = 42
_PRICE_STEP = Decimal("0.01")
_START_NS = dt_to_unix_nanos(datetime(2025, 1, 2, tzinfo=UTC))


@dataclass(frozen=True, slots=True)
class SyntheticBar:
    """One completed OHLCV bar with prices represented exactly as decimals."""

    ts_event_ns: int
    open: Decimal
    high: Decimal
    low: Decimal
    close: Decimal
    volume: int


def generate_synthetic_bars(
    *,
    bar_count: int = DEFAULT_BAR_COUNT,
    seed: int = DEFAULT_SEED,
    interval_ns: int = BAR_INTERVAL_NS,
) -> list[SyntheticBar]:
    """Generate a deterministic, strictly ordered series of synthetic bars.

    The generator intentionally uses a local random number generator rather than
    network data. This keeps the minimum setup reproducible and independent of
    moomoo entitlements or quota.
    """

    if bar_count < 2:
        raise ValueError("bar_count must be at least 2")
    if interval_ns <= 0:
        raise ValueError("interval_ns must be positive")

    rng = random.Random(seed)
    previous_close = Decimal("100.00")
    bars: list[SyntheticBar] = []

    for index in range(bar_count):
        opening = previous_close
        return_rate = Decimal(str(rng.gauss(0.0001, 0.002)))
        closing = _round_price(opening * (Decimal(1) + return_rate))
        upward_wick = _round_price(abs(Decimal(str(rng.gauss(0, 0.0008)))))
        downward_wick = _round_price(abs(Decimal(str(rng.gauss(0, 0.0008)))))
        high = _round_price(max(opening, closing) + upward_wick)
        low = _round_price(min(opening, closing) - downward_wick)
        volume = 1_000 + rng.randrange(0, 900)

        bars.append(
            SyntheticBar(
                ts_event_ns=_START_NS + index * interval_ns,
                open=opening,
                high=high,
                low=low,
                close=closing,
                volume=volume,
            ),
        )
        previous_close = closing

    return bars


def validate_synthetic_bars(bars: list[SyntheticBar]) -> None:
    """Validate ordering, OHLC relationships, and synthetic volume rules."""

    previous_timestamp: int | None = None
    for index, bar in enumerate(bars):
        if bar.high < bar.low:
            raise ValueError(f"bar {index} has high below low")
        if bar.open > bar.high or bar.open < bar.low:
            raise ValueError(f"bar {index} open is outside its high/low range")
        if bar.close > bar.high or bar.close < bar.low:
            raise ValueError(f"bar {index} close is outside its high/low range")
        if bar.volume <= 0:
            raise ValueError(f"bar {index} volume must be positive")
        if previous_timestamp is not None and bar.ts_event_ns <= previous_timestamp:
            raise ValueError(f"bar {index} timestamps are not strictly ascending")
        previous_timestamp = bar.ts_event_ns


def create_synthetic_instrument(
    instrument_id: str,
    *,
    currency: str = "USD",
    ts_event_ns: int = _START_NS,
) -> Equity:
    """Create the small synthetic equity used by the local smoke backtest."""

    return Equity(
        instrument_id=InstrumentId.from_str(instrument_id),
        raw_symbol=Symbol(instrument_id.split(".", maxsplit=1)[0]),
        currency=Currency.from_str(currency),
        price_precision=2,
        price_increment=Price.from_str("0.01"),
        lot_size=Quantity.from_int(1),
        ts_event=ts_event_ns,
        ts_init=ts_event_ns,
    )


def create_bar_type(instrument_id: str) -> BarType:
    """Return the one-minute external last-price bar type for synthetic data."""

    return BarType.from_str(f"{instrument_id}-1-MINUTE-LAST-EXTERNAL")


def create_nautilus_bars(
    bars: Sequence[SyntheticBar],
    *,
    instrument_id: str,
    interval_ns: int = BAR_INTERVAL_NS,
) -> list[Bar]:
    """Convert validated synthetic bars into NautilusTrader ``Bar`` objects.

    ``ts_event`` is the bar opening time while ``ts_init`` is the bar closing
    time, which is the convention used for external time-bar execution.
    """

    bar_type = create_bar_type(instrument_id)
    return [
        Bar(
            bar_type=bar_type,
            open=Price.from_decimal(bar.open),
            high=Price.from_decimal(bar.high),
            low=Price.from_decimal(bar.low),
            close=Price.from_decimal(bar.close),
            volume=Quantity.from_int(bar.volume),
            ts_event=bar.ts_event_ns,
            ts_init=bar.ts_event_ns + interval_ns,
        )
        for bar in bars
    ]


def write_synthetic_catalog(
    *,
    catalog_path: Path,
    instrument_id: str,
    bars: Sequence[SyntheticBar],
    interval_ns: int = BAR_INTERVAL_NS,
) -> tuple[list[str], str]:
    """Write the synthetic instrument and bars to a local Parquet catalog."""

    if not bars:
        raise ValueError("bars must not be empty")
    validate_synthetic_bars(list(bars))
    catalog_path.mkdir(parents=True, exist_ok=True)
    catalog = ParquetDataCatalog(str(catalog_path))
    instrument = create_synthetic_instrument(
        instrument_id,
        ts_event_ns=bars[0].ts_event_ns,
    )
    instrument_paths = catalog.write_instruments([instrument])
    bar_path = catalog.write_bars(
        create_nautilus_bars(
            bars,
            instrument_id=instrument_id,
            interval_ns=interval_ns,
        ),
    )
    return instrument_paths, bar_path


def _round_price(value: Decimal) -> Decimal:
    return value.quantize(_PRICE_STEP, rounding=ROUND_HALF_UP)
