from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Protocol

import pandas as pd

from .data import clean_prices


@dataclass(frozen=True)
class MarketDataBundle:
    """Canonical research data container returned by data providers."""

    prices: pd.DataFrame
    metadata: pd.DataFrame | None = None
    liquidity: pd.DataFrame | None = None
    borrow: pd.DataFrame | None = None


class MarketDataProvider(Protocol):
    """Interface for institutional data adapters.

    A production adapter should return point-in-time data. For equities, that means
    prices should be aligned with listing dates, delistings, corporate actions,
    liquidity, sector classifications, and borrow availability as known at the time.
    """

    def load(self) -> MarketDataBundle:
        """Load market data in the canonical format used by the research package."""


class CsvPriceProvider:
    """Simple local CSV adapter for vendor-exported adjusted price files."""

    def __init__(self, path: str | Path) -> None:
        self.path = Path(path)

    def load(self) -> MarketDataBundle:
        return MarketDataBundle(prices=load_price_csv(self.path))


def load_price_csv(path: str | Path) -> pd.DataFrame:
    """Load a vendor-style CSV into the canonical price DataFrame used by the package.

    Expected format:
    - one date column named date
    - one column per asset containing adjusted close prices

    Production research should use a `MarketDataProvider` implementation that includes
    point-in-time delistings, corporate actions, liquidity, and borrow data.
    """
    raw = pd.read_csv(path, parse_dates=["date"])
    if "date" not in raw:
        raise ValueError("CSV must include a date column.")
    prices = raw.set_index("date").sort_index()
    return clean_prices(prices)
