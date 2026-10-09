# Interview-Grade Extension Checklist

## Implemented in this repository

- Date-based train / validation / test walk-forward summaries.
- Cost sensitivity grids.
- Parameter sensitivity grids.
- Capacity curves.
- Aggregate performance attribution for gross return, costs, borrow and net return.
- Multiple-testing / deflated-Sharpe discussion notes.
- Factor and sector exposure templates.
- Signal attribution templates.
- FRED macro data extract for official public macro/market proxy series.
- Vendor adapter interface for future point-in-time data.

## Requires institutional vendor data

- Delisted securities and historical universe membership.
- Point-in-time fundamentals.
- Corporate actions and total-return adjustments.
- Point-in-time sector and industry classifications.
- Realistic liquidity, bid-ask spread and market-impact estimates.
- Borrow availability, recalls, hard-to-borrow fees and short-sale constraints.

## Requires futures-specific data

- Contract specifications.
- Roll schedules and roll yield.
- Margin requirements.
- Collateral yield.
- Exchange-specific calendars and holidays.

## Interview framing

Synthetic results are software validation, not investment evidence. The repository is
designed so the same research pipeline can be rerun with point-in-time vendor data when
that data becomes available.
