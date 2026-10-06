from __future__ import annotations

import numpy as np
import pandas as pd


def zscore_cs(x: pd.DataFrame) -> pd.DataFrame:
    m, s = x.mean(axis=1), x.std(axis=1).replace(0, np.nan)
    return x.sub(m, axis=0).div(s, axis=0).clip(-3, 3).fillna(0)


def momentum(prices: pd.DataFrame, lookback: int = 126, skip: int = 21) -> pd.DataFrame:
    """Lagged cross-sectional momentum; the skip avoids short-term reversal."""
    return zscore_cs(prices.shift(skip).pct_change(lookback))


def residual_returns(ret: pd.DataFrame, market: pd.Series, window: int = 126) -> pd.DataFrame:
    """Rolling OLS residuals, fit only through t-1 to prevent leakage."""
    market = market.reindex(ret.index).fillna(0)
    out = pd.DataFrame(0.0, index=ret.index, columns=ret.columns)
    for end in range(window, len(ret)):
        sl = slice(end - window, end)
        x = np.column_stack([np.ones(window), market.iloc[sl].to_numpy()])
        beta = np.linalg.lstsq(x, ret.iloc[sl].to_numpy(), rcond=None)[0]
        out.iloc[end] = ret.iloc[end].to_numpy() - (np.array([1, market.iloc[end]]) @ beta)
    return out
