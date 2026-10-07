from __future__ import annotations

from pathlib import Path

import pandas as pd

from .data import clean_prices


def load_price_csv(path: str | Path) -> pd.DataFrame:
    """Load a vendor-style CSV into the canonical price DataFrame used by the package.

    Expected format:
    - one date column named date
    - one column per asset containing adjusted close prices

    Production research should replace this lightweight adapter with a point-in-time
    vendor adapter that includes delistings, corporate actions, liquidity, and borrow data.
    """
    raw = pd.read_csv(path, parse_dates=["date"])
    if "date" not in raw:
        raise ValueError("CSV must include a date column.")
    prices = raw.set_index("date").sort_index()
    return clean_prices(prices)
