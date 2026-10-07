from __future__ import annotations

import argparse
from pathlib import Path

import yaml

from .analytics import summary
from .data import synthetic_prices
from .projects import equity_factor, statistical_arbitrage, trend_volatility


def load_config(path: str | None) -> dict:
    if path is None:
        return {}
    with Path(path).open("r", encoding="utf-8") as f:
        return yaml.safe_load(f) or {}


def main() -> None:
    p = argparse.ArgumentParser()
    p.add_argument("project", choices=["equity", "stat-arb", "trend"])
    p.add_argument("--assets", type=int, default=40)
    p.add_argument("--days", type=int, default=756)
    p.add_argument(
        "--config",
        type=str,
        help="Optional YAML config with data, cost, and risk settings.",
    )
    args = p.parse_args()

    cfg = load_config(args.config)
    data_cfg = cfg.get("data", {})
    backtest_cfg = cfg.get("backtest", {})
    risk_cfg = cfg.get("risk", {})

    prices = synthetic_prices(
        n_assets=args.assets,
        n_days=args.days,
        seed=int(data_cfg.get("seed", 7)),
    )

    if args.project == "equity":
        result = equity_factor(
            prices,
            cost_bps=float(backtest_cfg.get("equity_cost_bps", 8)),
            borrow_bps=float(backtest_cfg.get("borrow_bps", 30)),
        )
    elif args.project == "stat-arb":
        result = statistical_arbitrage(
            prices,
            cost_bps=float(backtest_cfg.get("stat_arb_cost_bps", 10)),
            borrow_bps=float(backtest_cfg.get("borrow_bps", 60)),
        )
    else:
        result = trend_volatility(
            prices,
            cost_bps=float(backtest_cfg.get("futures_cost_bps", 4)),
            target_volatility=float(risk_cfg.get("target_volatility", 0.10)),
        )

    print(summary(result["net"]))


if __name__ == "__main__":
    main()
