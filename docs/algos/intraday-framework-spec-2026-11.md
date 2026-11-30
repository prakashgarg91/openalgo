# Multi-instrument intraday framework: specification and explicit assumptions (Stage 1, 30 November 2026)

No order is submitted during development or testing. Order of work: signal-only, then Sandbox (analyzer mode), then (only
on the owner's separate written approval) anything live. No profit is promised; nothing is called good without out-of-sample
evidence. This is separate from the frozen three-rule study (intraday-equity-registration-2026-11.md), which stays as it is.

## 1. The owner's answers (30 Nov 2026)
| Item | Answer |
| --- | --- |
| Capital | Rs 25,000 |
| Risk per trade | Rs 125 (0.5 percent) |
| Daily loss cap | Rs 500 (2 percent), realised plus open, then no new entries that day |
| Maximum exposure | one position at a time, at most Rs 25,000 notional |
| Timeframes | completed 15-minute bars for the regime, completed 5-minute bars for setups and entries |
| Permissions | long and short |
| Product | MIS (intraday); no overnight |
| Entry window / square-off | entries 09:45 to 13:30; every position closed by 15:15 |
| Universe | RELIANCE, HDFCBANK, ICICIBANK, INFY, TCS, SBIN, AXISBANK, ITC, LT, BHEL, TATASTEEL; about 9 more after a data check |
| Benchmarks | cash; NIFTYBEES buy and hold; equal-weight buy and hold of the same stocks; random entries with identical exits and sizing |
| Costs | itemised MIS charges, 0.03 percent slippage per side, plus a doubled-cost stress |

## 2. Assumptions (marked, not verified)
A1 Sandbox fills limit orders against the last traded price (observed on 27 and 30 Nov); orders here are marketable limits. A2 MIS shorts are allowed in the Sandbox and the
broker (UNVERIFIED for this account; must be checked on the Sandbox before Stage 4). A3 Stop orders (SL / SL-M) are supported by the Sandbox engine (UNVERIFIED); if
not, the stop is a client-managed monitor, which can race and gap (see 9). A4 openalgo.ta signatures are checked against the installed package in Stage 2, not assumed.
A5 The stock list is a convenience sample of liquid names and may carry survivorship bias; reported as such. A6 One-minute history from Upstox from 3 Jan 2022 is complete enough; days with fewer than 300 bars are dropped.

## 3. Data quality and liquidity filters (a stock is ineligible on a day unless all hold)
Bars: at least 300 one-minute bars the previous session; no gap over 5 minutes inside 09:15 to 15:29 in the last 5 sessions; timestamps strictly increasing; high >= max(open, close) >= min(open,close) >= low.
Liquidity: median 5-minute volume over the last 20 sessions at least 10,000 shares and median traded value per 5-minute bar at least Rs 25 lakh (parameters, reported, not tuned).
Spread (live and Sandbox quotes only): (ask - bid) / mid at most 0.10 percent at entry, else rejected with reason spread. Stale data: last bar older than 2 minutes at decision time blocks entries.
A stock priced so that one share exceeds Rs 25,000 is skipped (qty < 1).

## 4. Causality rules (apply to everything)
Every feature at decision time t uses completed bars only: a 5-minute bar is usable once its end time <= t, a 15-minute bar likewise; the higher timeframe value used at t is the last completed 15-minute bar, never the one in progress. A swing is confirmed only k bars after it forms and
is recorded with its confirmation time; nothing is back-dated. Signals are evaluated once per completed 5-minute bar; entries are placed on the next bar's open as a marketable limit (backtest: next bar open plus slippage). One shared function computes signals for the backtest and the live loop.

## 5. Regimes (15-minute bars, computed at the last completed bar)
ATR14 = 14-bar Wilder average true range; ADX14 with +DI and -DI; the day's realised range so far; VWAP from 09:15.
- Trend up: ADX14 >= 22 and +DI > -DI and close > VWAP and the last two 15-minute closes above the 20-bar EMA. Trend down: mirror.
- Range: ADX14 < 18 and the last 8 bars' high-low range <= 3.0 x ATR14.
- Volatile / abstain: ATR14 / close > 0.9 percent, or the day's range so far > 2.5 x the median daily range of the last 20 sessions, or a gap beyond +/-1.5 percent: no entries (abstain).
- Otherwise: undefined: abstain. Thresholds are parameters in a config file; the validation reports sensitivity and does not pick them from the test window.

## 6. Setups by regime (5-minute bars; one setup type per regime)
S1 trend pullback-and-break (regime trend): in a trend up, a pullback is at least 2 and at most 8 bars with a lower 5-minute high each bar and a pullback depth between 0.3 x ATR(5m) and 1.5 x ATR(5m) from the trend high; entry trigger is the first completed 5-minute close above the high of the pullback's last bar. Mirror for down.
S2 range fade at a confirmed zone (regime range): a close back inside a confirmed support or resistance zone after a probe of at most 0.5 x ATR through it; trigger on a confirming candle (hammer or engulfing at the zone, definition below), toward the range middle.
S3 consolidation breakout and retest (regime trend or range): a consolidation of at least 6 bars with range <= 1.2 x ATR14(5m); breakout = first completed close beyond it by at least 0.2 x ATR(5m); retest = a later bar whose low (long) comes back to the boundary within 0.15 x ATR(5m) and closes back beyond it, within 6 bars of the breakout; entry on that bar's close.
Setups expire 3 bars after the trigger condition appears if not entered; a trade is taken only if the whole causality and filter chain passed at that bar.

## 7. Structure definitions (explicit)
Swing high at bar i (confirmed at bar i+k, k = 3): high[i] > high[j] for all j in [i-k, i+k] excluding i; swing low mirrored. Confirmation delay = k bars.
Support/resistance level: a cluster of at least 2 confirmed swings of the same side within 0.25 x ATR14(5m) of each other; zone = [min, max] of the cluster widened by 0.1 x ATR on each side; strength = number of swings.
Supply/demand zone (demand shown): base = 1 to 4 consecutive bars each with range <= 0.8 x ATR14 (before the departure); departure = within the next 3 bars a net move away of at least 1.5 x ATR14 with a bar body >= 0.7 x ATR14; zone distal = the base's lowest low (demand), proximal = the higher of the base's first open and close; zone width must be <= 1.2 x ATR14, else rejected. The zone exists from the confirmation bar (last departure bar) and no earlier. Freshness: valid until first touched (any later low within [distal, proximal]); retest limit: one touch, taken only if the touch bar closes back above the proximal edge; expiry: 40 five-minute bars after confirmation; invalidation: any close beyond the distal edge. Overlap: two same-side zones overlapping by more than 50 percent are merged (keep the earlier). Supply mirrored.
Room before opposing zones: the distance from entry to the nearest opposing confirmed zone proximal edge must be at least 1.5 x the stop distance, else the trade is rejected with reason no_room.

## 8. Candle patterns (OHLC of completed bars; all ratios on the 5-minute bar; context required)
range = high - low (zero range ignored); body = abs(close - open); upper = high - max(open, close); lower = min(open, close) - low.
Hammer: lower >= 2 x body, upper <= 0.3 x body, body >= 0.1 x range, close in the top 35 percent of the range; valid only at a demand zone or support or at a trend pullback low (context). Shooting star mirrored.
Bullish engulfing: previous bar down (close < open), this bar up, open <= previous close, close >= previous open, body >= 1.2 x previous body; context as above. Bearish mirrored.
Inside bar: high <= previous high and low >= previous low; used only as a consolidation element, not a trigger.
Doji / spinning top: body <= 0.1 x range (doji) or body <= 0.3 x range with both shadows >= 0.25 x range (spinning top); used only to veto a breakout trigger on that bar (indecision), never as an entry.
Three white soldiers: three consecutive up bars, each close above the previous close, each open inside the previous body, each body >= 0.5 x its range, upper shadow <= 0.25 x body, total move >= 1.0 x ATR14; context: only as trend-regime confirmation after a base, never in an overextended move (total move > 2.5 x ATR14). Three black crows mirrored.

## 9. Indicators (openalgo.ta, signatures to be verified in Stage 2)
EMA 20 (trend filter), ATR 14 (units for every distance), ADX 14 with DI (regime), VWAP (location), volume vs its 20-bar median (breakout confirmation: breakout bar volume >= 1.2 x median). RSI and MACD are NOT used (redundant with trend/ADX, per the filter-ablation plan in section 13); they are available to the ablation only.

## 10. Entry, stop, target, exits
Entry: marketable limit on the next 5-minute bar after the trigger, price = open of that bar plus (long) or minus (short) 0.03 percent. Stop (initial): beyond the structure that invalidates the idea: for S1 the pullback's low (long) minus 0.1 x ATR(5m); for S2 and demand-zone trades the zone's distal edge minus 0.1 x ATR; for S3 the retest bar's low minus 0.1 x ATR; stop distance must be between 0.3 x ATR(5m) and 2.0 x ATR(5m) else rejected (reason stop_range).
Target: the smaller of 2.0 x stop distance and the proximal edge of the nearest opposing zone minus 0.1 x ATR, and the trade needs reward/risk >= 1.5 net of costs else rejected (reason rr_after_costs). Trailing: once price has moved 1.0 R in favour, the stop moves to entry (breakeven) and no further; no widening, ever. Time exit: 15:15 bar close; a setup with no fill 3 bars after trigger is cancelled; no new entry after 13:30.
Same-bar rule (backtest and live reconciliation): if a bar's range contains both stop and target, the stop is assumed hit first. Gaps: if a bar opens beyond the stop the fill is at that open (loss larger than planned is modelled and reported), and the planned-versus-actual loss is logged.

## 11. Sizing and risk caps
qty = floor(125 / (stop distance + cost per share)), where cost per share = round-trip charges plus slippage divided by the quantity estimate (iterated twice); skipped if qty < 1 or qty x entry price > Rs 25,000 or the exchange freeze/lot rules refuse the size. Margin: Sandbox margin check before the order; skip if the available margin is short.
Caps: one open position; daily realised plus open loss <= Rs 500 then entries stop and open position is closed; 3 consecutive losing trades stops entries for the day; at most 6 entries per day; correlated names (same sector) cannot be entered while one is open (moot with one position, kept for when the cap is raised). No martingale, no averaging down, no automatic risk escalation: risk per trade never rises; it can only be changed by the owner in the config file, in writing.

## 12. OpenAlgo integration (to be verified in Stage 2/4; labelled)
Use only the installed openalgo SDK: client = api(api_key=os.getenv("OPENALGO_API_KEY"), host=os.getenv("HOST_SERVER", "http://127.0.0.1:5000")), ws_url from WEBSOCKET_URL only for streaming. Never hardcode or log keys. Verified before use: history() returns a DataFrame with IST timestamps; response shapes of placeorder, orderstatus, orderbook, positionbook, cancelorder, quotes, symbol (tick size, lot size), analyzerstatus. Resolve exact symbol and exchange (NSE) per stock; tick size rounding for limit prices; no derivatives in this framework. Unverified behaviour (stop orders in Sandbox, MIS short, partial fills) is labelled and checked in Stage 4 with mocks first.

## 13. Validation plan (Stage 3)
Same signal functions for backtest and live. Chronological holdout (train/tuning-free: thresholds fixed in config; 2022 to 2024 development, 2025 to November 2026 held out), walk-forward by quarter for the parameter sensitivity grid reported (not selected from), filter ablation (remove each filter in turn), cost stress (x2), regime-by-regime results, benchmark comparison (section 1), random-entry control with 200 seeds. Report net expectancy per trade and per risk unit, profit factor, deepest fall, turnover, trades, bootstrap confidence interval of mean net per trade (block bootstrap by day), and a per-setup breakdown. Every setup and every parameter set counts as a trial in the register. No fabricated outcomes: if data are short, say so.

## 14. Execution design (Stage 4, summary)
Persistent state file per signal id (idle, signalled, entry_sent, filled, protected, exit_sent, closed, needs_attention); strategy-owned tag on every order; fill verification from the order book (acknowledgement is not a fill); partial fills: protective stop placed for the filled quantity, remainder cancelled at expiry; restart reconciliation from the order book and positions book before anything else; ambiguous timeout: reconcile before any retry; duplicate prevention by signal id; no account-wide cancel or close, only this strategy's own orders and its own positions; entries blocked on stale data, uncertain state, unknown or Live mode (the bot refuses to start unless analyzer mode is confirmed on); loss, trade and exposure caps, a kill switch file that stops everything and flattens only this strategy's position, alerts for any attention state. Stop failures and outages: if the stop order is rejected or the feed is stale while in a position, the position is closed at market and alerted; client-managed OCO can race (target and stop both firing): the second order is cancelled and the position is read back before any further action. Loop with sleep, exception handling and logs (no secrets).

## 15. Staged delivery and blocking unknowns
Stage 1 this document. Stage 2: modular signal engine, config file, unit tests (signals on synthetic bars; causality tests). Stage 3: backtester and actual results or explicit data limits. Stage 4: Sandbox execution, reconciliation and mocked failure tests. Stage 5: deployment checklist with live disabled.
Blocking unknowns to resolve before Stage 4: A2 MIS short, A3 stop orders in Sandbox, openalgo.ta signatures, tick size and lot data for each stock, and whether the Sandbox returns partial fills (cannot be tested in Sandbox; mocked).

## 16. Additions from a real chart check (30 Nov 2026, BHEL 1-minute, in-app assistant output)
- Regression test: on a series where +DI, -DI and ADX are clearly different (BHEL 10:38 had +DI 26.16, -DI 16.19, ADX 15.16), the wrapper must return each under
  its own name; the assistant's own summary reported +DI as ADX. The order of the three arrays returned by openalgo.ta.adx is pinned by test, never assumed.
- Conflict veto: if a bearish and a bullish reversal pattern (section 8) both complete within 6 completed 5-minute bars of each other, no entry on that stock until 6 bars after the later one (reason code conflict). On the 1-minute chart the same six minutes held a bearish harami, bearish engulfing, tweezer top, inverted hammer, morning star and three white soldiers.
- With ADX near 15 (regime range if the 8-bar range is within 3 x ATR) and price between a supply zone (430.95 to 431.25) and a demand zone (428.20 to 428.50) with price in the middle, the framework's expected output is abstain (reason not_at_zone or no_room), not a trade.
- The in-app OpenScript backtest panel defaults to commission 0 and slippage 0 ticks with capital Rs 1,00,000; any strategy built here declares MIS charges and 0.03 percent slippage in its strategy() line, and a result with zero costs is never quoted.

## 17. Finding before any profit run (30 Nov 2026): the spec as written almost never fires
A search for decisions that produce a Signal (not a profit test; no returns were looked at): BHEL, RELIANCE and SBIN over all 247 trading days of 2025 produced ZERO signals from signals.evaluate. A BHEL March 2025 smoke walk (874 scans) also produced none; its rejections were mostly regime_abstain (about 50 percent: undefined or volatile), S1 pullback_length (292) and pullback_depth (64), S3 no_breakout, S2 no_probe. The engine's unit tests do produce signals on synthetic bars, so the path works; the thresholds are simply very selective for these stocks (ADX at least 22, a 2 to 8 bar pullback with a lower high every bar, volume confirmation, a 1.5 net reward/risk floor after costs, stop range, room before zones).
What this means: as specified, the framework would take almost no trades, so a profit backtest of it would be empty or tiny-sample. This is not tuned after seeing outcomes: it is a frequency finding. Allowed next step (to be pre-registered as framework v2 before any outcome is looked at): choose v2 thresholds by structural reasoning and by SIGNAL FREQUENCY only (target roughly one to three qualified signals per stock per month across 2022 to 2024, counting signals, never rupees), freeze them, then run the profit test once on 2025 to 2026. Not allowed: loosening thresholds while watching profit.
