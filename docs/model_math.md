# Model mathematics and research rationale

## 1. Return and information timing

For asset (i), the simple return is

\[
r_{i,t}=\frac{P_{i,t}}{P_{i,t-1}}-1.
\]

Signals formed at date (t) earn returns from (t+1) onward. The backtest enforces this
with an execution lag. This convention prevents a signal from earning the same return
used to construct it.

The synthetic generator combines a common shock, asset-specific noise and a weak
time-varying latent component. It avoids a permanent asset-level drift because that would
make cross-sectional momentum unrealistically easy.

## 2. Cross-sectional signals

For a raw characteristic (x_{i,t}), the cross-sectional z-score is

\[
z_{i,t}=\frac{x_{i,t}-\bar{x}_t}{s_t}.
\]

The code clips extreme z-scores to limit the effect of one unusual observation.

The equity forecast combines three components:

\[
\alpha_{i,t}=0.50z^{mom}_{i,t}+0.15z^{rev}_{i,t}+0.35z^{lowvol}_{i,t}.
\]

- Momentum measures the return over a medium horizon while skipping the latest month.
- Reversal takes the negative recent return.
- Low volatility ranks assets by negative trailing realized volatility.

The fixed combination keeps the synthetic demonstration understandable. A real study
would estimate or validate combination weights only inside historical training periods.

## 3. Residual mean reversion

The relative-value model estimates

\[
r_{i,t}=a_i+b_i r_{m,t}+e_{i,t}
\]

with a rolling window that ends before the residual observation. The signal takes the
negative recent mean residual:

\[
s_{i,t}=-\frac{1}{K}\sum_{j=0}^{K-1}e_{i,t-j}.
\]

This specification asks whether an asset-specific move reverses after removing a broad
market component. High turnover often overwhelms weak mean reversion, so the cost stress
forms part of the research question.

## 4. Multi-horizon trend

For each horizon (h), the model calculates

\[
d_{i,t}^{(h)}=\operatorname{sign}\left(\frac{1}{h}\sum_{j=0}^{h-1}r_{i,t-j}\right).
\]

The combined direction averages short, medium and long horizons. Using several horizons
reduces dependence on one arbitrary lookback.

## 5. Shrinkage covariance

The sample covariance matrix becomes unstable when the universe is large relative to the
history. Ledoit–Wolf shrinkage combines the sample estimate (S) with a structured
target (F):

\[
\hat\Sigma=\delta F+(1-\delta)S.
\]

The rolling optimizer fits this matrix only to trailing returns. Shrinkage reduces
estimation noise and improves numerical stability.

## 6. Portfolio optimization

At each rebalance, the equity portfolio minimizes

\[
-\alpha_t^\top w
+\lambda w^\top\hat\Sigma_t w
+\gamma\lVert w-w_{t-1}\rVert_2^2,
\]

subject to

\[
\mathbf{1}^\top w=0,
\qquad \lVert w\rVert_1\leq G,
\qquad |w_i|\leq w_{max}.
\]

The terms represent forecast reward, variance penalty and a quadratic turnover penalty.
The solver enforces dollar neutrality and position bounds, then scales any excess gross
exposure while preserving neutrality. An analytical gradient keeps repeated runs
deterministic.

## 7. Volatility targeting

Portfolio return under lagged weights is

\[
r_{p,t}=w_{t-1}^\top r_t.
\]

The model estimates trailing annualized portfolio volatility and applies

\[
k_t=\min\left(k_{max},\frac{\sigma^*}{\hat\sigma_{p,t}}\right).
\]

The code lags this multiplier again before applying it. This prevents the current return
from setting the exposure that earns that return.

## 8. Costs and borrow

Turnover is

\[
T_t=\sum_i|w_{i,t}-w_{i,t-1}|.
\]

Linear transaction cost is (cT_t). Daily borrow cost applies only to held short
positions. Net return follows the accounting identity

\[
r^{net}_t=r^{gross}_t-cost_t-borrow_t.
\]

The capacity stress adds a square-root impact assumption using turnover and portfolio
participation. It remains an assumption-based scenario until security-level volume and
spread data become available.

## 9. Nested historical evaluation

Each fold contains an expanding training period, a validation block and a following test
block. The process selects one parameter on validation data, reruns the selected
specification through the test endpoint and records only the untouched test block.

The output stores selected parameters and fold dates so the decision path remains
auditable. A separate chronological summary describes time variation without presenting
it as model selection.

## 10. Statistical diagnostics

The Newey–West statistic adjusts the estimated uncertainty of mean return for serial
correlation and changing variance. Probabilistic Sharpe estimates the probability that
Sharpe exceeds a benchmark while accounting for skewness and kurtosis. The deflated
Sharpe probability raises that benchmark when the research process tests several
variants.

None of these diagnostics repairs biased data or an invalid backtest. They only sharpen
the interpretation after the information set and evaluation design are credible.

## 11. FRED macro proxies

The public-data study uses percentage changes for equity, oil and FX levels. It uses
simple duration approximations for Treasury yields and high-yield spreads:

\[
r^{bond}_t\approx-D\,\Delta y_t.
\]

This produces transparent macro proxies for exercising the trend pipeline. It does not
include futures rolls, financing, collateral yield or a complete total-return index.
