import numpy as np
import pandas as pd

from quantresearch.analytics import summary
from quantresearch.backtest import run
from quantresearch.data import load_fred_proxy_prices, returns, synthetic_prices
from quantresearch.portfolio import optimize_weights
from quantresearch.projects import equity_factor, statistical_arbitrage, trend_volatility
from quantresearch.research import (
    chronological_summary,
    cost_sensitivity,
    multiple_testing_diagnostics,
    nested_walk_forward,
    parameter_sensitivity,
    save_research_results,
)
from quantresearch.risk import pca_risk, shrinkage_cov
from quantresearch.signals import momentum


def test_all_projects_execute():
    prices = synthetic_prices(8, 260)
    for fn in (equity_factor, statistical_arbitrage, trend_volatility):
        result = fn(prices)
        assert result.shape[0] == 260 and np.isfinite(result["net"]).all()


def test_equity_optimizer_is_repeatable():
    prices = synthetic_prices(8, 260, seed=11)
    first = equity_factor(prices)
    second = equity_factor(prices)
    np.testing.assert_allclose(first, second)


def test_execution_lag_and_costs():
    r = returns(synthetic_prices(3, 10))
    w = r * 0 + 1 / 3
    out = run(r, w, cost_bps=100)
    assert out.iloc[0].gross == 0
    assert out.cost.iloc[0] > 0
    np.testing.assert_allclose(out["net"], out["gross"] - out["cost"] - out["borrow"])


def test_risk_estimators():
    r = returns(synthetic_prices(6, 100))
    assert shrinkage_cov(r).shape == (6, 6)
    scores, loadings = pca_risk(r)
    assert scores.shape[0] == 100 and loadings.shape[1] == 6


def test_optimizer_constraints():
    prices = synthetic_prices(8, 180)
    covariance = shrinkage_cov(returns(prices).iloc[-126:])
    signal = momentum(prices).iloc[-1]
    weights = optimize_weights(signal, covariance, max_weight=0.15)
    assert abs(weights.sum()) < 1e-7
    assert weights.abs().sum() <= 1.000001
    assert weights.abs().max() <= 0.150001


def test_future_changes_do_not_alter_past_signal():
    prices = synthetic_prices(6, 220)
    cutoff = prices.index[180]
    changed = prices.copy()
    changed.loc[changed.index > cutoff] *= 10
    pd_original = momentum(prices).loc[:cutoff]
    pd_changed = momentum(changed).loc[:cutoff]
    np.testing.assert_allclose(pd_original, pd_changed)


def test_summary_keys():
    assert {"sharpe", "max_drawdown"} <= summary(returns(synthetic_prices(1, 20)).iloc[:, 0]).keys()


def test_research_outputs(tmp_path):
    prices = synthetic_prices(8, 260)
    result = equity_factor(prices)
    assert chronological_summary(result["net"]).shape[0] == 3
    assert cost_sensitivity("equity", prices, 8).shape[0] == 4
    sensitivity = parameter_sensitivity("trend", prices)
    assert sensitivity.shape[0] == 3
    diagnostics = multiple_testing_diagnostics("trend", result["net"], len(sensitivity))
    assert diagnostics.tested_variants.iloc[0] == 3

    research_prices = synthetic_prices(10, 378)
    folds, out_of_sample = nested_walk_forward("trend", research_prices)
    assert not folds.empty and not out_of_sample.empty

    summary_table = save_research_results(tmp_path, prices=research_prices)
    assert {"equity", "stat-arb", "trend"} <= set(summary_table.index)
    assert (tmp_path / "equity" / "walk_forward.csv").exists()
    assert (tmp_path / "equity" / "parameter_sensitivity.csv").exists()
    assert (tmp_path / "equity" / "signal_attribution.csv").exists()
    assert (tmp_path / "equity" / "factor_exposures.csv").exists()
    assert (tmp_path / "research_readiness_checklist.md").exists()
    assert (tmp_path / "summary.csv").exists()


def test_fred_proxy_conversion(tmp_path):
    dates = np.array(["2020-01-01", "2020-01-02", "2020-01-03"])
    frame = {
        "date": dates,
        "sp500": [100, 101, 102],
        "dgs10": [2.0, 2.1, 2.0],
        "dcoilwtico": [50, 51, 50],
        "dexuseu": [1.1, 1.11, 1.10],
        "bamlh0a0hym2": [4.0, 4.1, 4.0],
    }
    path = tmp_path / "fred.csv"
    pd.DataFrame(frame).to_csv(path, index=False)
    prices = load_fred_proxy_prices(str(path))
    assert list(prices.columns) == [
        "equity",
        "oil",
        "eurusd",
        "treasury_10y",
        "high_yield_credit",
    ]
    assert np.isfinite(prices.to_numpy()).all()
