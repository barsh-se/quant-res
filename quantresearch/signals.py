from __future__ import annotations

import numpy as np
import pandas as pd


def zscore_cs(x: pd.DataFrame) -> pd.DataFrame:
    m, s = x.mean(axis=1), x.std(axis=1).replace(0, np.nan)
    return x.sub(m, axis=0).div(s, axis=0).clip(-3, 3).fillna(0)


def momentum(prices: pd.DataFrame, lookback: int = 126, skip: int = 21) -> pd.DataFrame:
    """Lagged cross-sectional momentum; the skip avoids short-term reversal."""
    return zscore_cs(prices.shift(skip).pct_change(lookback))


def short_term_reversal(prices: pd.DataFrame, lookback: int = 21) -> pd.DataFrame:
    """Cross-sectional reversal based on the negative recent return."""
    return zscore_cs(-prices.pct_change(lookback))


def low_volatility(prices: pd.DataFrame, lookback: int = 63) -> pd.DataFrame:
    """Prefer assets with lower trailing realized volatility."""
    realized = prices.pct_change().rolling(lookback).std()
    return zscore_cs(-realized)


def equity_signal_components(
    prices: pd.DataFrame,
    momentum_lookback: int = 126,
    momentum_skip: int = 21,
) -> dict[str, pd.DataFrame]:
    """Build independently inspectable equity signals from lagged market data."""
    return {
        "momentum": momentum(prices, momentum_lookback, momentum_skip),
        "reversal": short_term_reversal(prices),
        "low_volatility": low_volatility(prices),
    }


def combine_signals(
    components: dict[str, pd.DataFrame],
    weights: dict[str, float] | None = None,
) -> pd.DataFrame:
    """Combine aligned cross-sectional signals with explicit fixed weights."""
    if not components:
        raise ValueError("At least one signal component is required.")
    selected = weights or {name: 1.0 for name in components}
    total = sum(abs(selected.get(name, 0.0)) for name in components)
    if total == 0:
        raise ValueError("Signal weights must include a non-zero value.")
    combined = sum(components[name] * selected.get(name, 0.0) for name in components) / total
    return zscore_cs(combined)


def multi_horizon_trend(
    prices: pd.DataFrame,
    horizons: tuple[int, ...] = (63, 126, 252),
) -> pd.DataFrame:
    """Average time-series trend direction over several horizons."""
    r = prices.pct_change()
    directions = [r.rolling(horizon).mean().apply(np.sign) for horizon in horizons]
    return sum(directions) / len(directions)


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
