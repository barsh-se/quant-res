from __future__ import annotations

from collections.abc import Callable
from pathlib import Path

import numpy as np
import pandas as pd

from .analytics import attribution, summary
from .data import synthetic_prices
from .projects import equity_factor, statistical_arbitrage, trend_volatility

ProjectFn = Callable[[pd.DataFrame], pd.DataFrame]


PROJECTS: dict[str, ProjectFn] = {
    "equity": equity_factor,
    "stat-arb": statistical_arbitrage,
    "trend": trend_volatility,
}


def run_project(name: str, prices: pd.DataFrame) -> pd.DataFrame:
    if name not in PROJECTS:
        raise ValueError(f"Unknown project: {name}")
    return PROJECTS[name](prices)


def walk_forward_summary(pnl: pd.Series) -> pd.DataFrame:
    """Split a backtest into train/validation/test blocks and summarize each block."""
    labels = ["train", "validation", "test"]
    boundaries = np.linspace(0, len(pnl), len(labels) + 1, dtype=int)
    blocks = [pnl.iloc[boundaries[i] : boundaries[i + 1]] for i in range(len(labels))]
    rows = []
    for label, block in zip(labels, blocks, strict=True):
        stats = summary(block)
        stats["period"] = label
        stats["start"] = block.index.min().date().isoformat()
        stats["end"] = block.index.max().date().isoformat()
        rows.append(stats)
    return pd.DataFrame(rows).set_index("period")


def cost_sensitivity(name: str, prices: pd.DataFrame, base_cost_bps: float) -> pd.DataFrame:
    """Show how strategy performance changes when trading costs are stressed."""
    rows = []
    for multiplier in [0.5, 1.0, 2.0, 4.0]:
        cost_bps = base_cost_bps * multiplier
        if name == "equity":
            result = equity_factor(prices, cost_bps=cost_bps)
        elif name == "stat-arb":
            result = statistical_arbitrage(prices, cost_bps=cost_bps)
        else:
            result = trend_volatility(prices, cost_bps=cost_bps)
        stats = summary(result["net"])
        stats["cost_bps"] = cost_bps
        rows.append(stats)
    return pd.DataFrame(rows).set_index("cost_bps")


def parameter_sensitivity(name: str, prices: pd.DataFrame) -> pd.DataFrame:
    """Run a small parameter grid to show how fragile each demo strategy is."""
    rows = []
    if name == "equity":
        grid = [
            ("lookback_days", lookback, equity_factor(prices, cost_bps=8, lookback=lookback))
            for lookback in [63, 126, 252]
        ]
    elif name == "stat-arb":
        grid = [
            (
                "residual_window_days",
                window,
                statistical_arbitrage(prices, cost_bps=10, residual_window=window),
            )
            for window in [63, 126, 252]
        ]
    else:
        grid = [
            ("target_volatility", target, trend_volatility(prices, target_volatility=target))
            for target in [0.05, 0.10, 0.15]
        ]

    for parameter, value, result in grid:
        stats = summary(result["net"])
        stats["parameter"] = parameter
        stats["value"] = value
        rows.append(stats)
    return pd.DataFrame(rows).set_index(["parameter", "value"])


def multiple_testing_note(name: str, sensitivity: pd.DataFrame) -> pd.DataFrame:
    """Summarize why Sharpe ratios need multiple-testing discipline."""
    best_sharpe = float(sensitivity["sharpe"].max())
    trials = int(len(sensitivity))
    return pd.DataFrame(
        {
            "project": [name],
            "tested_variants": [trials],
            "best_observed_sharpe": [best_sharpe],
            "interpretation": [
                "Treat as an optimistic selected Sharpe; apply deflated Sharpe or "
                "other multiple-testing controls before making investment claims."
            ],
        }
    )


def factor_exposure_template(name: str) -> pd.DataFrame:
    """Document factor and sector exposures required for real-data extensions."""
    rows = [
        ("market_beta", "Regress strategy returns on broad market returns."),
        ("size", "Estimate exposure to small-minus-large or market-cap buckets."),
        ("value", "Estimate exposure to value/growth factor returns."),
        ("momentum", "Estimate exposure to standard momentum factor returns."),
        ("sector", "Aggregate weights by point-in-time sector classification."),
    ]
    return pd.DataFrame(rows, columns=["exposure", "required_real_data_check"]).assign(
        project=name
    )


def signal_attribution_template(name: str) -> pd.DataFrame:
    """Document signal-level attribution required once component signals are stored."""
    if name == "equity":
        rows = [
            ("momentum", "Attribute PnL to lagged cross-sectional momentum ranks."),
            ("cost", "Separate alpha decay from turnover and borrow drag."),
        ]
    elif name == "stat-arb":
        rows = [
            ("market_residual", "Attribute PnL to residual mean-reversion signal."),
            ("cost", "Identify whether turnover overwhelms gross residual alpha."),
        ]
    else:
        rows = [
            ("trend", "Attribute PnL to positive and negative time-series trend bets."),
            ("vol_target", "Separate directional return from volatility scaling effect."),
        ]
    return pd.DataFrame(rows, columns=["signal_component", "attribution_question"])


def exposure_diagnostics(result: pd.DataFrame) -> pd.DataFrame:
    """Report simple implementation diagnostics from the backtest output."""
    return pd.DataFrame(
        {
            "mean_turnover": [float(result["turnover"].mean())],
            "max_turnover": [float(result["turnover"].max())],
            "total_cost": [float(result["cost"].sum())],
            "total_borrow": [float(result["borrow"].sum())],
            "net_minus_gross": [float(result["net"].sum() - result["gross"].sum())],
        }
    )


def capacity_curve(result: pd.DataFrame, capital_base: float = 10_000_000) -> pd.DataFrame:
    """Approximate capacity pressure by scaling observed costs with portfolio capital."""
    rows = []
    base_cost = float(result["cost"].sum())
    for scale in [1, 5, 10, 25, 50]:
        rows.append(
            {
                "capital": capital_base * scale,
                "scale": scale,
                "estimated_cost_drag": base_cost * scale,
                "annualized_cost_drag": base_cost * scale / max(len(result) / 252, 1e-9),
            }
        )
    return pd.DataFrame(rows).set_index("scale")


def write_project_report(name: str, result: pd.DataFrame, out_dir: Path) -> None:
    stats = summary(result["net"])
    report = f"""# {name} Research Report

## Objective

Evaluate the `{name}` strategy using synthetic data so the software pipeline can be tested
without paid market data.

## Headline Metrics

- Annual return: {stats["annual_return"]:.4f}
- Annual volatility: {stats["annual_vol"]:.4f}
- Sharpe ratio: {stats["sharpe"]:.4f}
- Max drawdown: {stats["max_drawdown"]:.4f}
- Observations: {stats["observations"]:.0f}

## Research Controls

- Signals are converted into positions before the return they earn.
- Backtests apply a one-bar execution lag.
- Transaction costs are charged through turnover.
- Short strategies include a borrow-cost field.
- Results use synthetic data and should be treated as pipeline validation, not investment evidence.

## Next Real-Data Checks

- Replace synthetic prices with point-in-time adjusted market data.
- Include delisted assets to reduce survivorship bias.
- Add point-in-time fundamentals and sector classifications.
- Add factor exposure reports for market, sector, size, value and momentum.
- Add signal-level performance attribution once component signals are stored.
- Add liquidity, borrow availability, and hard-to-borrow constraints.
- For futures or macro assets, model rolls, margin, collateral yield and exchange calendars.
- Apply deflated Sharpe or other multiple-testing controls before making investment claims.
"""
    (out_dir / f"{name}_report.md").write_text(report, encoding="utf-8")


def write_interview_readiness_checklist(out_dir: Path) -> None:
    checklist = """# Interview-Grade Extension Checklist

## Implemented in this repository

- Date-based train / validation / test walk-forward summaries.
- Cost sensitivity grids.
- Parameter sensitivity grids.
- Capacity curves.
- Aggregate performance attribution for gross return, costs, borrow and net return.
- Multiple-testing / deflated-Sharpe discussion notes.
- Factor and sector exposure templates.
- Signal attribution templates.
- FRED macro data extract for official public macro/market proxy series.
- Vendor adapter interface for future point-in-time data.

## Requires institutional vendor data

- Delisted securities and historical universe membership.
- Point-in-time fundamentals.
- Corporate actions and total-return adjustments.
- Point-in-time sector and industry classifications.
- Realistic liquidity, bid-ask spread and market-impact estimates.
- Borrow availability, recalls, hard-to-borrow fees and short-sale constraints.

## Requires futures-specific data

- Contract specifications.
- Roll schedules and roll yield.
- Margin requirements.
- Collateral yield.
- Exchange-specific calendars and holidays.

## Interview framing

Synthetic results are software validation, not investment evidence. The repository is
designed so the same research pipeline can be rerun with point-in-time vendor data when
that data becomes available.
"""
    (out_dir / "interview_readiness_checklist.md").write_text(checklist, encoding="utf-8")


def save_research_results(out_dir: str | Path = "results") -> pd.DataFrame:
    """Run all demo projects and save interview-ready tables into results/."""
    out_path = Path(out_dir)
    out_path.mkdir(parents=True, exist_ok=True)
    prices = synthetic_prices()

    base_costs = {"equity": 8.0, "stat-arb": 10.0, "trend": 4.0}
    summary_rows = []

    for name in PROJECTS:
        project_dir = out_path / name
        project_dir.mkdir(parents=True, exist_ok=True)
        result = run_project(name, prices)
        result.to_csv(project_dir / "backtest.csv")
        attribution(result).to_csv(project_dir / "attribution.csv")
        walk_forward_summary(result["net"]).to_csv(project_dir / "walk_forward.csv")
        cost_sensitivity(name, prices, base_costs[name]).to_csv(
            project_dir / "cost_sensitivity.csv"
        )
        sensitivity = parameter_sensitivity(name, prices)
        sensitivity.to_csv(project_dir / "parameter_sensitivity.csv")
        multiple_testing_note(name, sensitivity).to_csv(
            project_dir / "multiple_testing_note.csv", index=False
        )
        factor_exposure_template(name).to_csv(
            project_dir / "factor_exposure_template.csv", index=False
        )
        signal_attribution_template(name).to_csv(
            project_dir / "signal_attribution_template.csv", index=False
        )
        exposure_diagnostics(result).to_csv(project_dir / "exposure_diagnostics.csv", index=False)
        capacity_curve(result).to_csv(project_dir / "capacity_curve.csv")
        write_project_report(name, result, project_dir)
        row = summary(result["net"])
        row["project"] = name
        summary_rows.append(row)

    summary_table = pd.DataFrame(summary_rows).set_index("project")
    summary_table.to_csv(out_path / "summary.csv")
    write_interview_readiness_checklist(out_path)
    return summary_table
