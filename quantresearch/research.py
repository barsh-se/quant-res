from __future__ import annotations

from collections.abc import Callable
from pathlib import Path

import numpy as np
import pandas as pd
from matplotlib.backends.backend_agg import FigureCanvasAgg
from matplotlib.figure import Figure

from .analytics import (
    attribution,
    deflated_sharpe_probability,
    factor_regression,
    newey_west_tstat,
    probabilistic_sharpe,
    summary,
)
from .backtest import run
from .data import load_fred_proxy_prices, returns, synthetic_prices
from .portfolio import dollar_neutral
from .projects import equity_factor, statistical_arbitrage, trend_volatility
from .signals import equity_signal_components

ProjectFn = Callable[[pd.DataFrame], pd.DataFrame]

PROJECTS: dict[str, ProjectFn] = {
    "equity": equity_factor,
    "stat-arb": statistical_arbitrage,
    "trend": trend_volatility,
}


def run_project(name: str, prices: pd.DataFrame, **parameters: float) -> pd.DataFrame:
    if name not in PROJECTS:
        raise ValueError(f"Unknown project: {name}")
    return PROJECTS[name](prices, **parameters)


def chronological_summary(pnl: pd.Series) -> pd.DataFrame:
    """Describe fixed chronological blocks without implying model refitting."""
    labels = ["early", "middle", "late"]
    boundaries = np.linspace(0, len(pnl), len(labels) + 1, dtype=int)
    rows = []
    for position, label in enumerate(labels):
        block = pnl.iloc[boundaries[position] : boundaries[position + 1]]
        stats = summary(block)
        stats.update(
            {
                "period": label,
                "start": block.index.min().date().isoformat(),
                "end": block.index.max().date().isoformat(),
            }
        )
        rows.append(stats)
    return pd.DataFrame(rows).set_index("period")


def walk_forward_summary(pnl: pd.Series) -> pd.DataFrame:
    """Backward-compatible name for the chronological descriptive split."""
    return chronological_summary(pnl)


def _parameter_grid(name: str) -> list[tuple[str, float, dict[str, float]]]:
    if name == "equity":
        return [
            ("risk_aversion", value, {"risk_aversion": value})
            for value in (2.5, 5.0, 10.0)
        ]
    if name == "stat-arb":
        return [
            ("residual_window", value, {"residual_window": int(value)})
            for value in (63, 126, 252)
        ]
    return [
        ("trend_window", value, {"trend_window": int(value)})
        for value in (63, 126, 189)
    ]


def nested_walk_forward(
    name: str,
    prices: pd.DataFrame,
    initial_train: int | None = None,
    validation_size: int | None = None,
    test_size: int | None = None,
) -> tuple[pd.DataFrame, pd.Series]:
    """Select parameters on validation blocks and report untouched test blocks."""
    n = len(prices)
    initial_train = initial_train or max(n // 3, 126)
    validation_size = validation_size or max(n // 6, 63)
    test_size = test_size or max(n // 6, 63)
    rows: list[dict[str, object]] = []
    test_returns: list[pd.Series] = []
    fold = 1
    train_end = initial_train
    while train_end + validation_size + test_size <= n:
        validation_end = train_end + validation_size
        test_end = validation_end + test_size
        history = prices.iloc[:test_end]
        best: tuple[float, str, float, dict[str, float]] | None = None
        for parameter, value, kwargs in _parameter_grid(name):
            candidate = run_project(name, history.iloc[:validation_end], **kwargs)["net"]
            validation = candidate.iloc[train_end:validation_end]
            score = summary(validation)["sharpe"]
            if best is None or score > best[0]:
                best = (score, parameter, value, kwargs)
        assert best is not None
        validation_sharpe, parameter, value, selected = best
        fitted = run_project(name, history, **selected)["net"]
        test = fitted.iloc[validation_end:test_end].copy()
        stats = summary(test)
        rows.append(
            {
                "fold": fold,
                "train_start": prices.index[0].date().isoformat(),
                "train_end": prices.index[train_end - 1].date().isoformat(),
                "validation_end": prices.index[validation_end - 1].date().isoformat(),
                "test_end": prices.index[test_end - 1].date().isoformat(),
                "selected_parameter": parameter,
                "selected_value": value,
                "validation_sharpe": validation_sharpe,
                **stats,
            }
        )
        test_returns.append(test)
        fold += 1
        train_end += test_size
    if not rows:
        raise ValueError("The dataset is too short for nested walk-forward evaluation.")
    return pd.DataFrame(rows).set_index("fold"), pd.concat(test_returns).sort_index()


def cost_sensitivity(name: str, prices: pd.DataFrame, base_cost_bps: float) -> pd.DataFrame:
    rows = []
    for multiplier in (0.5, 1.0, 2.0, 4.0):
        cost_bps = base_cost_bps * multiplier
        result = run_project(name, prices, cost_bps=cost_bps)
        rows.append({"cost_bps": cost_bps, **summary(result["net"])})
    return pd.DataFrame(rows).set_index("cost_bps")


def parameter_sensitivity(name: str, prices: pd.DataFrame) -> pd.DataFrame:
    rows = []
    for parameter, value, kwargs in _parameter_grid(name):
        result = run_project(name, prices, **kwargs)
        rows.append({"parameter": parameter, "value": value, **summary(result["net"])})
    return pd.DataFrame(rows).set_index(["parameter", "value"])


def multiple_testing_diagnostics(
    name: str,
    pnl: pd.Series,
    tested_variants: int,
) -> pd.DataFrame:
    return pd.DataFrame(
        [
            {
                "project": name,
                "tested_variants": tested_variants,
                "newey_west_tstat": newey_west_tstat(pnl),
                "probabilistic_sharpe": probabilistic_sharpe(pnl),
                "deflated_sharpe_probability": deflated_sharpe_probability(
                    pnl, tested_variants
                ),
            }
        ]
    )


def multiple_testing_note(name: str, sensitivity: pd.DataFrame) -> pd.DataFrame:
    """Retain the old public function with a concise selection warning."""
    return pd.DataFrame(
        {
            "project": [name],
            "tested_variants": [len(sensitivity)],
            "best_observed_sharpe": [float(sensitivity["sharpe"].max())],
            "interpretation": ["Selected results require a locked out-of-sample check."],
        }
    )


def factor_exposures(prices: pd.DataFrame, result: pd.DataFrame) -> pd.DataFrame:
    asset_returns = returns(prices)
    factors = pd.DataFrame(index=prices.index)
    factors["market"] = asset_returns.mean(axis=1)
    for name, signal in equity_signal_components(prices).items():
        factor_weights = dollar_neutral(signal)
        factors[name] = (factor_weights.shift(1).fillna(0) * asset_returns).sum(axis=1)
    return factor_regression(result["net"], factors)


def signal_attribution(name: str, prices: pd.DataFrame) -> pd.DataFrame:
    asset_returns = returns(prices)
    rows = []
    if name == "equity":
        for component, signal in equity_signal_components(prices).items():
            component_result = run(
                asset_returns,
                dollar_neutral(signal),
                cost_bps=8,
                borrow_bps=30,
            )
            rows.append({"component": component, **summary(component_result["net"])})
    elif name == "stat-arb":
        rows.append(
            {
                "component": "residual_mean_reversion",
                **summary(run_project(name, prices)["net"]),
            }
        )
    else:
        for horizon in (63, 126, 189):
            component_result = trend_volatility(prices, trend_window=horizon)
            rows.append(
                {"component": f"trend_{horizon}d", **summary(component_result["net"])}
            )
    return pd.DataFrame(rows).set_index("component")


def exposure_diagnostics(result: pd.DataFrame) -> pd.DataFrame:
    return pd.DataFrame(
        {
            "mean_turnover": [float(result["turnover"].mean())],
            "max_turnover": [float(result["turnover"].max())],
            "total_cost": [float(result["cost"].sum())],
            "total_borrow": [float(result["borrow"].sum())],
            "net_minus_gross": [float(result["net"].sum() - result["gross"].sum())],
        }
    )


def capacity_curve(
    result: pd.DataFrame,
    capital_base: float = 10_000_000,
    assumed_daily_volume: float = 1_000_000_000,
    impact_coefficient: float = 0.10,
) -> pd.DataFrame:
    """Stress capital with transparent participation and square-root impact assumptions."""
    rows = []
    annual_gross = float(result["gross"].mean() * 252)
    annual_borrow = float(result["borrow"].mean() * 252)
    mean_turnover = float(result["turnover"].mean())
    for scale in (1, 5, 10, 25, 50):
        capital = capital_base * scale
        participation = capital * mean_turnover / assumed_daily_volume
        annual_impact = (
            impact_coefficient * np.sqrt(max(participation, 0.0)) * mean_turnover * 252
        )
        rows.append(
            {
                "scale": scale,
                "capital": capital,
                "mean_daily_turnover": mean_turnover,
                "assumed_daily_volume": assumed_daily_volume,
                "participation_rate": participation,
                "annualized_impact": annual_impact,
                "estimated_net_return": annual_gross - annual_borrow - annual_impact,
            }
        )
    return pd.DataFrame(rows).set_index("scale")


def save_diagnostic_chart(result: pd.DataFrame, destination: Path, title: str) -> None:
    wealth = (1.0 + result[["gross", "net"]]).cumprod()
    drawdown = wealth["net"] / wealth["net"].cummax() - 1.0
    figure = Figure(figsize=(9, 7))
    FigureCanvasAgg(figure)
    axes = figure.subplots(2, 1, sharex=True)
    wealth.plot(ax=axes[0], title=title)
    axes[0].set_ylabel("Growth of 1")
    drawdown.plot(ax=axes[1], color="firebrick", title="Net drawdown")
    axes[1].set_ylabel("Drawdown")
    figure.tight_layout()
    figure.savefig(destination, dpi=150)


def write_project_report(name: str, result: pd.DataFrame, out_dir: Path) -> None:
    stats = summary(result["net"])
    report = f"""# {name} research notes

## Question

How does the `{name}` specification behave after execution lag, turnover costs and
short-borrow charges in a deterministic test environment?

## Headline metrics

- Annual return: {stats["annual_return"]:.4f}
- Annual volatility: {stats["annual_vol"]:.4f}
- Sharpe ratio: {stats["sharpe"]:.4f}
- Maximum drawdown: {stats["max_drawdown"]:.4f}
- Observations: {stats["observations"]:.0f}

## Reading the result

The synthetic run checks the implementation and diagnostics. It does not support a claim
about live profitability. The nested walk-forward table, component attribution, factor
regression, cost stress and capacity assumptions provide the useful evidence here.
"""
    (out_dir / f"{name}_report.md").write_text(report, encoding="utf-8")


def write_research_readiness_checklist(out_dir: Path) -> None:
    checklist = """# Research extension checklist

## Implemented

- Nested chronological parameter selection with untouched test blocks.
- Cost and parameter sensitivity.
- Probabilistic and deflated Sharpe diagnostics.
- Calculated signal attribution and factor regressions.
- Turnover and participation-based capacity assumptions.
- FRED macro-proxy trend study.
- Vendor adapter boundary for point-in-time data.

## Requires licensed or asset-specific data

- Historical universe membership and delisted securities.
- Point-in-time fundamentals and classifications.
- Corporate actions and total-return adjustments.
- Security-level spreads, volume, market impact and borrow availability.
- Futures contracts, rolls, margin, collateral yield and exchange calendars.

Synthetic output remains a software check. Any investment conclusion requires a clean,
point-in-time dataset and a locked research protocol.
"""
    (out_dir / "research_readiness_checklist.md").write_text(checklist, encoding="utf-8")


def save_fred_trend_results(out_path: Path) -> pd.DataFrame | None:
    source = Path("data/raw/fred_market_data.csv")
    if not source.exists():
        return None
    prices = load_fred_proxy_prices(str(source))
    result = trend_volatility(prices)
    destination = out_path / "fred-trend"
    destination.mkdir(parents=True, exist_ok=True)
    result.to_csv(destination / "backtest.csv")
    stats = pd.DataFrame([summary(result["net"])], index=["fred-trend"])
    stats.to_csv(destination / "summary.csv")
    chronological_summary(result["net"]).to_csv(destination / "chronological_summary.csv")
    save_diagnostic_chart(result, destination / "performance.png", "FRED macro proxies")
    return stats


def save_research_results(
    out_dir: str | Path = "results",
    prices: pd.DataFrame | None = None,
) -> pd.DataFrame:
    out_path = Path(out_dir)
    out_path.mkdir(parents=True, exist_ok=True)
    prices = synthetic_prices() if prices is None else prices
    base_costs = {"equity": 8.0, "stat-arb": 10.0, "trend": 4.0}
    summary_rows = []

    for name in PROJECTS:
        project_dir = out_path / name
        project_dir.mkdir(parents=True, exist_ok=True)
        result = run_project(name, prices)
        result.to_csv(project_dir / "backtest.csv")
        attribution(result).to_csv(project_dir / "attribution.csv")
        chronological_summary(result["net"]).to_csv(project_dir / "chronological_summary.csv")
        folds, out_of_sample = nested_walk_forward(name, prices)
        folds.to_csv(project_dir / "walk_forward.csv")
        out_of_sample.to_csv(project_dir / "walk_forward_returns.csv", header=["net"])
        cost_sensitivity(name, prices, base_costs[name]).to_csv(
            project_dir / "cost_sensitivity.csv"
        )
        sensitivity = parameter_sensitivity(name, prices)
        sensitivity.to_csv(project_dir / "parameter_sensitivity.csv")
        multiple_testing_diagnostics(name, out_of_sample, len(sensitivity)).to_csv(
            project_dir / "statistical_diagnostics.csv", index=False
        )
        factor_exposures(prices, result).to_csv(project_dir / "factor_exposures.csv")
        signal_attribution(name, prices).to_csv(project_dir / "signal_attribution.csv")
        exposure_diagnostics(result).to_csv(project_dir / "exposure_diagnostics.csv", index=False)
        capacity_curve(result).to_csv(project_dir / "capacity_curve.csv")
        save_diagnostic_chart(result, project_dir / "performance.png", name)
        write_project_report(name, result, project_dir)
        summary_rows.append({"project": name, **summary(result["net"])})

    summary_table = pd.DataFrame(summary_rows).set_index("project")
    summary_table.to_csv(out_path / "summary.csv")
    save_fred_trend_results(out_path)
    write_research_readiness_checklist(out_path)
    return summary_table
