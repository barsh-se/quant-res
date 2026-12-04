from __future__ import annotations

import argparse
from pathlib import Path

import yaml

from .adapters import load_price_csv
from .analytics import summary
from .data import load_fred_proxy_prices, synthetic_prices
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
        "--source",
        choices=["synthetic", "fred", "csv"],
        help="Override the data source in the YAML configuration.",
    )
    p.add_argument("--data-path", help="CSV path for the fred or csv data source.")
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

    source = args.source or str(data_cfg.get("source", "synthetic"))
    data_path = args.data_path or data_cfg.get("path")
    if source == "fred":
        path = str(data_path or "data/raw/fred_market_data.csv")
        prices = load_fred_proxy_prices(path)
        if args.project != "trend":
            p.error("The FRED proxy source is intended for the trend project.")
    elif source == "csv":
        if not data_path:
            p.error("--data-path or data.path is required for source=csv.")
        prices = load_price_csv(str(data_path))
    else:
        prices = synthetic_prices(
            n_assets=args.assets,
            n_days=args.days,
            seed=int(data_cfg.get("seed", 7)),
        )

    execution_lag = int(backtest_cfg.get("execution_lag_bars", 1))

    if args.project == "equity":
        result = equity_factor(
            prices,
            cost_bps=float(backtest_cfg.get("equity_cost_bps", 8)),
            borrow_bps=float(backtest_cfg.get("equity_borrow_bps", 30)),
            risk_aversion=float(risk_cfg.get("risk_aversion", 5.0)),
            turnover_penalty=float(risk_cfg.get("turnover_penalty", 0.002)),
            max_weight=float(risk_cfg.get("max_position", 0.10)),
            execution_lag_bars=execution_lag,
        )
    elif args.project == "stat-arb":
        result = statistical_arbitrage(
            prices,
            cost_bps=float(backtest_cfg.get("stat_arb_cost_bps", 10)),
            borrow_bps=float(backtest_cfg.get("stat_arb_borrow_bps", 60)),
            execution_lag_bars=execution_lag,
        )
    else:
        result = trend_volatility(
            prices,
            cost_bps=float(backtest_cfg.get("futures_cost_bps", 4)),
            target_volatility=float(risk_cfg.get("target_volatility", 0.10)),
            execution_lag_bars=execution_lag,
        )

    print(summary(result["net"]))


if __name__ == "__main__":
    main()
