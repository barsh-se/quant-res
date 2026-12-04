from __future__ import annotations

import numpy as np
import pandas as pd
from scipy.stats import kurtosis, norm, skew


def summary(pnl: pd.Series) -> dict[str, float]:
    pnl = pnl.fillna(0)
    wealth = (1 + pnl).cumprod()
    years = len(pnl) / 252
    vol = pnl.std() * np.sqrt(252)
    sharpe = pnl.mean() / pnl.std() * np.sqrt(252) if pnl.std() else 0
    dd = wealth / wealth.cummax() - 1
    return {
        "annual_return": float(wealth.iloc[-1] ** (1 / max(years, 1e-9)) - 1),
        "annual_vol": float(vol),
        "sharpe": float(sharpe),
        "max_drawdown": float(dd.min()),
        "observations": float(len(pnl)),
    }


def attribution(result: pd.DataFrame) -> pd.DataFrame:
    return result[["gross", "cost", "borrow", "net", "turnover"]].sum().to_frame("total")


def newey_west_tstat(series: pd.Series, lags: int = 5) -> float:
    """Estimate a heteroskedasticity and autocorrelation robust mean t-statistic."""
    values = series.dropna().to_numpy(dtype=float)
    n = len(values)
    if n < 3:
        return 0.0
    centered = values - values.mean()
    long_run_variance = float(centered @ centered / n)
    for lag in range(1, min(lags, n - 1) + 1):
        covariance = float(centered[lag:] @ centered[:-lag] / n)
        long_run_variance += 2.0 * (1.0 - lag / (lags + 1)) * covariance
    standard_error = np.sqrt(max(long_run_variance, 0.0) / n)
    return float(values.mean() / standard_error) if standard_error > 0 else 0.0


def probabilistic_sharpe(
    pnl: pd.Series,
    benchmark_sharpe: float = 0.0,
) -> float:
    """Return the probability that annualized Sharpe exceeds a benchmark."""
    values = pnl.dropna().to_numpy(dtype=float)
    n = len(values)
    if n < 3 or np.std(values, ddof=1) == 0:
        return 0.0
    daily_sharpe = np.mean(values) / np.std(values, ddof=1)
    benchmark_daily = benchmark_sharpe / np.sqrt(252)
    denominator = np.sqrt(
        max(
            1.0
            - skew(values) * daily_sharpe
            + ((kurtosis(values, fisher=False) - 1.0) / 4.0) * daily_sharpe**2,
            1e-12,
        )
    )
    statistic = (daily_sharpe - benchmark_daily) * np.sqrt(n - 1) / denominator
    return float(norm.cdf(statistic))


def deflated_sharpe_probability(pnl: pd.Series, tested_variants: int) -> float:
    """Deflate Sharpe against the expected best result from repeated trials."""
    trials = max(int(tested_variants), 1)
    if trials == 1:
        benchmark = 0.0
    else:
        euler_gamma = 0.5772156649
        benchmark = (
            (1.0 - euler_gamma) * norm.ppf(1.0 - 1.0 / trials)
            + euler_gamma * norm.ppf(1.0 - 1.0 / (trials * np.e))
        )
    return probabilistic_sharpe(pnl, float(benchmark))


def factor_regression(strategy: pd.Series, factors: pd.DataFrame) -> pd.DataFrame:
    """Estimate OLS intercept and factor loadings on aligned daily returns."""
    aligned = pd.concat([strategy.rename("strategy"), factors], axis=1).dropna()
    if aligned.empty:
        return pd.DataFrame(columns=["coefficient"])
    x = np.column_stack([np.ones(len(aligned)), aligned[factors.columns].to_numpy()])
    coefficients = np.linalg.lstsq(x, aligned["strategy"].to_numpy(), rcond=None)[0]
    names = ["intercept", *factors.columns]
    return pd.DataFrame({"coefficient": coefficients}, index=names)
