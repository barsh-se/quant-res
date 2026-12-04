from __future__ import annotations

import pandas as pd

from .backtest import run
from .data import returns
from .portfolio import dollar_neutral, rolling_optimized_weights
from .risk import volatility_scale
from .signals import (
    combine_signals,
    equity_signal_components,
    multi_horizon_trend,
    residual_returns,
)


def equity_factor(
    prices: pd.DataFrame,
    cost_bps: float = 8,
    borrow_bps: float = 30,
    lookback: int = 126,
    skip: int = 21,
    risk_aversion: float = 5.0,
    turnover_penalty: float = 0.002,
    max_weight: float = 0.10,
    use_optimizer: bool = True,
    execution_lag_bars: int = 1,
) -> pd.DataFrame:
    r = returns(prices)
    components = equity_signal_components(prices, lookback, skip)
    signal = combine_signals(
        components,
        {"momentum": 0.50, "reversal": 0.15, "low_volatility": 0.35},
    )
    if use_optimizer:
        w = rolling_optimized_weights(
            signal,
            r,
            risk_aversion=risk_aversion,
            turnover_penalty=turnover_penalty,
            max_weight=max_weight,
        )
    else:
        w = dollar_neutral(signal)
    return run(
        r,
        w,
        cost_bps=cost_bps,
        borrow_bps=borrow_bps,
        execution_lag_bars=execution_lag_bars,
    )


def statistical_arbitrage(
    prices: pd.DataFrame,
    cost_bps: float = 10,
    borrow_bps: float = 60,
    residual_window: int = 126,
    signal_window: int = 5,
    execution_lag_bars: int = 1,
) -> pd.DataFrame:
    r = returns(prices)
    market = r.mean(axis=1)
    residuals = residual_returns(r, market, window=residual_window)
    w = dollar_neutral(-residuals.rolling(signal_window).mean())
    return run(
        r,
        w,
        cost_bps=cost_bps,
        borrow_bps=borrow_bps,
        execution_lag_bars=execution_lag_bars,
    )


def trend_volatility(
    prices: pd.DataFrame,
    cost_bps: float = 4,
    target_volatility: float = 0.10,
    trend_window: int = 126,
    execution_lag_bars: int = 1,
) -> pd.DataFrame:
    r = returns(prices)
    short_horizon = max(trend_window // 2, 21)
    long_horizon = min(trend_window * 2, 252)
    trend = multi_horizon_trend(prices, (short_horizon, trend_window, long_horizon))
    w = volatility_scale(
        trend.div(trend.abs().sum(axis=1).replace(0, 1), axis=0),
        r,
        target_volatility,
    )
    return run(r, w, cost_bps=cost_bps, execution_lag_bars=execution_lag_bars)
