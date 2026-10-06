from __future__ import annotations

import pandas as pd

from .backtest import run
from .data import returns
from .risk import volatility_scale
from .signals import momentum, residual_returns
from .portfolio import dollar_neutral


def equity_factor(prices: pd.DataFrame) -> pd.DataFrame:
    r = returns(prices)
    w = dollar_neutral(momentum(prices))
    return run(r, w, cost_bps=8, borrow_bps=30)


def statistical_arbitrage(prices: pd.DataFrame) -> pd.DataFrame:
    r = returns(prices)
    market = r.mean(axis=1)
    w = dollar_neutral(-residual_returns(r, market).rolling(5).mean())
    return run(r, w, cost_bps=10, borrow_bps=60)


def trend_volatility(prices: pd.DataFrame) -> pd.DataFrame:
    r = returns(prices)
    trend = r.rolling(126).mean().apply(lambda x: x.gt(0).astype(float) * 2 - 1)
    w = volatility_scale(trend.div(trend.abs().sum(axis=1).replace(0, 1), axis=0), r, .10)
    return run(r, w, cost_bps=4)
