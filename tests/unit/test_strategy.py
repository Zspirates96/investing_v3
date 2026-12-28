from __future__ import annotations

import pytest

from nautilus_moomoo.strategies.ema_cross import EMACross, EMACrossConfig, ema_cross_signal


def make_config(**overrides: object) -> EMACrossConfig:
    values: dict[str, object] = {
        "instrument_id": "SYNTH.XNAS",
        "bar_type": "SYNTH.XNAS-1-MINUTE-LAST-EXTERNAL",
        "trade_size": "100",
    }
    values.update(overrides)
    return EMACrossConfig(**values)


@pytest.mark.parametrize(
    ("fast_above", "previous_fast_above", "expected"),
    [
        (True, None, "HOLD"),
        (True, True, "HOLD"),
        (False, False, "HOLD"),
        (True, False, "BUY"),
        (False, True, "SELL"),
    ],
)
def test_ema_cross_signal_transitions(
    fast_above: bool,
    previous_fast_above: bool | None,
    expected: str,
) -> None:
    assert ema_cross_signal(fast_above, previous_fast_above) == expected


def test_config_parses_importable_string_values() -> None:
    config = make_config(strategy_id="SYNTH-EMA-001")
    strategy = EMACross(config)

    assert config.instrument_id == "SYNTH.XNAS"
    assert config.bar_type == "SYNTH.XNAS-1-MINUTE-LAST-EXTERNAL"
    assert config.trade_size == "100"
    assert config.strategy_id == "SYNTH-EMA-001"
    assert strategy.bars_processed == 0


def test_config_rejects_equal_ema_periods() -> None:
    with pytest.raises(ValueError, match="smaller than slow_period"):
        make_config(fast_period=20, slow_period=20)
