# Pre-registration: intraday framework v2 (1 December 2026)

STATUS: FROZEN with the commit that adds this line (owner: "Yes, pre-register it", 1 Dec 2026). No profit figure of
framework v2 or v1 has been looked at. Trial number 368 (lead-lag is 366 and 367; the three equity rules 363 to 365 are
still unrun). This file is not changed after the calibration step begins; only the dated calibration result is appended.

## Why v2 exists
Framework v1 (docs/algos/intraday-framework-spec-2026-11.md, section 17) produced zero signals on BHEL, RELIANCE and SBIN over
all of 2025. A profit run of a rule that never fires says nothing. This is a frequency finding, not a profit finding.

## What v2 changes, and only this
Thresholds in FrameworkConfig, moved by a FIXED ladder, by signal frequency only. Nothing else in the spec changes: setups,
regimes, structure, sizing (Rs 125 risk, Rs 25,000 capital), caps (Rs 500 a day, 3 losses, 6 entries, one position), costs
(MIS charges, 0.03 percent slippage), the 1.5 net reward/risk floor, the 09:45 to 13:30 entry window and the 15:15 square-off
stay exactly as v1. Long and short, 5-minute setups on 15-minute regimes, the 11 stocks.

## The ladder (cumulative, applied in this order, never reordered)
- L0: v1 as written.
- L1: adx_trend_min 22 to 18; adx_range_max 18 to 20.
- L2: volatile_atr_pct 0.009 to 0.012.
- L3: s1_max_pullback 8 to 10; s1_depth_max_atr 1.5 to 2.0.
- L4: breakout_volume_mult 1.2 to 1.0.
- L5: stop_max_atr 2.0 to 2.5; room_mult 1.5 to 1.0.
Stop at the FIRST level whose result on window A meets the frequency target. If L5 still misses it, the framework is retired as
not producing enough signals; nothing is added and nothing is re-ordered.

## The frequency target (the only thing the ladder is judged by)
Window A only (3 Jan 2022 to 31 Dec 2024). Count qualified signals (signals.evaluate returning a Signal, one count per
stock per day at most). Target: the MEDIAN across the 11 stocks of signals per stock per month lies between 1 and 3, and no
single stock exceeds 6 a month. Count only; no rupee, return, win rate or stop/target outcome is computed in this step.
Clarification written before calibration began (gap in the text above): the level chosen is the FIRST level whose median is
at least 1 signal per stock per month. If that level overshoots (median above 3, or a stock above 6) it is still the chosen
level and the overshoot is reported; no level is skipped or interpolated.

## Then the one profit run
Freeze the chosen level in a commit. Run the backtest once on window B (2 Jan 2025 to 27 Nov 2026) with the existing harness
(scripts/algo_backtest/intraday_framework_backtest.py): realistic and doubled costs, the random-sign control (200 seeds),
and the four benchmarks. No threshold is touched after seeing B.

## Pass lines (fixed now), window B, all stocks pooled
All of: at least 150 trades; net positive at realistic and at doubled charges; day-level t at least 2.0; mean net per trade at
least Rs 50; worst day better than -Rs 750; deepest fall under Rs 2,500; net above the 95th percentile of the random-sign
control; the same rules on window A (run after, report only) not a sign flip in net. Anything else is a fail. The register's
overall bar of about 3.8 standard errors still applies before any money-bearing step; a pass here only permits a Sandbox
forward ledger judged alone on 60 trades.

## What it will not do
Place a real order, switch to Live, tune on B, add a rule after a look, or change this file after calibration begins.
