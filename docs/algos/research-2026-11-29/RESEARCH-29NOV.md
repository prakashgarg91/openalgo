# ETF test, regime detection and the 30-40% target (29 Nov 2026)

Plans were frozen before running: etf/PLAN.md and regime/DETECTION-PLAN.md. Scripts: etf/etf_mom.py, regime/regime_detect.py.

## 1. ETF dual momentum (Nifty / gold / cash), 2008 to Oct 2026
Rebuilt from openalgo-data (Nifty index + dividends; gold = COMEX gold x USD/INR; Yahoo ETF prices are blocked here, and import-duty changes are not modelled).

| Rule | 2008-11 (new) | 2012-19 | 2019-23 | 2023-26 | Full, before tax | Full, after tax | Deepest fall |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Dual momentum 126 days (the chosen rule) | 5.5% | 6.8% | 5.0% | 27.0% | 10.0% | 8.6% | -40% |
| Dual momentum 189 days | 15.8% | 7.8% | 13.2% | 22.8% | 13.3% | 11.5% | -23% |
| Half Nifty, half gold, rebalanced yearly | 17.5% | 8.2% | 13.4% | 17.8% | 12.9% | 12.1% | -22% |
| Nifty hold | 6.3% | 13.7% | 14.1% | 8.3% | 11.5% | 10.8% | -45% |

Monthly return over half-and-half: t = -0.57 (126 days), between -0.36 and +0.40 for all four lookbacks. The 126-day rule beat half-and-half in 36% of rolling 3-year windows. Lost years: 2013, 2015, 2018 (-21%), 2022 (-14%).
Verdict: FAILS the frozen pass bar. Its strong 2023-26 run was the exception; over 18 years the timing adds nothing over simply holding half Nifty, half gold, and after tax it is worse. The plan-30-40 "ETF core" should be the plain half-and-half hold (12.1% a year after tax, deepest fall -22%), not the rotation.

## 2. Fast market-condition detection on Nifty, 2011 to Oct 2026 (walk-forward, refit each January)
| Model | Yearly | Sharpe over cash | Deepest fall | Switches | t vs holding |
| --- | --- | --- | --- | --- | --- |
| Hold Nifty | 10.4% | 0.32 | -38% | 0 | - |
| Jump model, penalty 10 | 4.3% | -0.07 | -39% | 88 | -2.47 |
| Jump model, penalty 30 | 7.8% | 0.18 | -29% | 28 | -1.25 |
| Jump model, penalty 100 | 8.6% | 0.23 | -27% | 12 | -1.02 |
| Hidden Markov model | 8.0% | 0.19 | -27% | 21 | -1.11 |
The models usually turned defensive 40 to 90 days after a peak, when Nifty was already 7 to 25% down, and often bought back after the rebound. They cut the deepest fall by about a quarter but lost 2 to 6 points a year. This matches the literature (Shu, Yu, Mulvey 2024): regime models reduce drawdown; they do not add return. No model sees a regime change early enough to switch strategies profitably.

## 3. Outside research
- Stratzy (Dhan marketplace, 79 algos): mostly Nifty credit spreads and short strangles, each described as suited to a condition (sideways, low VIX). Only backtests are published; no verified live record found. His repo already tested "pick vendor algos by calm or nervous condition" on 24 vendor algos (vendor-decider-results-2026-11.md): walk-forward t = -0.10, worse than following all 24 equally.
- MQL5: mostly forex and CFD robots; no independent study of live results. Overseas forex/CFD platforms, MetaTrader brokers included, are on RBI's alert list of unauthorised platforms; residents may trade only rupee currency pairs on Indian exchanges.
- Earlier digests in openalgo docs/algos (literature-notes, quant-research, public-evidence-research) found no verified retail 30-40% record; SEBI: about 91% of individual F&O traders lost money in FY25.

## 4. The 30-40% target
Every honest result here lands at 8 to 13% a year before leverage. 30-40% would need about three times leverage on the best of them, which turns a -22% fall into about -60% and makes a total loss possible. Realistic aim: 10 to 15% a year with falls kept near 20-25%.
