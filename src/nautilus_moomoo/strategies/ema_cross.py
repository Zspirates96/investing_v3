"""A small long-only EMA crossover strategy for the local smoke backtest."""

from __future__ import annotations

from nautilus_trader.config import StrategyConfig
from nautilus_trader.indicators import ExponentialMovingAverage
from nautilus_trader.model import Bar, BarType, InstrumentId, OrderSide, Quantity
from nautilus_trader.trading import Strategy


def ema_cross_signal(
    fast_above: bool,
    previous_fast_above: bool | None,
) -> str:
    """Return a trade signal only when the EMA relationship changes."""

    if previous_fast_above is None:
        return "HOLD"
    if fast_above and not previous_fast_above:
        return "BUY"
    if not fast_above and previous_fast_above:
        return "SELL"
    return "HOLD"


class EMACrossConfig(StrategyConfig):
    """Configuration for :class:`EMACross`."""

    def __new__(
        cls,
        *args: object,
        strategy_id: str | None = None,
        **kwargs: object,
    ) -> EMACrossConfig:
        # The Rust-backed base validates its own initialization in ``__new__``.
        # Capture an optional string strategy ID before the base call so this
        # configuration remains usable through ``ImportableStrategyConfig``.
        instance = super().__new__(cls, *args, **kwargs)
        instance._strategy_id_override = strategy_id
        return instance

    def __init__(
        self,
        *,
        instrument_id: str,
        bar_type: str,
        trade_size: str,
        fast_period: int = 10,
        slow_period: int = 20,
        **_kwargs: object,
    ) -> None:
        super().__init__()

        if fast_period <= 0 or slow_period <= 0:
            raise ValueError("fast_period and slow_period must be positive")
        if fast_period >= slow_period:
            raise ValueError("fast_period must be smaller than slow_period")

        self.instrument_id = instrument_id
        self.bar_type = bar_type
        self.trade_size = trade_size
        self.fast_period = fast_period
        self.slow_period = slow_period

    @property
    def strategy_id(self) -> object:
        if self._strategy_id_override is not None:
            return self._strategy_id_override
        return super().strategy_id


class EMACross(Strategy):
    """Enter on a bullish EMA crossover and exit on a bearish crossover."""

    def __init__(self, config: EMACrossConfig) -> None:
        super().__init__(config)
        self._instrument_id = InstrumentId.from_str(config.instrument_id)
        self._bar_type = BarType.from_str(config.bar_type)
        self._trade_size = Quantity.from_str(config.trade_size)
        self.fast_ema = ExponentialMovingAverage(config.fast_period)
        self.slow_ema = ExponentialMovingAverage(config.slow_period)
        self.previous_fast_above: bool | None = None
        self.bars_processed = 0

    def on_start(self) -> None:
        self.register_indicator_for_bars(self._bar_type, self.fast_ema)
        self.register_indicator_for_bars(self._bar_type, self.slow_ema)
        self.subscribe_bars(self._bar_type)

    def on_bar(self, _bar: Bar) -> None:
        self.bars_processed += 1
        if not self.indicators_initialized():
            return

        fast_above = self.fast_ema.value >= self.slow_ema.value
        signal = ema_cross_signal(fast_above, self.previous_fast_above)
        self.previous_fast_above = fast_above

        if signal == "BUY" and self.portfolio.is_net_flat(self._instrument_id):
            self._submit_order(OrderSide.BUY)
        elif signal == "SELL" and self.portfolio.is_net_long(self._instrument_id):
            self.close_all_positions(self._instrument_id)

    def on_stop(self) -> None:
        self.close_all_positions(self._instrument_id)

    def _submit_order(self, order_side: OrderSide) -> None:
        instrument = self.cache.instrument(self._instrument_id)
        if instrument is None:
            self.log.warning(
                "Cannot submit order: instrument %s is not cached",
                self._instrument_id,
            )
            return

        order = self.order_factory.market(
            instrument_id=self._instrument_id,
            order_side=order_side,
            quantity=instrument.make_qty(self._trade_size),
            tags=["nautilus-moomoo", "ema-cross"],
        )
        self.submit_order(order)
