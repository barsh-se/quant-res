from __future__ import annotations

import numpy as np
import pandas as pd


def synthetic_prices(n_assets: int = 40, n_days: int = 756, seed: int = 7) -> pd.DataFrame:
    """Generate correlated prices for deterministic software tests.

    The process contains a weak, time-varying trend rather than a permanent asset-level
    drift. This keeps the fixture useful without making momentum unrealistically easy.
    """
    rng = np.random.default_rng(seed)
    dates = pd.bdate_range("2018-01-01", periods=n_days)
    common = rng.normal(0.0001, 0.008, n_days)
    out = {}
    for i in range(n_assets):
        beta = rng.uniform(0.5, 1.5)
        eps = rng.normal(0, 0.012, n_days)
        latent = np.zeros(n_days)
        innovations = rng.normal(0, 0.0015, n_days)
        for day in range(1, n_days):
            latent[day] = 0.97 * latent[day - 1] + innovations[day]
        ret = beta * common + eps + 0.08 * latent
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


def load_fred_proxy_prices(path: str) -> pd.DataFrame:
    """Convert the committed FRED levels into transparent macro return proxies.

    Equity, oil and FX use percentage changes. Treasury and credit-spread series use
    simple duration approximations. These are research proxies, not futures total returns.
    """
    raw = pd.read_csv(path, parse_dates=["date"]).set_index("date").sort_index()
    raw = raw.apply(pd.to_numeric, errors="coerce").ffill()
    proxy_returns = pd.DataFrame(index=raw.index)
    if "sp500" in raw:
        proxy_returns["equity"] = raw["sp500"].pct_change()
    if "dcoilwtico" in raw:
        proxy_returns["oil"] = raw["dcoilwtico"].pct_change()
    if "dexuseu" in raw:
        proxy_returns["eurusd"] = raw["dexuseu"].pct_change()
    if "dgs10" in raw:
        proxy_returns["treasury_10y"] = -7.0 * raw["dgs10"].diff() / 100.0
    if "bamlh0a0hym2" in raw:
        proxy_returns["high_yield_credit"] = -4.0 * raw["bamlh0a0hym2"].diff() / 100.0
    proxy_returns = proxy_returns.replace([np.inf, -np.inf], np.nan).clip(-0.25, 0.25)
    proxy_returns = proxy_returns.dropna(how="all").fillna(0.0)
    return 100.0 * (1.0 + proxy_returns).cumprod()
