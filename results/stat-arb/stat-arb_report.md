# stat-arb research notes

## Question

How does the `stat-arb` specification behave after execution lag, turnover costs and
short-borrow charges in a deterministic test environment?

## Headline metrics

- Annual return: -0.1811
- Annual volatility: 0.0339
- Sharpe ratio: -5.8655
- Maximum drawdown: -0.4522
- Observations: 756

## Reading the result

The synthetic run checks the implementation and diagnostics. It does not support a claim
about live profitability. The nested walk-forward table, component attribution, factor
regression, cost stress and capacity assumptions provide the useful evidence here.
