from __future__ import annotations

import numpy as np
import pandas as pd
from scipy.optimize import minimize


def dollar_neutral(signal: pd.DataFrame, gross: float = 1.0) -> pd.DataFrame:
    x = signal.sub(signal.mean(axis=1), axis=0).fillna(0)
    denom = x.abs().sum(axis=1).replace(0, np.nan)
    return x.div(denom, axis=0).fillna(0) * gross


def optimize_weights(
    signal: pd.Series,
    cov: pd.DataFrame,
    previous: pd.Series | None = None,
    risk_aversion: float = 5.0,
    turnover_penalty: float = 0.002,
    max_weight: float = 0.10,
    gross_limit: float = 1.0,
) -> pd.Series:
    """Solve a dollar-neutral alpha, risk and turnover trade-off."""
    names = signal.index
    c = cov.reindex(index=names, columns=names).fillna(0).to_numpy()
    s = signal.fillna(0).to_numpy()
    n = len(names)
    prior = (
        previous.reindex(names).fillna(0).to_numpy()
        if previous is not None
        else np.zeros(n)
    )

    def objective(w: np.ndarray) -> float:
        turnover = np.square(w - prior).sum()
        return -s @ w + risk_aversion * w @ c @ w + turnover_penalty * turnover

    def gradient(w: np.ndarray) -> np.ndarray:
        return -s + 2.0 * risk_aversion * (c @ w) + 2.0 * turnover_penalty * (w - prior)

    res = minimize(
        objective,
        prior,
        method="SLSQP",
        jac=gradient,
        bounds=[(-max_weight, max_weight)] * n,
        constraints={"type": "eq", "fun": lambda w: w.sum(), "jac": lambda w: np.ones(n)},
        options={"maxiter": 300, "ftol": 1e-9},
    )
    if not res.success:
        return dollar_neutral(signal.to_frame().T, gross=gross_limit).iloc[0]
    weights = res.x
    gross = np.abs(weights).sum()
    if gross > gross_limit:
        weights = weights * gross_limit / gross
    return pd.Series(weights, index=names)


def rolling_optimized_weights(
    signal: pd.DataFrame,
    returns: pd.DataFrame,
    covariance_window: int = 126,
    rebalance_frequency: int = 21,
    risk_aversion: float = 5.0,
    turnover_penalty: float = 0.002,
    max_weight: float = 0.10,
) -> pd.DataFrame:
    """Build weights with trailing shrinkage covariance and periodic rebalancing."""
    from .risk import shrinkage_cov

    weights = pd.DataFrame(0.0, index=returns.index, columns=returns.columns)
    previous = pd.Series(0.0, index=returns.columns)
    for end in range(covariance_window, len(returns)):
        if (end - covariance_window) % rebalance_frequency == 0:
            history = returns.iloc[end - covariance_window : end]
            cov = shrinkage_cov(history)
            previous = optimize_weights(
                signal.iloc[end],
                cov,
                previous=previous,
                risk_aversion=risk_aversion,
                turnover_penalty=turnover_penalty,
                max_weight=max_weight,
            )
        weights.iloc[end] = previous
    return weights
