from __future__ import annotations

import numpy as np
import pandas as pd


def synthetic_prices(n_assets: int = 40, n_days: int = 756, seed: int = 7) -> pd.DataFrame:
    """Generate correlated, split-free research data for tests and demos."""
    rng = np.random.default_rng(seed)
    dates = pd.bdate_range("2018-01-01", periods=n_days)
    common = rng.normal(0.0002, 0.008, n_days)
    out = {}
    for i in range(n_assets):
        beta = rng.uniform(0.5, 1.5)
        eps = rng.normal(0, 0.012, n_days)
        ret = beta * common + eps + rng.normal(0.0001, 0.002)
        out[f"A{i:03d}"] = 100 * np.exp(np.cumsum(ret))
    return pd.DataFrame(out, index=dates)


def clean_prices(prices: pd.DataFrame) -> pd.DataFrame:
    """Normalize timestamps, remove duplicate rows, and forward-fill only past data."""
    x = prices.copy().sort_index()
    x.index = pd.to_datetime(x.index).tz_localize(None)
    x = x[~x.index.duplicated()].replace([np.inf, -np.inf], np.nan)
    return x.ffill().dropna(how="all")


def returns(prices: pd.DataFrame) -> pd.DataFrame:
    return clean_prices(prices).pct_change().replace([np.inf, -np.inf], np.nan).fillna(0.0)
