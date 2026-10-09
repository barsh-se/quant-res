# Quant Research Lab

A GitHub-ready portfolio of three realistic, cost-aware quantitative research projects. It is deliberately runnable without paid market data: synthetic prices exercise the full pipeline, while the data boundary is replaceable with point-in-time vendor data.

## Projects

1. **Cost-aware cross-sectional equity factor portfolio** (`equity`): lagged momentum signal, cross-sectional standardization, dollar neutrality, turnover, borrow and transaction costs.
2. **Residual-return statistical arbitrage** (`stat-arb`): rolling market-factor OLS residuals, mean reversion, neutral portfolio construction and short-borrow costs.
3. **Dynamic multi-asset trend / volatility targeting** (`trend`): time-series trend, rolling realized risk, lagged volatility scaling and exposure control.

## Quickstart

```bash
python -m venv .venv && source .venv/bin/activate
pip install -e ".[dev]"
pytest
quant-research equity
quant-research stat-arb
quant-research trend
python research/run_research.py --output results
```

## Run sequence for new users

Use this sequence from the project root:

```bash
cd /path/to/quant-res
python -m venv .venv
source .venv/bin/activate
pip install -e ".[dev]"
pytest
```

Then run the optional official public-data extract:

```bash
python scripts/fetch_fred_data.py --output data/raw/fred_market_data.csv
```

Run each strategy individually:

```bash
python -m quantresearch.cli equity --config configs/demo.yml
python -m quantresearch.cli stat-arb --config configs/demo.yml
python -m quantresearch.cli trend --config configs/demo.yml
```

Generate the full research output pack:

```bash
python research/run_research.py --output results
```

Run quality checks before committing:

```bash
ruff check .
pytest
```

The conceptual execution order is:

```text
data.py -> signals.py -> risk.py / portfolio.py -> backtest.py
-> analytics.py -> projects.py -> research.py -> CLI or research runner
```

Most files inside `quantresearch/` are imported by the command-line entry points. New
users usually run `scripts/fetch_fred_data.py`, `python -m quantresearch.cli ...`,
`research/run_research.py`, and `pytest`; they do not run every module manually.

## Architecture

`quantresearch/data.py` handles clean, point-in-time-safe inputs; `signals.py` contains cross-sectional and time-series statistics; `risk.py` contains Ledoit–Wolf shrinkage, PCA and volatility targeting; `portfolio.py` contains constrained optimization and neutral construction; `backtest.py` applies one-bar execution lag and explicit costs; `analytics.py` reports risk-adjusted returns and attribution; `projects.py` composes the three studies.

The tests are executable specifications. The CI workflow runs Ruff and pytest with coverage. `configs/demo.yml` is a starting point for a fuller experiment runner, and the CLI is intentionally small enough to replace with notebooks or scheduled research jobs.

## Research outputs

Run the full research pack with:

```bash
python research/run_research.py --output results
```

This creates a `results/` folder with one subfolder per project. Each project saves:

- `backtest.csv`: daily gross return, turnover, costs, borrow and net return.
- `attribution.csv`: aggregate gross, cost, borrow, net and turnover totals.
- `walk_forward.csv`: train / validation / test period metrics.
- `cost_sensitivity.csv`: performance under higher and lower cost assumptions.
- `parameter_sensitivity.csv`: performance across a small strategy-parameter grid.
- `multiple_testing_note.csv`: selected-Sharpe and multiple-testing caution.
- `factor_exposure_template.csv`: market, sector and style exposure checks to run with real data.
- `signal_attribution_template.csv`: signal-level attribution questions for each strategy.
- `exposure_diagnostics.csv`: turnover and implementation diagnostics.
- `capacity_curve.csv`: simple capital-scaling cost stress.
- `*_report.md`: short written research report.

The top-level `results/summary.csv` compares the three strategies, and
`results/interview_readiness_checklist.md` separates what is implemented from what
requires institutional vendor, futures, liquidity and borrow datasets.

For deeper explanation, see:

- `docs/model_math.md` for the mathematics and intuition behind the models.
- `docs/results_interpretation.md` for a detailed interpretation of the generated results.

## Skills demonstrated

| Research skill | Evidence |
|---|---|
| Time-series / cross-sectional statistics | lagged momentum, rolling OLS, z-scores |
| Factor models / PCA | market residualization, SVD factor decomposition |
| Covariance estimation | Ledoit–Wolf shrinkage |
| Optimization | SciPy SLSQP, box and neutrality constraints |
| Risk management | gross neutrality, max weights, volatility targeting |
| Implementation realism | execution lag, turnover, costs, borrow |
| Research hygiene | no future data in signal-to-return path; synthetic tests, train/validation/test splits |
| Robustness checks | parameter grids, cost sensitivity, capacity curves, multiple-testing notes |
| Communication | project framing, attribution, summary metrics, caveats |
| Engineering | package boundaries, typing, tests, linting, pre-commit, CI |

## Research protocol and caveats

The repository now includes an interview-grade research layer on top of the base
backtests:

- date-based train / validation / test walk-forward summaries;
- parameter sensitivity grids;
- transaction-cost sensitivity grids;
- selected-Sharpe and multiple-testing caution notes;
- factor and sector exposure templates;
- signal attribution templates;
- capacity curves;
- performance attribution for gross return, costs, borrow and net return.

The remaining items require institutional or asset-class-specific data that is not
available from the synthetic test set or public FRED extract:

- delisted securities and historical universe membership;
- point-in-time fundamentals and sector classifications;
- corporate actions and total-return adjustments;
- borrow availability, recalls, hard-to-borrow fees and short-sale constraints;
- futures contract rolls, margin, collateral yield and exchange-specific calendars;
- realistic bid-ask spread, liquidity and market-impact estimates.

Synthetic results are software validation, not investment evidence. The purpose of the
current implementation is to demonstrate the research process and make the data boundary
clear enough to replace synthetic inputs with point-in-time vendor data later.

## Data policy

This repository uses three data tiers:

1. **Synthetic data for tests and demos.** This remains the default because it is deterministic, free, fast, and does not require network access.
2. **FRED data for public macro and market proxy series.** FRED is used where official public historical series are available, especially for macro/trend demonstrations.
3. **Vendor adapter interface for institutional data.** `quantresearch/adapters.py` defines a `MarketDataProvider` interface and `MarketDataBundle` container for future point-in-time vendor feeds.

The project intentionally does not use Yahoo Finance or `yfinance`. Equity factor and statistical-arbitrage research should eventually use a proper point-in-time vendor dataset with delistings, corporate actions, liquidity, sector classifications, and borrow data.

## Real-data extension

Implement a provider adapter that returns a canonical, point-in-time `MarketDataBundle` with adjusted prices plus metadata such as listing dates, delistings, corporate actions, borrow, and liquidity. Keep vendor credentials outside the repository, retain raw snapshots, and version the data manifest. The research modules should not change when the adapter changes.

For public real historical data, run:

```bash
python scripts/fetch_fred_data.py --output data/raw/fred_market_data.csv
```

This downloads macro and market proxy series from FRED. It is useful for trend/macro
research demonstrations, but it is not a substitute for point-in-time institutional
equity data with delistings, corporate actions, liquidity, and borrow availability.
