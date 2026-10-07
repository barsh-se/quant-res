# Data

This folder contains optional real historical data extracts.

The repository still keeps synthetic data as the default because it is deterministic,
free, fast, and suitable for tests. Real market data is useful for research examples,
but it introduces vendor licensing, data revision, survivorship, corporate-action, and
point-in-time issues.

## FRED market data

`raw/fred_market_data.csv` is produced by:

```bash
python scripts/fetch_fred_data.py --output data/raw/fred_market_data.csv
```

The file contains public historical series downloaded from FRED, including equity index,
rates, commodity, FX, and credit-spread proxies. These are useful for macro/trend
research demonstrations, but they are not a complete institutional trading dataset.

For interview discussion, be explicit:

- FRED is an official public source.
- Some series are economic or index levels, not directly tradable total-return assets.
- Equity factor and statistical-arbitrage research still need point-in-time equity data,
  delistings, corporate actions, liquidity, and borrow data from a proper vendor.
