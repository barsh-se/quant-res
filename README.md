# Quant Research Lab

I built this repository to study how a trading idea changes once portfolio construction,
risk, costs and historical evaluation enter the picture. The code follows three small
research questions rather than treating a backtest as a single performance number.

1. **Multi-signal equity:** combine medium-term momentum, short-term reversal and low
   volatility, then size positions with shrinkage covariance and constrained optimization.
2. **Residual mean reversion:** remove an estimated market component and test whether
   recent residual returns reverse strongly enough to cover turnover and borrow costs.
3. **Multi-horizon trend:** combine several trend horizons and scale the portfolio from
   lagged realized volatility.

The synthetic dataset keeps tests deterministic. It does not provide investment evidence.
The repository also runs the trend process on committed FRED macro proxies so the public
data path remains executable. Those proxies use transparent duration approximations and
do not replace futures total-return data.

## Research sequence

```text
prices and metadata
    -> cleaning and return construction
    -> lagged signal components
    -> trailing covariance and risk estimates
    -> constrained or normalized portfolio weights
    -> execution lag, turnover, costs and borrow
    -> nested historical selection and untouched test blocks
    -> attribution, factor exposure and statistical diagnostics
```

The ordering matters. Every signal uses information available by the weight-formation
date, and the backtest shifts positions before applying returns. The nested evaluation
selects parameters on validation periods and reports the following test periods separately.

## Setup

From the repository root:

```bash
cd /Users/bs/Desktop/quant-res
python3 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
pip install -e ".[dev]"
pytest
ruff check .
```

Run the three deterministic studies:

```bash
python -m quantresearch.cli equity --config configs/demo.yml
python -m quantresearch.cli stat-arb --config configs/demo.yml
python -m quantresearch.cli trend --config configs/demo.yml
```

Run the trend model on the committed FRED extract:

```bash
python -m quantresearch.cli trend \
  --config configs/demo.yml \
  --source fred \
  --data-path data/raw/fred_market_data.csv
```

Regenerate every table, report and chart:

```bash
python -m research.run_research --output results
```

Refresh the public FRED extract when needed:

```bash
python scripts/fetch_fred_data.py --output data/raw/fred_market_data.csv
```

## Package map

- `quantresearch/data.py` cleans prices, creates deterministic test prices and converts
  the FRED level series into documented macro return proxies.
- `quantresearch/signals.py` contains cross-sectional standardization, three equity
  components, rolling residuals and multi-horizon trend.
- `quantresearch/risk.py` contains Ledoit–Wolf covariance, PCA diagnostics and lagged
  portfolio-level volatility targeting.
- `quantresearch/portfolio.py` contains dollar-neutral normalization and a rolling
  optimizer with risk, turnover, gross and position constraints.
- `quantresearch/backtest.py` applies configurable execution lag, turnover costs and
  short-borrow charges.
- `quantresearch/analytics.py` calculates performance, Newey–West mean statistics,
  probabilistic Sharpe, deflated Sharpe probability and factor regressions.
- `quantresearch/projects.py` composes the three strategies.
- `quantresearch/research.py` runs nested selection, sensitivity, attribution, capacity
  assumptions, reports and charts.
- `quantresearch/adapters.py` defines the data boundary for CSV or vendor exports.

## Generated results

Each synthetic strategy folder contains:

- `backtest.csv`: gross return, turnover, explicit costs, borrow and net return;
- `attribution.csv`: cumulative gross return, implementation costs, borrow charges and
  net return;
- `exposure_diagnostics.csv`: turnover and implementation-cost diagnostics;
- `chronological_summary.csv`: descriptive early, middle and late period metrics;
- `walk_forward.csv`: selected parameter and test metrics for every historical fold;
- `walk_forward_returns.csv`: concatenated untouched test-period returns;
- `parameter_sensitivity.csv` and `cost_sensitivity.csv`;
- `statistical_diagnostics.csv`: Newey–West, probabilistic Sharpe and deflated Sharpe;
- `signal_attribution.csv`: independently backtested components;
- `factor_exposures.csv`: regression coefficients against market and style proxies;
- `capacity_curve.csv`: turnover, participation and square-root impact assumptions;
- `performance.png`: gross/net wealth and drawdown;
- a short written report.

`results/fred-trend/` contains a separate study based on the public macro proxies.

## Data boundaries

The repository uses three explicit paths:

1. **Deterministic fixtures.** Synthetic data exercises every code path in tests and CI.
2. **Public macro proxies.** FRED supplies official historical levels for a limited trend
   study. Treasury and credit returns use stated duration approximations.
3. **Point-in-time provider interface.** A fuller equity study needs historical universe
   membership, delistings, corporate actions, classifications, liquidity and borrow data.

The public FRED series cannot solve stock-level survivorship bias or futures roll
construction. I keep those limitations visible rather than filling the gaps with data that
cannot support the research question.

## What remains outside the repository

A production study still needs:

- point-in-time equity fundamentals and security-master history;
- delisting returns and corporate actions;
- security-level spreads, volume and market-impact calibration;
- borrow availability, recalls and hard-to-borrow fees;
- futures contracts, rolls, margin, collateral yield and exchange calendars;
- a frozen research protocol before examining final holdout results.

See [model_math.md](docs/model_math.md) for the equations and
[results_interpretation.md](docs/results_interpretation.md) for a restrained reading of
the generated output.
