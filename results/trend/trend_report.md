# trend research notes

## Question

How does the `trend` specification behave after execution lag, turnover costs and
short-borrow charges in a deterministic test environment?

## Headline metrics

- Annual return: 0.0210
- Annual volatility: 0.0895
- Sharpe ratio: 0.2774
- Maximum drawdown: -0.1707
- Observations: 756

## Reading the result

The synthetic run checks the implementation and diagnostics. It does not support a claim
about live profitability. The nested walk-forward table, component attribution, factor
regression, cost stress and capacity assumptions provide the useful evidence here.
