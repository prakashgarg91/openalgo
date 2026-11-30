# Pre-registration: three intraday equity rules for a Rs 25,000 Sandbox account (30 November 2026)

STATUS: FROZEN with the commit that adds this line (owner: "this is new algo", 30 Nov 2026). Nothing has been run. The code
(to be written next, in scripts/algo_backtest/intraday_equity_study.py and its test) is frozen by a later commit before the
single run; this document is not changed after that.

## Goal and what is being asked
The owner wants scripts that buy and sell automatically on a Rs 25,000 account and aim to earn about 0.5 percent after
costs. 0.5 percent of Rs 25,000 is Rs 125. It is read here as a target of 0.5 percent net per WINNING trade, not 0.5
percent every day (that would be over 100 percent a year, far above the owner's own 30 to 40 percent aim).
Everything runs in Sandbox (analyzer) mode; no real order is placed by anyone but the owner.

## Data (never looked at)
One-minute candles from the Upstox history for 11 liquid NSE stocks (RELIANCE, HDFCBANK, ICICIBANK, INFY, TCS, SBIN,
AXISBANK, ITC, LT, BHEL, TATASTEEL), 3 January 2022 to 27 November 2026, saved to the private data repo
(equity_1m/). Rows outside 09:15 to 15:29 are dropped. No result has been viewed. Windows: 2022 to 2024 (A) and 2025 to
November 2026 (B). Settings are fixed now, so there is no tuning on A; both windows are reported, and B is the one judged.
Disclosure: the stock set was chosen as the liquid names the project already holds daily data for, plus BHEL from the
owner's chart; the universe may favour survivors.

## Common terms
Capital Rs 25,000 per trade: quantity = floor(25,000 / entry price), minimum 1; one position per stock at a time; at most
one trade per stock per day; no overnight positions: every position is closed at the 15:15 bar close at the latest. Orders fill at the
signal bar's close plus a slippage of 0.03 percent against the trade, each side. MIS charges per leg: brokerage the lower of
Rs 20 and 0.05 percent of turnover, STT 0.025 percent on the sell side, exchange fee 0.00297 percent, SEBI Rs 10 per crore,
stamp 0.003 percent on the buy side, GST 18 percent on brokerage plus exchange fee; reported at realistic and double
charges. Long and short are both allowed (intraday).

## The three rules (every value fixed)
R1 range breakout: opening range = high and low of the 09:15 to 09:44 bars. From 09:45 to 13:00, go long on the first 1-minute
close above the range high, or short on the first close below the range low. Target 0.65 percent gross from entry, stop 0.35
percent from entry, else exit 15:15.
R2 VWAP pullback: VWAP = running volume-weighted average price from 09:15. Trend up on the day if the 09:45 close is above
VWAP and above the day's open; trend down if below both. From 10:00 to 13:30, in an up trend go long when a 1-minute low
comes within 0.15 percent of VWAP from above and that bar closes up (close above open); in a down trend mirror it
(short when a high comes within 0.15 percent of VWAP from below and the bar closes down). Target 0.65 percent, stop 0.30 percent, else 15:15.
R3 gap fade: gap = the 09:15 open against the previous session's last close. If the gap is above +0.7 percent go short, if below -0.7
percent go long, at the 09:20 close. Target: the earlier of 0.65 percent or the previous close; stop 0.50 percent; else exit 11:30.

## Trials
Three rules, one fixed setting each: three counted trials (363 to 365). Every rule, setting or stock-set change after a
look is a new trial. About 365 trials have been counted in the project.

## Pass and fail lines (fixed now), judged on window B, all stocks pooled, one result per rule
Pass needs ALL of: at least 150 trades; net positive after realistic charges and also at double charges; the t-statistic of
the daily net result across days at least 2.0; mean net per trade of at least 0.2 percent of Rs 25,000 (Rs 50) at realistic
charges; worst day better than -Rs 750 (3 percent of capital); deepest fall under Rs 2,500 (10 percent); window A also
net positive at realistic charges (no sign flip between windows). Anything else is a fail. The 0.5 percent target is
reported as the share of winning trades that net 0.5 percent or more, and the mean net per winning trade.

## What each outcome permits
Pass: eligibility for a Sandbox forward ledger of that one rule (OpenScript strategy deployed in analyzer mode on the chart
page), judged alone on 60 trades at the same lines; a pass on past data is a reason to test forward, never to trade real money.
Fail: the rule is retired as tested; nothing is tuned and re-run; the harness is kept.

## What it will not do
Place a real order, switch to Live, hold overnight, size above Rs 25,000 a trade, search settings, or change this file after
the run.
