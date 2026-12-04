from __future__ import annotations

import pandas as pd


def run(
    returns: pd.DataFrame,
    weights: pd.DataFrame,
    cost_bps: float = 5.0,
    borrow_bps: float = 0.0,
    execution_lag_bars: int = 1,
) -> pd.DataFrame:
    """One-bar execution lag: weights formed at t earn returns at t+1."""
    w = weights.reindex_like(returns).fillna(0)
    trades = w.diff().abs()
    trades.iloc[0] = w.iloc[0].abs()
    turnover = trades.sum(axis=1)
    held = w.shift(execution_lag_bars).fillna(0)
    gross = (held * returns).sum(axis=1)
    costs = turnover * cost_bps / 10000
    borrow = held.clip(upper=0).abs().sum(axis=1) * borrow_bps / 10000 / 252
    return pd.DataFrame(
        {
            "gross": gross,
            "turnover": turnover,
            "cost": costs,
            "borrow": borrow,
            "net": gross - costs - borrow,
        },
        index=returns.index,
    )
