# equity research notes

## Question

How does the `equity` specification behave after execution lag, turnover costs and
short-borrow charges in a deterministic test environment?

## Headline metrics

- Annual return: 0.0373
- Annual volatility: 0.0299
- Sharpe ratio: 1.2426
- Maximum drawdown: -0.0366
- Observations: 756

## Reading the result

The synthetic run checks the implementation and diagnostics. It does not support a claim
about live profitability. The nested walk-forward table, component attribution, factor
regression, cost stress and capacity assumptions provide the useful evidence here.
