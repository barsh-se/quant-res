from __future__ import annotations

import pandas as pd

from .backtest import run
from .data import returns
from .portfolio import dollar_neutral
from .risk import volatility_scale
from .signals import momentum, residual_returns


def equity_factor(
    prices: pd.DataFrame,
    cost_bps: float = 8,
    borrow_bps: float = 30,
    lookback: int = 126,
    skip: int = 21,
) -> pd.DataFrame:
    r = returns(prices)
    w = dollar_neutral(momentum(prices, lookback=lookback, skip=skip))
    return run(r, w, cost_bps=cost_bps, borrow_bps=borrow_bps)


def statistical_arbitrage(
    prices: pd.DataFrame,
    cost_bps: float = 10,
    borrow_bps: float = 60,
    residual_window: int = 126,
    signal_window: int = 5,
) -> pd.DataFrame:
    r = returns(prices)
    market = r.mean(axis=1)
    residuals = residual_returns(r, market, window=residual_window)
    w = dollar_neutral(-residuals.rolling(signal_window).mean())
    return run(r, w, cost_bps=cost_bps, borrow_bps=borrow_bps)


def trend_volatility(
    prices: pd.DataFrame,
    cost_bps: float = 4,
    target_volatility: float = 0.10,
    trend_window: int = 126,
) -> pd.DataFrame:
    r = returns(prices)
    trend = r.rolling(trend_window).mean().apply(lambda x: x.gt(0).astype(float) * 2 - 1)
    w = volatility_scale(
        trend.div(trend.abs().sum(axis=1).replace(0, 1), axis=0),
        r,
        target_volatility,
    )
    return run(r, w, cost_bps=cost_bps)
