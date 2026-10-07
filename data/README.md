# Data

This folder contains optional real historical data extracts.

The repository follows a strict data policy:

1. Synthetic data remains the default for tests and demos because it is deterministic,
   free, fast, and suitable for continuous integration.
2. FRED is used for official public macro and market proxy series where available.
3. Institutional equity/stat-arb research should use the vendor adapter interface in
   `quantresearch/adapters.py`.

The project intentionally does not use Yahoo Finance or `yfinance`.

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
