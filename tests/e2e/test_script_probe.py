"""Probes that boot the real CLI entry point the way a user does.

The default unit suite only calls ``run_backtest`` in-process. These probes
run ``scripts/run_backtest.py`` as a subprocess so the documented acceptance
command, its exit code, stdout summary, and on-disk artifacts are verified.
They are fully offline: synthetic data only, no ports, no external services.
"""

from __future__ import annotations

import re
import subprocess
import sys
from pathlib import Path

import pytest

pytestmark = pytest.mark.extended

PROJECT_ROOT = Path(__file__).resolve().parents[2]
SCRIPT_PATH = PROJECT_ROOT / "scripts" / "run_backtest.py"
SUMMARY_PATTERN = re.compile(r"Backtest complete: (\d+) events, (\d+) orders")


def run_script(cwd: Path) -> subprocess.CompletedProcess[str]:
    """Run the backtest script exactly as documented, from the given cwd."""

    return subprocess.run(
        [sys.executable, str(SCRIPT_PATH)],
        cwd=cwd,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        timeout=300,
        check=False,
    )


def parse_summary(stdout: str) -> tuple[int, int]:
    match = SUMMARY_PATTERN.search(stdout)
    assert match is not None, f"missing run summary in stdout: {stdout!r}"
    return int(match.group(1)), int(match.group(2))


def test_script_runs_and_writes_artifacts(tmp_path: Path) -> None:
    completed = run_script(tmp_path)

    assert completed.returncode == 0, completed.stderr
    events, orders = parse_summary(completed.stdout)
    assert events > 0
    # The strategy must actually trade, not merely replay data through the engine.
    assert orders > 0

    catalog_bars = tmp_path / "catalog" / "synthetic" / "data" / "bars"
    tearsheet = tmp_path / "artifacts" / "synthetic-backtest" / "tearsheet.html"
    assert list(catalog_bars.rglob("*.parquet")), "no bar parquet files written"
    assert tearsheet.is_file()
    assert tearsheet.stat().st_size > 0


def test_script_runs_are_deterministic(tmp_path: Path) -> None:
    # The second run also exercises the catalog-replacement branch: the script
    # must replace the catalog left by the first run instead of appending to it.
    first = run_script(tmp_path)
    second = run_script(tmp_path)

    assert first.returncode == 0, first.stderr
    assert second.returncode == 0, second.stderr
    assert parse_summary(first.stdout) == parse_summary(second.stdout)
