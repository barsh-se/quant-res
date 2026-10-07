from __future__ import annotations

import argparse
from io import StringIO
from pathlib import Path
from urllib.request import urlopen

import pandas as pd

FRED_SERIES = {
    "SP500": "S&P 500 index level",
    "DGS10": "10-year Treasury constant maturity rate",
    "DCOILWTICO": "WTI crude oil spot price",
    "DEXUSEU": "U.S. dollar to euro exchange rate",
    "BAMLH0A0HYM2": "ICE BofA U.S. high yield option-adjusted spread",
}


def fetch_fred_series(series_id: str) -> pd.DataFrame:
    url = f"https://fred.stlouisfed.org/graph/fredgraph.csv?id={series_id}"
    with urlopen(url, timeout=30) as response:
        csv_text = response.read().decode("utf-8")
    data = pd.read_csv(StringIO(csv_text), parse_dates=["observation_date"])
    data = data.rename(columns={"observation_date": "date", series_id: series_id.lower()})
    data[series_id.lower()] = pd.to_numeric(data[series_id.lower()], errors="coerce")
    return data.set_index("date")


def fetch_fred_dataset() -> pd.DataFrame:
    frames = [fetch_fred_series(series_id) for series_id in FRED_SERIES]
    data = pd.concat(frames, axis=1, sort=True).sort_index()
    data = data.loc["2000-01-01":]
    return data.ffill().dropna(how="all")


def main() -> None:
    parser = argparse.ArgumentParser(description="Download public historical data from FRED.")
    parser.add_argument("--output", default="data/raw/fred_market_data.csv")
    args = parser.parse_args()

    output = Path(args.output)
    output.parent.mkdir(parents=True, exist_ok=True)
    data = fetch_fred_dataset()
    data.to_csv(output, index_label="date")

    metadata = output.with_suffix(".metadata.md")
    lines = ["# FRED Data Extract", "", "Downloaded series:", ""]
    lines.extend(
        f"- `{series_id}`: {description}" for series_id, description in FRED_SERIES.items()
    )
    lines.extend(
        [
            "",
            "Source: Federal Reserve Economic Data (FRED), Federal Reserve Bank of St. Louis.",
            "Use this extract for reproducible research demonstrations, not as live trading data.",
        ]
    )
    metadata.write_text("\n".join(lines) + "\n", encoding="utf-8")

    print(f"Saved {len(data):,} rows and {len(data.columns)} series to {output}")


if __name__ == "__main__":
    main()
