import numpy as np

from quantresearch.analytics import summary
from quantresearch.backtest import run
from quantresearch.data import returns, synthetic_prices
from quantresearch.projects import equity_factor, statistical_arbitrage, trend_volatility
from quantresearch.research import (
    cost_sensitivity,
    multiple_testing_note,
    parameter_sensitivity,
    save_research_results,
    walk_forward_summary,
)
from quantresearch.risk import pca_risk, shrinkage_cov


def test_all_projects_execute():
    prices = synthetic_prices(8, 260)
    for fn in (equity_factor, statistical_arbitrage, trend_volatility):
        result = fn(prices)
        assert result.shape[0] == 260 and np.isfinite(result["net"]).all()


def test_execution_lag_and_costs():
    r = returns(synthetic_prices(3, 10))
    w = r * 0 + 1 / 3
    out = run(r, w, cost_bps=100)
    assert out.iloc[0].gross == 0
    assert out.cost.iloc[0] > 0


def test_risk_estimators():
    r = returns(synthetic_prices(6, 100))
    assert shrinkage_cov(r).shape == (6, 6)
    scores, loadings = pca_risk(r)
    assert scores.shape[0] == 100 and loadings.shape[1] == 6


def test_summary_keys():
    assert {"sharpe", "max_drawdown"} <= summary(returns(synthetic_prices(1, 20)).iloc[:, 0]).keys()


def test_research_outputs(tmp_path):
    prices = synthetic_prices(6, 120)
    result = equity_factor(prices)
    assert walk_forward_summary(result["net"]).shape[0] == 3
    assert cost_sensitivity("equity", prices, 8).shape[0] == 4
    sensitivity = parameter_sensitivity("trend", prices)
    assert sensitivity.shape[0] == 3
    assert multiple_testing_note("trend", sensitivity).tested_variants.iloc[0] == 3

    summary_table = save_research_results(tmp_path)
    assert {"equity", "stat-arb", "trend"} <= set(summary_table.index)
    assert (tmp_path / "equity" / "walk_forward.csv").exists()
    assert (tmp_path / "equity" / "parameter_sensitivity.csv").exists()
    assert (tmp_path / "interview_readiness_checklist.md").exists()
    assert (tmp_path / "summary.csv").exists()
