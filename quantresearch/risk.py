from __future__ import annotations

import numpy as np
import pandas as pd
from sklearn.covariance import LedoitWolf


def shrinkage_cov(returns: pd.DataFrame) -> pd.DataFrame:
    """Ledoit-Wolf covariance estimate, a stable alternative to sample covariance."""
    x = returns.fillna(0).to_numpy()
    return pd.DataFrame(LedoitWolf().fit(x).covariance_, returns.columns, returns.columns)


def pca_risk(returns: pd.DataFrame, n_components: int = 3) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Return factor scores and loadings from an SVD of standardized returns."""
    x = returns.fillna(0)
    u, s, vt = np.linalg.svd(x - x.mean(), full_matrices=False)
    k = min(n_components, len(s))
    return pd.DataFrame(u[:, :k] * s[:k], index=x.index), pd.DataFrame(vt[:k], columns=x.columns)


def volatility_scale(
    weights: pd.DataFrame,
    returns: pd.DataFrame,
    target: float = 0.10,
) -> pd.DataFrame:
    lagged_weights = weights.shift(1).fillna(0.0)
    portfolio_return = (lagged_weights * returns).sum(axis=1)
    vol = portfolio_return.rolling(63).std() * np.sqrt(252)
    scale = (target / vol.replace(0, np.nan)).clip(0, 2).shift(1).fillna(0)
    return weights.mul(scale, axis=0)
