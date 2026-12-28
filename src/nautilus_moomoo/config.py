"""Non-secret settings for the minimal local backtest."""

from __future__ import annotations

from dataclasses import dataclass
from decimal import Decimal
from pathlib import Path

from nautilus_moomoo.data import DEFAULT_BAR_COUNT, DEFAULT_SEED


@dataclass(frozen=True, slots=True)
class BacktestSettings:
    """Settings used by the synthetic-data smoke backtest."""

    catalog_path: Path = Path("catalog") / "synthetic"
    artifacts_path: Path = Path("artifacts") / "synthetic-backtest"
    instrument_id: str = "SYNTH.XNAS"
    bar_count: int = DEFAULT_BAR_COUNT
    seed: int = DEFAULT_SEED
    trade_size: Decimal = Decimal("100")
    starting_balance: str = "100000 USD"

    def validate(self) -> None:
        if self.bar_count < 2:
            raise ValueError("bar_count must be at least 2")
        if self.trade_size <= Decimal("0"):
            raise ValueError("trade_size must be positive")
