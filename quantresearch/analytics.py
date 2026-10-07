from __future__ import annotations

import numpy as np
import pandas as pd


def summary(pnl: pd.Series) -> dict[str, float]:
    pnl = pnl.fillna(0)
    wealth = (1 + pnl).cumprod()
    years = len(pnl) / 252
    vol = pnl.std() * np.sqrt(252)
    sharpe = pnl.mean() / pnl.std() * np.sqrt(252) if pnl.std() else 0
    dd = wealth / wealth.cummax() - 1
    return {
        "annual_return": float(wealth.iloc[-1] ** (1 / max(years, 1e-9)) - 1),
        "annual_vol": float(vol),
        "sharpe": float(sharpe),
        "max_drawdown": float(dd.min()),
        "observations": float(len(pnl)),
    }


def attribution(result: pd.DataFrame) -> pd.DataFrame:
    return result[["gross", "cost", "borrow", "net", "turnover"]].sum().to_frame("total")
