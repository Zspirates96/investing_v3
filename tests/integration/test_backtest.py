from __future__ import annotations

from pathlib import Path

from scripts.run_backtest import run_backtest

from nautilus_moomoo.config import BacktestSettings


def test_synthetic_backtest_completes_and_writes_tearsheet(tmp_path: Path) -> None:
    settings = BacktestSettings(
        catalog_path=tmp_path / "catalog",
        artifacts_path=tmp_path / "artifacts",
        bar_count=80,
        seed=17,
    )

    results = run_backtest(settings)

    assert len(results) == 1
    result = results[0]
    assert result.run_config_id == "synthetic-ema-cross"
    assert result.run_finished is not None
    assert result.iterations >= settings.bar_count

    tearsheet_path = settings.artifacts_path / "tearsheet.html"
    assert tearsheet_path.is_file()
    assert tearsheet_path.stat().st_size > 0
