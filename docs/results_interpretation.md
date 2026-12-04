# Reading the generated results

Run the research pack before using this document:

```bash
python -m research.run_research --output results
```

The command regenerates every table and chart from the current code. This matters because
the result files should never outlive the assumptions that produced them.

## Synthetic studies

The equity, residual mean-reversion and trend folders use deterministic simulated prices.
Their role is to expose implementation behaviour:

- whether signals respect time ordering;
- whether optimization satisfies risk constraints;
- whether turnover and costs reconcile with net return;
- which parameter the historical validation block selects;
- how component returns and factor coefficients change across specifications.

Do not compare synthetic Sharpe ratios with live strategies. The generator does not model
universe entry and exit, corporate actions, crowding, borrow recalls or market impact.

In the current deterministic run, the full-period synthetic Sharpes are approximately
1.24 for equity, -5.87 for residual mean reversion and 0.28 for trend. The equity result
looks stronger over the full sample, but its untouched test folds contain two positive
periods and one negative period. Its Newey–West statistic is about 1.56, and its deflated
Sharpe probability is about 0.69 after the small parameter grid. That evidence remains
mixed rather than conclusive; it shows why a full-period summary needs fold-level context.

## Nested walk-forward tables

`walk_forward.csv` provides the most useful synthetic diagnostic. Read it fold by fold:

1. Confirm that training, validation and test endpoints increase through time.
2. Check whether the selected parameter changes across folds.
3. Compare validation Sharpe with the following test Sharpe.
4. Look for performance concentrated in one fold.
5. Use `walk_forward_returns.csv` for aggregate out-of-sample statistics.

A large validation-to-test deterioration points to parameter instability or selection
noise. Stable parameter choices do not prove robustness, but unstable choices identify a
problem quickly.

## Component attribution

`signal_attribution.csv` reruns each component as a standalone strategy. For equities, it
separates momentum, reversal and low-volatility returns. This table helps distinguish a
genuinely diversified combination from one dominated by a single component.

The standalone component portfolios do not sum exactly to the optimized combined
portfolio. Optimization changes weights jointly through covariance and turnover terms.
Treat the table as a controlled comparison rather than an additive PnL decomposition.

## Factor exposure

`factor_exposures.csv` regresses strategy returns on the synthetic market return and
style-mimicking component portfolios. A large coefficient suggests that a strategy label
may hide a familiar exposure. The intercept remains descriptive because the synthetic
sample does not support an investment claim.

## Costs and capacity

`cost_sensitivity.csv` reruns each strategy at several linear cost assumptions.
`capacity_curve.csv` then combines mean turnover with assumed daily volume and a
square-root impact rule.

The capacity table deliberately records every assumption. Until real security-level
volume and spread data replace those assumptions, use it to understand direction and
sensitivity, not to quote a capital limit.

## Statistical diagnostics

`statistical_diagnostics.csv` reports:

- a Newey–West mean-return statistic;
- probabilistic Sharpe;
- deflated Sharpe probability after the tested parameter count.

These measures help separate a strong-looking selected result from a stable out-of-sample
result. They do not compensate for survivorship bias, incorrect timestamps or omitted
costs.

## FRED trend study

`results/fred-trend/` runs the trend pipeline on public macro proxies. Read this section
more seriously than the synthetic performance, but keep the construction limits in view.
The Treasury and credit series use duration approximations, and the study omits futures
rolls, financing and collateral returns.

The useful questions are:

- Does performance persist across early, middle and late periods?
- Does the result depend on one proxy?
- Do costs matter at the observed turnover?
- Do rate or spread approximations dominate the portfolio?
- Would proper futures total returns change the conclusion?

The current FRED proxy run is roughly flat on an annualized basis and reaches a drawdown
of about 38%. This is a useful negative result. The simple trend specification does not
extract a robust return from these proxies, and the duration approximations may contribute
materially to the path. The next useful experiment would isolate each proxy and replace
the rate and spread approximations with proper total-return series.

## Overall conclusion

The repository now separates software checks from public-data evidence. The synthetic
studies test the machinery; the FRED study exercises a real-data route with visible
assumptions. A full equity or futures conclusion still requires point-in-time,
asset-specific data and a research protocol fixed before final holdout evaluation.
