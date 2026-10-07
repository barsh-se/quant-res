# trend Research Report

## Objective

Evaluate the `trend` strategy using synthetic data so the software pipeline can be tested
without paid market data.

## Headline Metrics

- Annual return: 0.1568
- Annual volatility: 0.0249
- Sharpe ratio: 5.8720
- Max drawdown: -0.0194
- Observations: 756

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
