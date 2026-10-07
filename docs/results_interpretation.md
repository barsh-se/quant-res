# Detailed Interpretation of Results

This document interprets the generated results in the `results/` folder. The numbers
come from synthetic data, so they should be read as evidence that the research pipeline
works, not as evidence that the strategies will make money on live capital.

## 1. Headline Summary

The top-level file `results/summary.csv` compares all three strategies.

| Strategy | Annual Return | Annual Volatility | Sharpe | Max Drawdown | Observations |
|---|---:|---:|---:|---:|---:|
| Equity factor | 67.88% | 3.93% | 13.21 | -0.53% | 756 |
| Stat arb | -14.44% | 3.41% | -4.55 | -37.56% | 756 |
| Trend | 15.68% | 2.49% | 5.87 | -1.94% | 756 |

The equity factor and trend strategies look strong in this synthetic data environment.
The statistical arbitrage strategy performs poorly after costs.

The Sharpe ratios for equity and trend are extremely high. In real market data, this
would deserve skepticism. Here, the correct interpretation is that the synthetic data
generating process is favorable to these models and the software pipeline is functioning.

## 2. Equity Factor Portfolio

The equity factor strategy uses cross-sectional momentum, dollar-neutral weights,
transaction costs, and borrow costs.

### Full-Period Result

- Annual return: 67.88%
- Annual volatility: 3.93%
- Sharpe ratio: 13.21
- Max drawdown: -0.53%

This is an unusually smooth result. The strategy is benefiting from the synthetic data
having persistent medium-term structure. Because the data is simulated, this should not
be interpreted as a realistic live Sharpe ratio.

### Walk-Forward Result

| Period | Annual Return | Annual Volatility | Sharpe | Max Drawdown |
|---|---:|---:|---:|---:|
| Train | 27.27% | 3.28% | 7.38 | -0.42% |
| Validation | 91.64% | 3.84% | 16.97 | -0.44% |
| Test | 94.01% | 4.04% | 16.43 | -0.53% |

The strategy performs in all three periods. The validation and test periods are stronger
than the train period. In a real research project, this would be encouraging, but it
would also raise questions:

- Is the synthetic process too easy?
- Is the signal accidentally aligned with the data generator?
- Would the effect survive real costs, sector neutrality, and realistic universe changes?

### Cost Sensitivity

| Cost Assumption | Annual Return | Sharpe |
|---:|---:|---:|
| 4 bps | 68.65% | 13.31 |
| 8 bps | 67.88% | 13.21 |
| 16 bps | 66.37% | 13.01 |
| 32 bps | 63.37% | 12.61 |

The strategy remains profitable even when transaction costs are quadrupled from 8 bps
to 32 bps. That suggests the synthetic signal is not purely a cost illusion.

### Attribution and Diagnostics

- Gross return sum: 1.5892
- Cost sum: 0.0273
- Borrow sum: 0.0036
- Net return sum: 1.5582
- Total turnover: 34.15
- Mean turnover: 0.0452

Trading costs reduce performance, but they do not dominate it. Turnover is moderate
relative to the statistical arbitrage strategy.

### Interpretation

This is the strongest result in the project. It demonstrates:

- cross-sectional signal construction,
- market-neutral portfolio construction,
- cost-aware backtesting,
- walk-forward reporting,
- cost robustness.

For an interview, the right way to present it is:

"The synthetic demonstration shows the equity pipeline works and that the implementation
handles lagging, costs, and diagnostics. The next step would be to test this on
point-in-time equity data with sector controls, delistings, and liquidity constraints."

## 3. Residual-Return Statistical Arbitrage

The stat-arb strategy removes market exposure using rolling regression residuals, then
trades short-term residual mean reversion.

### Full-Period Result

- Annual return: -14.44%
- Annual volatility: 3.41%
- Sharpe ratio: -4.55
- Max drawdown: -37.56%

This strategy loses money in the synthetic test. That is not necessarily a failure of
the repository. It is useful because it shows the framework can report weak strategies
honestly.

### Walk-Forward Result

| Period | Annual Return | Annual Volatility | Sharpe | Max Drawdown |
|---|---:|---:|---:|---:|
| Train | -9.33% | 2.82% | -3.46 | -9.59% |
| Validation | -19.35% | 3.57% | -6.01 | -19.21% |
| Test | -14.34% | 3.75% | -4.11 | -14.46% |

The strategy loses across train, validation, and test. This suggests the issue is not
confined to one unlucky period.

### Cost Sensitivity

| Cost Assumption | Annual Return | Sharpe | Max Drawdown |
|---:|---:|---:|---:|
| 5 bps | -8.56% | -2.60 | -24.47% |
| 10 bps | -14.44% | -4.55 | -37.56% |
| 20 bps | -25.08% | -8.39 | -57.95% |
| 40 bps | -42.58% | -15.32 | -81.07% |

The strategy is very sensitive to costs. As costs rise, drawdowns become severe.

### Attribution and Diagnostics

- Gross return sum: -0.0602
- Cost sum: 0.3982
- Borrow sum: 0.0075
- Net return sum: -0.4659
- Total turnover: 398.18
- Mean turnover: 0.5267

This is the key finding: turnover is extremely high. The strategy does not generate
enough gross alpha to pay for its trading.

### Interpretation

The stat-arb result is a realistic lesson. A naive mean-reversion signal may look
intellectually appealing, but implementation costs can make it unattractive.

For an interview, this is actually valuable. You can say:

"I included a strategy that fails after costs because real research is not only about
finding good-looking backtests. The diagnostic shows that turnover and transaction
costs destroy the residual mean-reversion signal in this setup."

Potential improvements:

- trade only stronger residual dislocations,
- add no-trade bands,
- reduce rebalance frequency,
- add liquidity filters,
- estimate stock-specific transaction costs,
- include sector or PCA residualization,
- test alternative holding periods.

## 4. Trend and Volatility-Targeting Portfolio

The trend strategy uses rolling average returns to determine long/short direction and
then scales exposure to target volatility.

### Full-Period Result

- Annual return: 15.68%
- Annual volatility: 2.49%
- Sharpe ratio: 5.87
- Max drawdown: -1.94%

This is strong and smoother than one should expect from real markets. The synthetic
data likely contains persistent structure that trend following can exploit.

### Walk-Forward Result

| Period | Annual Return | Annual Volatility | Sharpe | Max Drawdown |
|---|---:|---:|---:|---:|
| Train | 11.06% | 3.03% | 3.48 | -1.94% |
| Validation | 16.40% | 1.77% | 8.58 | -0.35% |
| Test | 19.73% | 2.48% | 7.27 | -0.68% |

The strategy is positive in every period and improves in validation/test. In real
research, this would need to be tested across many asset classes, regimes, and futures
contracts.

### Cost Sensitivity

| Cost Assumption | Annual Return | Sharpe |
|---:|---:|---:|
| 2 bps | 15.78% | 5.91 |
| 4 bps | 15.68% | 5.87 |
| 8 bps | 15.46% | 5.80 |
| 16 bps | 15.04% | 5.64 |

The strategy is not very sensitive to trading costs. This is because turnover is low.

### Attribution and Diagnostics

- Gross return sum: 0.4435
- Cost sum: 0.0056
- Borrow sum: 0.0000
- Net return sum: 0.4379
- Total turnover: 13.88
- Mean turnover: 0.0184

This is a low-turnover strategy. Costs have very little impact compared with stat arb.

### Interpretation

The trend strategy demonstrates:

- time-series signal construction,
- rolling statistics,
- volatility targeting,
- lower-turnover implementation,
- robust cost sensitivity.

For an interview, the best framing is:

"The trend project shows how to build a dynamic risk allocation system rather than a
single-stock alpha model. The key control is volatility targeting, which scales
exposure based only on lagged realized risk."

## 5. Cross-Strategy Comparison

The three projects demonstrate different research lessons.

| Strategy | Main Lesson |
|---|---|
| Equity factor | Strong synthetic cross-sectional signal; moderate turnover; costs manageable. |
| Stat arb | High turnover can destroy a plausible signal. |
| Trend | Low turnover and volatility targeting create smoother implementation. |

The most important comparison is between stat arb and trend:

- stat arb turns over 398.18 units and loses heavily after costs;
- trend turns over 13.88 units and keeps most of its gross return.

That difference is central to real quant research. A strategy is not just a signal. It
is a signal plus portfolio construction plus trading cost reality.

## 6. What These Results Demonstrate in an Interview

The repository demonstrates that you can:

- formulate different types of quant problems,
- implement signals in Python,
- build portfolio weights,
- avoid look-ahead bias,
- model transaction costs and borrow costs,
- run backtests,
- perform walk-forward evaluation,
- stress-test cost assumptions,
- interpret both successful and unsuccessful strategies,
- communicate results clearly.

The stat-arb failure is especially useful because it shows research maturity. A beginner
often tries to hide bad results. A credible quant explains why a strategy failed and
what the next diagnostic would be.

## 7. Limitations

These results are generated from synthetic data. They do not prove live profitability.

Missing real-world features include:

- point-in-time security membership,
- delisted stocks,
- corporate actions,
- sector and industry neutrality,
- realistic spread and market impact,
- borrow availability,
- hard-to-borrow fees,
- futures contract rolls,
- margin and collateral yield,
- parameter selection discipline,
- multiple-testing adjustment.

The correct conclusion is:

"The project is a software and research-process demonstration. The next stage is to
replace synthetic data with point-in-time market data and repeat the same diagnostics."

The data plan is deliberately narrow: synthetic data for deterministic tests, FRED for
official public macro data where available, and a vendor adapter for institutional data.
Yahoo Finance and `yfinance` are intentionally excluded from the project direction.
