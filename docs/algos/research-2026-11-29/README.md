# Claude research, 27 to 29 Nov 2026 (saved 8 Dec 2026 on the owner's request)

Research and backtests only. No order was placed and no broker setting was touched. Every test had its rules written
down (frozen) before it was run. Scripts were run on a cloud copy of openalgo-data, so the paths inside them
(/home/claude/..., /mnt/project-files/...) need changing before a rerun on the desktop.

## Bottom line
- No strategy here shows a profit edge that passes the bar (t at least 3.8 after about 361 earlier trials).
- ETF dual momentum (Nifty / gold / cash, 126 days), 2008 to Oct 2026: 8.6% a year after tax against 12.1% for a plain
  half Nifty, half gold hold rebalanced yearly (deepest fall -22%). Use the plain hold as the core, not the rotation.
- Market-condition (regime) detection, jump model and HMM, 2011 to 2026: cuts the deepest fall by about a quarter but
  loses 2 to 6 points a year; the models turn defensive 40 to 90 days late.
- Regime switcher on Nifty futures with trend, India VIX and futures OI, 2018 to 2026: 9.1% a year above cash, but
  almost all of it from 2020; without 2020 it trails holding. Rejected. Useful as risk control only.
- Realistic target 10 to 15% a year with falls near 20 to 25%. 30 to 40% needs about 3x leverage (falls near -60%).
- ChatGPT (GPT-6.2) review agreed and suggested two next tests, listed below.

## Files
| File | What it is |
| --- | --- |
| RESEARCH-29NOV.md | Combined write-up: ETF test, regime detection, Stratzy, MQL5, forex rules, the 30-40% target |
| REPO-REVIEW.md | Review of openalgo, openalgo-data, trading-rex-ai, market-algo-creator-selector, ecodata, timesfm: what to build on, what to drop |
| regime/REGISTRATION.md, RESULTS.md, regime_data.py, regime_bt.py, daily_returns.csv | Regime switcher (A: expert rules, B: walk-forward learner) on Nifty near-month futures |
| regime/DETECTION-PLAN.md, regime_detect.py | Fast regime detection: statistical jump model (Shu, Yu, Mulvey 2024) and Gaussian HMM, walk-forward |
| etf/PLAN.md, etf_mom.py | ETF dual momentum test with costs and Indian tax (STCG 20%, LTCG 12.5%) |
| data/get_participant_oi.py | For the desktop: downloads NSE participant-wise OI and volume (FII, DII, client, pro) from archives.nseindia.com |
| chatgpt/chatgpt-review-29nov.md | ChatGPT second opinion and the check of its points against the code |
| call-spread-rerun/ | 27 Nov rebuild of the ATM 200-wide call spread backtest from raw candles (independent trades) |

The two CSV outputs (regime/daily_returns.csv, call-spread-rerun/atm200_independent_trades.csv) are ignored by this repo's .gitignore; they are kept in trading-rex-ai under docs/research/2026-11-29-claude-review/.

## Next tests (none started; each needs a frozen registration first)
1. Static mix 50% Nifty / 20% gold / 20% global equity / 10% debt, against the half-and-half hold (proxies: ES_F x USDINR
   for global equity from openalgo-data context; debt at an assumed fixed rate unless real data is added).
2. Stock momentum like Nifty200 Momentum 30 (Nifty 200 universe, volatility-adjusted 6 and 12 month returns, top 30,
   rebalance every 6 months, next-day execution, benchmark Nifty 200 TRI). Needs NSE equity bhavcopy history, which the
   cloud cannot download; a desktop download script is needed first.
3. FII positioning test once the owner runs data/get_participant_oi.py and pushes the folder to openalgo-data:
   `python get_participant_oi.py D:\Github\openalgo-data\participant 2015-01-01`
