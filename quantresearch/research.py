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
- Add liquidity, borrow availability, and hard-to-borrow constraints.
- For futures or macro assets, model rolls, collateral return, margin, and exchange calendars.
"""
    (out_dir / f"{name}_report.md").write_text(report, encoding="utf-8")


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
        exposure_diagnostics(result).to_csv(project_dir / "exposure_diagnostics.csv", index=False)
        capacity_curve(result).to_csv(project_dir / "capacity_curve.csv")
        write_project_report(name, result, project_dir)
        row = summary(result["net"])
        row["project"] = name
        summary_rows.append(row)

    summary_table = pd.DataFrame(summary_rows).set_index("project")
    summary_table.to_csv(out_path / "summary.csv")
    return summary_table
