from __future__ import annotations

import argparse

from .analytics import summary
from .data import synthetic_prices
from .projects import equity_factor, statistical_arbitrage, trend_volatility


def main() -> None:
    p = argparse.ArgumentParser()
    p.add_argument("project", choices=["equity", "stat-arb", "trend"])
    p.add_argument("--assets", type=int, default=40)
    args = p.parse_args()
    prices = synthetic_prices(args.assets)
    f = {"equity": equity_factor, "stat-arb": statistical_arbitrage, "trend": trend_volatility}[args.project]
    print(summary(f(prices)["net"]))


if __name__ == "__main__":
    main()
