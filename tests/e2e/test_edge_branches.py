"""Covers small untested validation branches on surfaces changed by this branch."""

from __future__ import annotations

from dataclasses import replace
from pathlib import Path

import pytest

from nautilus_moomoo.config import BacktestSettings
from nautilus_moomoo.data import (
    generate_synthetic_bars,
    validate_synthetic_bars,
    write_synthetic_catalog,
)
from nautilus_moomoo.strategies.ema_cross import EMACrossConfig

pytestmark = pytest.mark.extended


@pytest.mark.parametrize("interval_ns", [0, -1])
def test_generator_rejects_non_positive_interval(interval_ns: int) -> None:
    with pytest.raises(ValueError, match="interval_ns must be positive"):
        generate_synthetic_bars(bar_count=5, interval_ns=interval_ns)


def test_validate_rejects_non_ascending_timestamps() -> None:
    bars = generate_synthetic_bars(bar_count=3, seed=3)
    broken = [bars[0], replace(bars[1], ts_event_ns=bars[0].ts_event_ns), bars[2]]

    with pytest.raises(ValueError, match="strictly ascending"):
        validate_synthetic_bars(broken)


def test_validate_rejects_non_positive_volume() -> None:
    bars = generate_synthetic_bars(bar_count=3, seed=3)
    broken = [bars[0], replace(bars[1], volume=0), bars[2]]

    with pytest.raises(ValueError, match="volume must be positive"):
        validate_synthetic_bars(broken)


def test_write_catalog_rejects_empty_bars(tmp_path: Path) -> None:
    with pytest.raises(ValueError, match="must not be empty"):
        write_synthetic_catalog(
            catalog_path=tmp_path / "catalog",
            instrument_id="SYNTH.XNAS",
            bars=[],
        )


def test_settings_reject_small_bar_count() -> None:
    settings = BacktestSettings(bar_count=1)

    with pytest.raises(ValueError, match="bar_count"):
        settings.validate()


@pytest.mark.parametrize(
    ("fast_period", "slow_period"),
    [(0, 20), (10, 0), (-1, 20)],
)
def test_config_rejects_non_positive_ema_periods(
    fast_period: int,
    slow_period: int,
) -> None:
    with pytest.raises(ValueError, match="must be positive"):
        EMACrossConfig(
            instrument_id="SYNTH.XNAS",
            bar_type="SYNTH.XNAS-1-MINUTE-LAST-EXTERNAL",
            trade_size="100",
            fast_period=fast_period,
            slow_period=slow_period,
        )
