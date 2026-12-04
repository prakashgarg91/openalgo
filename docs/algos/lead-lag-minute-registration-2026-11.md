# Pre-registration: minute-by-minute lead-lag study, what leads the stocks (frozen 30 November 2026)

STATUS: FROZEN with the commit that adds this line (owner: "use the data ... min by min data, which is lead by the other parameters"). Nothing has been run. The code
(scripts/algo_backtest/lead_lag_study.py and its test) is frozen by a later commit before the single run. This is separate from the three-rule study and from the
framework; if leaders carry information, they become a filter inside the framework, never a rule on their own.

## The data we hold (nothing hidden)
- 1-minute candles, 3 Jan 2022 to 27 Nov 2026 (private data repo): 11 stocks (equity_1m: RELIANCE, HDFCBANK, ICICIBANK, INFY, TCS, SBIN, AXISBANK, ITC, LT, BHEL, TATASTEEL);
  Nifty 50 index (index/nifty_1m.csv to 30 Oct 2026; being extended), Bank Nifty, India VIX, Nifty IT (index_1m, same dates) and NIFTYBEES and GOLDBEES (equity_1m) fetched on 30 Nov.
- Daily only for the long history: US indices and futures, crude, gold, dollar index, USDINR, Asian indices (context/daily). Their minute data exists only from August 2026
  (context/min5), too short to test; so overnight foreign moves enter only as the previous session's completed daily change.
- Options: 5-minute bars Oct 2024 to Oct 2026 (bars5m), one-minute option candles from Oct 2026, bid/ask snapshots from Nov 2026. News since Nov 2026 only. No FII/DII flows.
- Honest limits: one broker's history (Upstox), survivors' list of 11 liquid names, no corporate-action adjustment check yet, and the in-app Research page (292 daily links, updated 1 Nov) tested daily
  links only; its finding was that the US close explains about 24 percent of the opening gap but not the move after the open.

## Question
Do lagged moves of the Nifty, Bank Nifty, Nifty IT and India VIX, and a stock's own recent move, predict that stock's next 5 and 15 minutes, by enough to pay costs?
Prior stated before looking: unlikely. A round trip costs about 0.15 percent plus 0.06 percent slippage, and a typical 15-minute move is about 0.15 percent, so a leader must carry an edge of
about 0.25 percent a trade. The study is run to find out, to record the answer, and to learn which leaders matter if any.

## Windows
Discovery A: 3 Jan 2022 to 31 Dec 2024 (the one fit). Held-out B: 2 Jan 2025 to 27 Nov 2026 (never fitted; judged).

## Features at the close of each completed 1-minute bar t, same day, 09:30 to 15:00 only (all causal; z = return divided by the stock's rolling 20-day standard deviation of 5-minute returns, computed on prior days only)
f1 Nifty 5-minute return (close t over close t-5); f2 Bank Nifty 5-minute return; f3 Nifty IT 5-minute return; f4 change of India VIX over 5 minutes (percent); f5 the stock's own 5-minute return;
f6 stock minus Nifty 5-minute return (relative strength); f7 previous session's S&P 500 daily change (from context/daily, previous trading day only); f8 India VIX previous close relative to its trailing
60-session median (calm or nervous, as 0 or 1). Each standardised by its window-A mean and standard deviation (kept for B).
Targets: y5 = the stock's return from the close of minute t to the close of minute t+5; y15 likewise for 15 minutes; both within the day; divided by the same volatility measure.

## Fit and test (all settings fixed)
One ridge regression per horizon, pooled over the 11 stocks and all bars of window A, lambda fixed at 1.0, no intercept search, no other model. Information coefficient (Spearman rank correlation of
prediction and target) on A and on B, by time-of-day bucket (09:30 to 11:00, 11:00 to 13:30, 13:30 to 15:00), with day-clustered bootstrap confidence intervals (1,000 resamples by day).
Trading conversion: at each bar where the prediction's absolute value is above the 95th percentile of A's absolute predictions (threshold from A, unchanged), take the sign (long above zero, short below),
one position per stock, hold h minutes (5 or 15) or to 15:15, no new entry after 15:00, quantity floor(25,000 / price), charges per the three-rule registration (MIS, 0.03 percent slippage per side, realistic and
doubled), a stock is skipped while it has an open trade. Benchmarks: random sign at the same bars and same exits (200 seeds); cash.

## Pass lines (fixed now), on B, pooled over stocks, per horizon
At least 300 trades; net positive after realistic and doubled charges; mean net per trade at least Rs 25 (0.1 percent of Rs 25,000); the day-level t-statistic at least 2.0; IC on B positive, the same sign
as on A and at least 0.02, with its confidence interval above zero; net on A also positive; deepest fall under Rs 2,500; beats the random-sign control at the 95th percentile of its seeds. Anything else is a fail.

## Trials and outcomes
Two horizons: two counted trials (366 and 367). A pass makes the feature set eligible as a filter in the framework and for a Sandbox shadow ledger, judged alone on 60 trades; never real money from a replay.
A fail retires it as tested: nothing is tuned and re-run. Either way the IC table by leader and time of day is published in plain words, because which leaders matter is the finding.

## Addendum 2 December 2026 (owner: "100 draws, run today")
The first run (30 Nov) was lost: output was buffered and the PC shut down at 16:00 before the run ended (about 4 hours, no result seen). A second start on 1 Dec was also cut by the shutdown after printing only the 5-minute window A figure (IC 0.04647, CI 0.04356 to 0.04920, 1000 draws). Full bootstrap needs more than 10 hours.
Registered change, made before any window B result has been seen: the day-cluster bootstrap uses 100 draws instead of 1000, for the confidence ranges only. A 95 percent range from 100 draws is coarser (the 2.5th and 97.5th percentiles rest on 2 to 3 draws), so a pass line that depends on the CI lower bound is read as approximate; no other setting, feature, threshold or pass line changes, and the run is unbuffered. The window A 5-minute figure above was seen before this change and is not a pass or fail input (it is the in-sample window).

## Addendum 4 December 2026 (speed only, no change to the study)
The 3 Dec re-run printed its window A bucket lines by 10:46 and then showed nothing for five hours until the 16:00 shutdown. The slow part was the trade simulation, which rescans the whole table for every row, run 200 times for the random-sign control per window and horizon. The function is rewritten on arrays with the same rules; the old one is kept as trade_simulation_reference and a test pins the two equal (same trades, same figures) on random data at both horizons, both charge multiples and with random signs. No setting, feature, threshold, seed, draw count or pass line changes. Results of the run are judged by this file as written, with the 2 Dec addendum (100 draws).
