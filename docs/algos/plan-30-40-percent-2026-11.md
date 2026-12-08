# Plan: 30 to 40 percent a year from F&O on Rs 1,00,000 (owner's goal of 27 Nov 2026)

Round 1 written 27 Nov 2026 after a review by ZCode GLM 5.3 Flash (GLM 5.4 and GPT-6-Astra were unavailable: key refused
and usage limit until 13:08). Round 2 (Astra) follows. General information, not investment advice; the decisions are the
owner's.

## 1. The arithmetic of the rule (70 percent of profit withdrawn, 30 percent kept)

| Gross return | Year 1 profit | Withdrawn | Capital after 1, 3, 5 years | Withdrawn in 5 years |
| --- | --- | --- | --- | --- |
| 30 percent | Rs 30,000 | Rs 21,000 | 1.09L, 1.30L, 1.54L | Rs 1.26L |
| 35 percent | Rs 35,000 | Rs 24,500 | 1.11L, 1.35L, 1.65L | Rs 1.51L |
| 40 percent | Rs 40,000 | Rs 28,000 | 1.12L, 1.40L, 1.76L | Rs 1.78L |

The capital grows only about 9 to 12 percent a year because 70 percent leaves. Rs 6,000 a week (Rs 3.12 lakh a year)
needs about Rs 12 to 15 lakh of capital at 30 to 40 percent. Choose: income (needs capital) or growth (needs low
withdrawals). With Rs 1 lakh, keeping more profit in early years is what builds the capital the weekly figure needs.

## 2. Honest range
Nothing we hold proves 30 to 40 percent. The main rule is t 2.47 in the replay and t 1.59 under combined timing stress
(after about 361 trials), with 2 forward trades at Rs -4,774. Plan on 8 to 15 percent blended, treat 30 percent as a good
year, and treat a loss of 30 to 45 percent of the F&O sleeve as possible (deepest replay fall Rs 38,000 to 45,000).
A public record check found no verified retail 30 to 40 percent.

## 3. The system
- Core (never needs margin): the monthly Nifty ETF / gold ETF / cash dual-momentum ledger, the one family that earned
  on years it had never seen. Run it first; it is the quickest honest real-money result.
- F&O sleeve: the frozen ATM 200-wide call credit spread, ONE lot only (about Rs 57,000 incl. buffer; largest loss
  Rs 6,500 to 9,100). No second lot until capital passes about Rs 1.35 lakh.
- While only Rs 32,041 is funded: no real F&O (one lot does not fit). ETF core on the Rs 32k; spread in Sandbox.
- At Rs 1 lakh: about Rs 60k to the F&O sleeve, Rs 40k to the ETF core.
- Entry day: pre-register one test of expiry-day-only entries (vendor data: premium sellers earned on expiry days).
  Judge once; if it fails, the daily version stays as is; never run both live.
- Rules: no tuning, every idea counted, Sandbox before anything real, stop F&O for the year if the combined forward
  loss on the spread passes Rs 15,000.

## 4. Conflict to settle (owner)
The adopted Rs 5,000 daily budget is below one lot's largest loss (Rs 6,500 to 9,100). The review suggests treating a
stopped trade as the end of that week (the 3-entries-a-week cap already limits it) and keeping the Rs 10,000 pause.
The owner already set Rs 10,000 after 10 profitable closed Sandbox trades.

## 5. Tax and withdrawal (general information)
F&O profit is non-speculative business income at slab rates; advance tax installments fall on 15 Jun, 15 Sep, 15 Dec and
15 Mar once the liability passes Rs 10,000. Audit is unlikely at this turnover (turnover for options is the sum of the
absolute profits and losses plus sell-side premium), but check the limits each year; presumptive taxation exists but
taxes deemed, not actual, profit. Setting aside 30 to 35 percent of net profit for tax and keeping the rest as
expenses and withdrawal is consistent with the 70 percent rule. ETF gains: long-term above 12 months at a lower rate,
otherwise slab. Confirm with a chartered accountant.

## 6. Milestones to March 2027 (go and no-go)
- Dec 2026: ETF ledger running on the Rs 32k; frozen spread in Sandbox; go/no-go file (about 19 Dec). No-go on any
  operational failure.
- Jan 2027: 25 or more closed Sandbox trades; fills within the assumed band; results inside the replay range.
- Feb 2027: 10 closed trades net positive and a go: only then one lot (needs Rs 60k funded), 3 entries a week at most.
- Mar 2027: first honest quarter; pay the 15 Mar installment; continue only if real trades are clean and net better
  than Rs -5,000. Kill line: forward loss above Rs 15,000 stops F&O for the year; the ETF core continues.

## Round 2 (GPT-6-Astra, 27 Nov 2026, 13:10): where it disagrees with round 1, and the final plan

1. A — I disagree with the proposed Rs 60k F&O/Rs 40k ETF split. Margin affordability is not loss affordability. One spread’s observed Rs 9,100 loss exceeds your Rs 5,000 budget; therefore the permitted size is zero lots, even with Rs 1 lakh funded. Its contractual expiry loss is (200 minus net credit) × applicable lot size, plus costs; historical losses are not a ceiling.

Neither 8–15% blended nor 30–40% is established by your evidence. Use 6–10% nominal annually after costs, before personal tax, as a provisional long-term planning assumption for an ETF/cash portfolio—not a forecast. Budget zero trading income through March. After approximately 361 trials, the selected t-statistic is not independent confirmation. Ten profitable trades should not automatically double risk. Keep the owner’s Rs 10,000 pause, not Round 1’s Rs 15,000.

2. B — Automatically unwind an abandoned hedge; waiting 2h45m for a person is an execution-control failure. Start unwinding immediately after confirmed entry abandonment, rather than deliberately waiting minutes.

Use fresh executable quotes and depth; buy the hedge first and verify filled quantity. Submit the short using a marketable limit, constrained by minimum acceptable spread credit. Allow bounded repricing within a proposed 30-second entry deadline. No order type guarantees both execution and price.

On timeout, cancel the short and reconcile cancellations, late fills and actual positions before selling any hedge. Retain protection for any short quantity; flatten confirmed orphan quantity automatically. During ordinary exits, close the short first.

Use marketable DAY limits with explicit cancellation; IOC only if supported for your broker’s F&O API route. Do not assume raw market orders are permitted: [NSE requires algorithmic market-price protection](https://nsearchives.nseindia.com/content/circulars/FAOP69296.pdf). Protected orders can still remain unfilled, so monitor, reprice within approved emergency bounds, alert immediately and disable new entries. [Broker explanation](https://support.zerodha.com/category/trading-and-markets/charts-and-orders/order/articles/market-price-protection-on-the-order-window).

3. C — The ETF core is the strongest candidate you have, conditional on those “never-seen” years genuinely remaining outside selection. Fifteen forward sessions cannot establish expected return.

On Rs 32k, provisionally allocate Rs 25k to the existing monthly rule and Rs 7k to bank cash. At Rs 1 lakh, use Rs 80k for that rule and Rs 20k cash; zero live F&O. These are allocation recommendations, not tested optima.

Freeze the existing lookback, ranking and cash filter. Calculate signals after month-end close; trade next session using liquid ETFs and limit orders, whole units only. Allow the strategy allocation itself to remain in cash. Record costs, spreads, distributions and tax from switches; compare against simple fixed-allocation benchmarks. The 6–10% planning assumption applies here too; losing years remain possible.

4. D — Final plan, ten lines:

1) The two controlling numbers are Rs 5,000 daily risk budget and Rs 9,100 observed one-lot loss: incompatible.
2) November: freeze live F&O and retain today’s orphan loss in the execution ledger.
3) December: test rejected orders, partial fills, late fills, disconnects and automatic recovery.
4) December: start the small ETF allocation only after fixing the monthly rule in writing.
5) January: reconcile every real ETF fill, charge and position against broker records.
6) January: continue frozen spread Sandbox; stop variant searches and vendor-driven selection.
7) February: require zero unresolved positions or unexplained ledger differences before any progression.
8) F&O remains no-go until contractual loss plus costs fits explicitly approved risk limits.
9) March: review forward results against benchmarks; insufficient evidence means continue observing, not scale.
10) Pause at Rs 10,000 cumulative pilot loss; reserve actual tax liabilities before considering withdrawals.
## Reconciled plan (Claude, for the owner's decision)

- Target: 30 to 40 percent a year is not established; Astra plans 6 to 10 percent nominal after costs for an ETF and cash
  portfolio and zero trading income through March. The owner's 40 percent stays the aspiration, judged only by real results.
- F&O: zero live lots while the largest loss of one lot (Rs 6,500 to 9,100) exceeds the approved daily risk budget.
  The owner may raise the budget to Rs 10,000 under the 10-trade condition; Astra advises that ten profitable trades must
  not automatically double risk and keeps the Rs 10,000 pause (not Rs 15,000).
- Core: the monthly Nifty ETF / gold ETF / cash rule. Rs 25,000 of the Rs 32,041 and Rs 7,000 cash now; Rs 80,000 and
  Rs 20,000 cash at Rs 1 lakh. Freeze lookback, ranking and cash filter in writing first; signals after month-end close,
  next-session limit orders, whole units, record every cost and tax. A 6 to 10 percent planning range, losing years possible.
- Execution fix (27 Nov failure): buy the hedge first and verify the quantity; sell the call with a marketable limit and a
  minimum credit; reprice within a 30-second deadline; on timeout cancel, reconcile, then automatically unwind the hedge
  at once (not wait for a person); alert; disable new entries. Test rejected, partial and late fills in December.
- Process: stop variant searches and vendor-driven selection; keep the frozen spread in Sandbox; reconcile every real
  ETF fill and charge; withdraw nothing before actual tax liabilities are reserved.

## Round 3 (GPT-6-Astra, 30 Nov 2026, 10:48): the 30 percent path with OpenAlgo's built-in tools, what is missing, and a 90-day plan

Question sent: D:/tmp/astra-review/vibe.md (the owner's screenshots, OpenAlgo tools, our evidence). GPT-6.2 Astra is not offered on this ChatGPT plan through Codex or OpenAlgo; GPT-6-Astra is the newest reachable.

1. The missing ingredient is a demonstrated edge, not another tool. Your 362 trials, stressed t of 1.59 and two losing forward trades do not establish one. The ETF’s 6.8% screening result also shows no advantage over its matched hold. I use today’s supplied figures; the older memory contains no validated results. Keep Rs 25,000 as the ETF candidate and Rs 7,000 as reserve. Do not simultaneously count that money as the intraday framework’s Rs 25,000.

2. No defensible leverage-free allocation currently supports 30% annually. Illustrative arithmetic: 80% core earning 8% requires the remaining 20% to earn 118% to reach 30%. An equity-heavy momentum portfolio could reach 30% in a favourable year, but budget for a possible 30–50% drawdown as a stress assumption, not a measured forecast. Retain 6–10% nominal as a long-run planning assumption; first-year losses remain possible. Budget zero trading income until validated.

3. At 6–10% net of trading costs, withdrawing 70% of profit gives monthly-equivalent amounts of Rs 350–583 on Rs 1 lakh, or Rs 1,750–2,917 on Rs 5 lakh. At an unproven 30%, these become Rs 1,750 and Rs 8,750. These calculations include your tax allocation: spendable income is lower. Returns will not arrive monthly. Withdrawing 70% leaves only 30% reinvested; even 30% returns grow retained capital by just 9%, before other deductions. Meaningful income sooner primarily requires additional savings. Automated intraday trading still requires supervision.

4. Use OpenScript for the three frozen rules and chart-level diagnostics; Strategies for forward Sandbox execution; Historify for reproducible datasets and gap checks; Python for portfolio-wide research and shared risk controls. Use Flow for scheduling, alerts and operational checks, avoiding duplicate execution paths. Action Center supports supervised approval. Option tools explain exposure and liquidity; OI, Max Pain and GEX are not established signals. Use the assistant to draft explanations and test cases, never approve trades—its +DI/ADX mistake is sufficient reason for independent verification.

5. Yes, the browser backtest is a quick rejection screen, conditionally. A critical discovery: published v0.8.1 documentation says attached stop/target brackets do not fill, and position-size changes can distort equity and drawdown. Verify your installed version with known test cases before trusting results. [OpenScript limitations](https://openalgo.in/script/integrate/backtesting-api)

Replace zero costs with brokerage, statutory charges, bid–ask spread and adverse slippage; stress execution costs and delays. Use completed bars, next-tradable-price fills, adequate warmup and conservative ambiguous-bar exits. Your 100,000 one-minute bars cover approximately 267 regular sessions—not 2022–2026. Record actual coverage, versions and settings; validate survivors independently.

6. Missing controls: point-in-time stock selection, corporate actions, delistings, ETF distributions, untouched holdouts, and uncertainty measured across correlated trading days. Eleven stocks do not mean eleven independent bets. Measure whole-account returns, idle cash, software costs and manual execution delays. Cap aggregate exposure and simultaneous risk. Rescale Sandbox’s crore to actual capital. Reconcile fills, rejected orders, restarts, stale prices and square-offs. Published runner documentation flags version-dependent differences in exits, warmup and position handling. [Deployment documentation](https://www.openalgo.in/script/strategies/sandbox-and-live)

7. Days 1–14: freeze three rules, audit data, reproduce simple known trades across engines, and define portfolio limits. No-go on unexplained discrepancies.

Weeks 3–6: run chronological holdouts and cost/timing stress; deploy unchanged survivors in Sandbox. Require positive net expectancy, robustness across periods and acceptable drawdown. Preserve the existing 3.8-bar requirement for the searched options family; correlated trades cannot inflate confidence.

Weeks 7–12: continue forward observation. Only consider a tiny manual cash pilot after research gates pass and at least 20 consecutive sessions have no unresolved execution faults—this operational threshold does not prove profitability. Proposed pilot limits: Rs 50/trade, Rs 150/day, Rs 500 cumulative stop. Insufficient evidence means continue Sandbox.

8. Stop expanding strategies, vendor copying, pattern accumulation and return-target-driven sizing. Stop treating Rs 500/day as a guaranteed loss ceiling. Keep zero live F&O lots until one lot’s stressed loss fits the budget; sizing feasibility still does not establish an edge.



## Reconciled actions (Claude, 30 Nov 2026)
1. The missing ingredient is a demonstrated edge, not another tool. Budget zero trading income until validated; planning range stays 6 to 10 percent nominal.
2. Do not count the same Rs 25,000 twice (the ETF candidate and the intraday framework); the real cash is Rs 32,041. The intraday framework is Sandbox only; the first real money, if any, goes to the ETF core.
3. Browser backtest: a quick rejection screen only, with declared costs and slippage. Verify the installed OpenScript version before use: published v0.8.1 notes say attached stop/target brackets do not fill and position-size changes can distort equity; 100,000 one-minute bars is about 267 sessions, not 2022 to 2026 (use our own harness for long windows). Record the actual coverage and version.
4. Tool roles: OpenScript for the three frozen rules and chart diagnostics; Strategies for forward Sandbox runs; Historify for datasets and gap checks; Python for portfolio-wide research and shared risk limits; Flow for scheduling and alerts only; the in-app assistant for drafting, never for approving a trade.
5. Missing controls to add: corporate actions and delistings, point-in-time stock selection, ETF distributions, whole-account (not per-stock) uncertainty by day, idle cash, Sandbox capital rescaled from Rs 1 crore to the real amount.
6. Stop: expanding strategies, vendor copying, pattern accumulation (the framework keeps only the spec's patterns), return-target-driven sizing.
7. Pilot gate (Astra): only after research gates pass and 20 consecutive clean sessions: Rs 50 a trade, Rs 150 a day, Rs 500 cumulative stop, manual.

## Round 4: the app's own Portfolio Backtester on a plain ETF mix (30 Nov 2026, read-only, run in the owner's signed-in Chrome)
60 percent NIFTYBEES and 40 percent GOLDBEES, never rebalanced (so no trading costs), benchmark Nifty 50, price-only returns (no dividends, no tax), data source Broker API:
| Window | Total return | CAGR (benchmark Nifty) | Max drawdown | Sharpe | Sortino |
| --- | --- | --- | --- | --- | --- |
| 30 Nov 2021 to 30 Nov 2026 | 95.6 percent | 14.6 percent (8.9) | -19.2 percent | 1.17 | 1.67 |
| 1 Jan 2015 to 30 Nov 2026 (the earliest the tool holds) | 278.8 percent | 12.1 percent (10.2) | -23.6 percent | 1.09 | 1.55 |
Reading: a do-nothing 60/40 equity and gold hold beat everything built in this project (the ETF rotation rules at 6.8 percent, the spread rules, the vendor copies) and beat Nifty, with a smaller fall than Nifty. Caveats, plainly: the window includes a strong gold run (2024 to 2026) that may not repeat; returns are price-only, before tax and before the cost of rebalancing; a 24 percent fall is a real possibility. It supports a planning range of about 8 to 12 percent a year for a passive equity-and-gold base, above Astra's 6 to 10 percent but with the same drawdown warning; it does NOT support 30 percent. The app's own Algos page agrees on the active side: Zen, Mirror Zen, Calm Condor and Morning Gap Fade all lost after costs in its tests.
Next with the app's tools: the SIP Backtester (monthly buys, XIRR) for the passive-income path, and the Portfolio Analyzer once real holdings exist.

## Round 5: Claude research of 27 to 29 Nov 2026, saved 8 Dec 2026 (files in [research-2026-11-29/](research-2026-11-29/README.md))
Research and backtests only; frozen plans before each run; trials logged as 372 to 381 in TRIAL_REGISTER.md.
- ETF core: the 126-day dual-momentum rotation made 8.6 percent a year after tax over 2008 to Oct 2026 (deepest fall
  -40 percent); a plain half Nifty, half gold hold rebalanced yearly made 12.1 percent after tax (deepest fall -22
  percent). Monthly t of the rotation over the hold -0.57. This agrees with Round 4: the core should be a plain
  equity-and-gold hold, not the rotation.
- Market-condition detection (jump model, HMM, walk-forward 2011 to 2026) and the trend / India VIX / futures OI
  regime switcher (2018 to 2026) reduce the deepest fall but add no return; the switcher's gain is almost all 2020.
  Do not build condition-switching on top of them.
- ChatGPT (GPT-6.2) second opinion agreed and suggested the next tests below.

### Added to the plan (each needs a frozen registration and the owner's go before it is run)
1. Static core mix 50 Nifty / 20 gold / 20 global equity / 10 debt against the half-and-half hold.
2. Stock momentum in the style of Nifty200 Momentum 30 (top 30 of Nifty 200 by volatility-adjusted 6 and 12 month
   returns, rebalanced every 6 months). Needs NSE equity history downloaded on the desktop first.
3. FII positioning from NSE participant-wise OI, after the owner runs
   research-2026-11-29/data/get_participant_oi.py and pushes the output to openalgo-data.
Planning range unchanged: 10 to 15 percent a year with falls near 20 to 25 percent; 30 to 40 percent is not supported.
