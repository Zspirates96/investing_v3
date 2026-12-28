"""In-process probes for ``run_backtest`` behaviours the suite does not cover."""

from __future__ import annotations

from pathlib import Path

import pytest
from nautilus_trader.persistence import ParquetDataCatalog
from scripts.run_backtest import run_backtest

from nautilus_moomoo.config import BacktestSettings

pytestmark = pytest.mark.extended

BAR_TYPE = "SYNTH.XNAS-1-MINUTE-LAST-EXTERNAL"


def make_settings(tmp_path: Path) -> BacktestSettings:
    return BacktestSettings(
        catalog_path=tmp_path / "catalog",
        artifacts_path=tmp_path / "artifacts",
    )


def test_rerun_replaces_catalog_without_duplicates(tmp_path: Path) -> None:
    settings = make_settings(tmp_path)

    first = run_backtest(settings)
    second = run_backtest(settings)

    assert len(first) == 1
    assert len(second) == 1
    # Same deterministic seed, so both runs must report the same outcome,
    # and the strategy must have traded in at least one of them.
    assert first[0].total_events == second[0].total_events
    assert first[0].total_orders == second[0].total_orders
    assert second[0].total_orders > 0

    catalog = ParquetDataCatalog(str(settings.catalog_path))
    stored_bars = catalog.query_bars(identifiers=[BAR_TYPE])
    assert len(stored_bars) == settings.bar_count


def test_run_backtest_rejects_invalid_settings_before_writing_catalog(
    tmp_path: Path,
) -> None:
    settings = make_settings(tmp_path)
    invalid = BacktestSettings(
        catalog_path=settings.catalog_path,
        artifacts_path=settings.artifacts_path,
        bar_count=1,
    )

    with pytest.raises(ValueError, match="bar_count"):
        run_backtest(invalid)

    assert not settings.catalog_path.exists()
