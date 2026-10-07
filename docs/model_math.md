# Mathematics and Intuition Behind the Models

This document explains the financial models used in the repository from first principles.
The goal is to make the code easier to defend in a quant interview: not only what the
strategy does, but why each calculation exists.

## 1. Data Model

The project represents market data as a pandas `DataFrame`.

- Rows are dates.
- Columns are assets.
- Values are prices, returns, signals, or portfolio weights.

If \(P_{i,t}\) is the price of asset \(i\) at time \(t\), the simple return is:

\[
r_{i,t} = \frac{P_{i,t}}{P_{i,t-1}} - 1
\]

In code this is:

```python
prices.pct_change()
```

The synthetic data generator creates assets with a shared market component and an
idiosyncratic component:

\[
r_{i,t} = \beta_i f_t + \epsilon_{i,t} + \mu_i
\]

where:

- \(f_t\) is a common market shock,
- \(\beta_i\) is each asset's sensitivity to that market shock,
- \(\epsilon_{i,t}\) is asset-specific noise,
- \(\mu_i\) is a small asset drift.

This is not investment evidence. It is a controlled test environment that lets the
research pipeline run without paid market data.

## 2. Cross-Sectional Standardization

Many quant equity strategies compare assets against each other on the same date.
This is called cross-sectional analysis.

For a raw signal \(x_{i,t}\), the cross-sectional z-score is:

\[
z_{i,t} = \frac{x_{i,t} - \bar{x}_t}{\sigma_t}
\]

where:

\[
\bar{x}_t = \frac{1}{N}\sum_{i=1}^{N}x_{i,t}
\]

and \(\sigma_t\) is the cross-sectional standard deviation across assets on date \(t\).

Intuition:

- Positive z-score: asset looks better than the average asset that day.
- Negative z-score: asset looks worse than the average asset that day.
- Clipping z-scores limits outliers so one extreme asset does not dominate the portfolio.

In code:

```python
x.sub(x.mean(axis=1), axis=0).div(x.std(axis=1), axis=0)
```

## 3. Momentum Signal

The equity factor strategy uses cross-sectional momentum.

The raw momentum signal is approximately:

\[
m_{i,t} = \frac{P_{i,t-s}}{P_{i,t-s-L}} - 1
\]

where:

- \(L\) is the lookback window,
- \(s\) is the skip period.

In the repository:

- lookback \(L = 126\) trading days,
- skip \(s = 21\) trading days.

The skip period avoids using the most recent month, which can contain short-term
reversal effects and microstructure noise.

Intuition:

- Stocks that performed well over the medium term may continue to outperform.
- Stocks that performed poorly may continue to underperform.
- The strategy ranks assets cross-sectionally, then goes long stronger assets and
  short weaker assets.

## 4. Residual-Return Statistical Arbitrage

The statistical arbitrage strategy removes broad market exposure before looking for
mean reversion.

For each asset, returns are modeled as:

\[
r_{i,t} = \alpha_i + \beta_i r_{m,t} + e_{i,t}
\]

where:

- \(r_{i,t}\) is asset return,
- \(r_{m,t}\) is market return,
- \(\beta_i\) is market sensitivity,
- \(e_{i,t}\) is the residual return.

The residual is:

\[
e_{i,t} = r_{i,t} - \left(\hat{\alpha}_i + \hat{\beta}_i r_{m,t}\right)
\]

The strategy then uses recent residual returns as a mean-reversion signal:

\[
s_{i,t} = -\frac{1}{K}\sum_{j=0}^{K-1} e_{i,t-j}
\]

The negative sign means:

- if residual returns were recently high, the model expects reversal and shorts the asset;
- if residual returns were recently low, the model expects rebound and buys the asset.

Intuition:

This is a simple version of relative-value stat arb. It tries to trade temporary
mispricings after removing common market movement.

Important caveat:

This strategy is turnover-heavy. Even if the signal has some predictive power, trading
costs can destroy it.

## 5. Trend Following and Volatility Targeting

The trend strategy uses time-series momentum.

A simplified trend signal is:

\[
s_{i,t} =
\begin{cases}
+1 & \text{if recent average return is positive} \\
-1 & \text{if recent average return is negative}
\end{cases}
\]

In code, recent average return is estimated with a rolling window:

```python
r.rolling(126).mean()
```

Intuition:

- If an asset has been trending upward, hold a long position.
- If an asset has been trending downward, hold a short position.

The strategy then scales exposure to target a chosen annualized volatility:

\[
\lambda_t = \frac{\sigma^*}{\hat{\sigma}_t}
\]

where:

- \(\lambda_t\) is the exposure multiplier,
- \(\sigma^*\) is target volatility,
- \(\hat{\sigma}_t\) is estimated realized volatility.

Annualized volatility is estimated as:

\[
\hat{\sigma}_t = \sqrt{252} \cdot \text{daily volatility}
\]

The code shifts the volatility estimate by one day:

```python
scale.shift(1)
```

That avoids using today's realized return to decide today's position.

## 6. Dollar-Neutral Portfolio Construction

The dollar-neutral portfolio converts signals into long and short weights.

First, signals are centered:

\[
\tilde{s}_{i,t} = s_{i,t} - \bar{s}_t
\]

Then weights are normalized:

\[
w_{i,t} = \frac{\tilde{s}_{i,t}}{\sum_j |\tilde{s}_{j,t}|}
\]

This gives approximately:

\[
\sum_i w_{i,t} = 0
\]

and:

\[
\sum_i |w_{i,t}| = 1
\]

Intuition:

- Long positions are funded by short positions.
- The strategy is less dependent on the whole market rising.
- Performance comes more from relative ranking than market direction.

## 7. Optimization Model

The repository includes a simplified optimizer:

\[
\min_w -s^\top w + \lambda w^\top \Sigma w
\]

where:

- \(s\) is the signal vector,
- \(w\) is the portfolio weight vector,
- \(\Sigma\) is the covariance matrix,
- \(\lambda\) is risk aversion.

The first term rewards alignment with the signal. The second term penalizes portfolio
risk.

The optimizer includes:

- position bounds,
- dollar-neutral constraint,
- covariance-aware risk penalty.

Intuition:

This asks: "How do I maximize exposure to my forecast while controlling risk?"

## 8. Covariance Shrinkage

The covariance matrix estimates how assets move together.

The sample covariance can be noisy, especially when:

- there are many assets,
- the history is short,
- correlations change over time.

Ledoit-Wolf shrinkage blends the noisy sample covariance with a more stable target:

\[
\Sigma_{\text{shrink}} = \delta F + (1-\delta)S
\]

where:

- \(S\) is the sample covariance,
- \(F\) is a structured target,
- \(\delta\) is the shrinkage intensity.

Intuition:

Shrinkage sacrifices a little flexibility for more stable risk estimates.

## 9. PCA Risk Model

Principal component analysis finds common factors in returns.

Returns can be approximated as:

\[
R \approx U S V^\top
\]

where:

- \(U S\) are factor scores through time,
- \(V^\top\) contains asset loadings.

Intuition:

PCA asks: "What hidden common movements explain many asset returns?"

In a real portfolio, PCA can help identify unwanted concentration in common risk factors.

## 10. Backtesting With Execution Lag

The backtest uses:

\[
\text{gross return}_t = \sum_i w_{i,t-1} r_{i,t}
\]

The key point is \(w_{i,t-1}\), not \(w_{i,t}\).

Intuition:

You cannot know today's close-to-close return before setting today's position. Using
lagged weights helps avoid look-ahead bias.

## 11. Transaction Costs and Turnover

Turnover is:

\[
\text{turnover}_t = \sum_i |w_{i,t} - w_{i,t-1}|
\]

Transaction cost is:

\[
\text{cost}_t = \text{turnover}_t \cdot \frac{\text{cost bps}}{10{,}000}
\]

Borrow cost on short positions is approximated as:

\[
\text{borrow}_t =
\left(\sum_i |w_{i,t-1}| \mathbb{1}_{w_{i,t-1}<0}\right)
\cdot \frac{\text{borrow bps}}{10{,}000}
\cdot \frac{1}{252}
\]

Intuition:

High-turnover strategies need stronger signals because they pay more in trading costs.

## 12. Performance Metrics

Annual return:

\[
\left(\prod_t (1+r_t)\right)^{252/T} - 1
\]

Annual volatility:

\[
\sigma_{\text{annual}} = \sqrt{252} \cdot \sigma_{\text{daily}}
\]

Sharpe ratio:

\[
\text{Sharpe} = \frac{\bar{r}_{\text{daily}}}{\sigma_{\text{daily}}}\sqrt{252}
\]

Max drawdown:

\[
\min_t \left(\frac{W_t}{\max_{\tau \le t} W_\tau} - 1\right)
\]

where \(W_t\) is cumulative wealth.

Intuition:

- Annual return measures growth.
- Volatility measures instability.
- Sharpe measures return per unit of risk.
- Drawdown measures peak-to-trough pain.

## 13. Research Caveats

The repository demonstrates research engineering, not a live trading strategy.

Important missing real-world items:

- point-in-time data,
- delisted securities,
- corporate actions,
- borrow availability,
- hard-to-borrow constraints,
- liquidity and market impact,
- futures rolls,
- tax effects,
- exchange calendars,
- multiple-testing controls.

The intended data hierarchy is:

1. synthetic data for deterministic tests and software validation;
2. FRED data for official public macro and market proxy series;
3. a vendor adapter for point-in-time institutional equity, futures, liquidity, and
   borrow data.

The project intentionally does not use Yahoo Finance or `yfinance`, because those
sources do not solve the institutional point-in-time data issues this project is
designed to highlight.

These are exactly the issues that separate a polished interview project from a
production trading system.
