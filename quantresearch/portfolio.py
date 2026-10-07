from __future__ import annotations

import numpy as np
import pandas as pd
from scipy.optimize import minimize


def dollar_neutral(signal: pd.DataFrame, gross: float = 1.0) -> pd.DataFrame:
    x = signal.sub(signal.mean(axis=1), axis=0).fillna(0)
    denom = x.abs().sum(axis=1).replace(0, np.nan)
    return x.div(denom, axis=0).fillna(0) * gross


def optimize_weights(signal: pd.Series, cov: pd.DataFrame, risk_aversion: float = 5.0,
                     max_weight: float = 0.10) -> pd.Series:
    names = signal.index
    c = cov.reindex(index=names, columns=names).fillna(0).to_numpy()
    s = signal.fillna(0).to_numpy()
    n = len(names)

    def objective(w: np.ndarray) -> float:
        return -s @ w + risk_aversion * w @ c @ w

    res = minimize(
        objective,
        np.zeros(n),
        method="SLSQP",
        bounds=[(-max_weight, max_weight)] * n,
        constraints={"type": "eq", "fun": lambda w: w.sum()},
    )
    w = res.x if res.success else np.zeros(n)
    return pd.Series(w / max(np.abs(w).sum(), 1e-12), index=names)
