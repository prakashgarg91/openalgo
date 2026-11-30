# Backtest leaderboard (30 November 2026)

Compiled by a Haiku 5.5 agent, read only, from the docs and result files we hold; reviewed by Claude. A list of what to test forward, not of what works.

LEADERBOARD OF BACKTEST AND REPLAY RESULTS
Compiled 30 November 2026, read-only. Full table: D:\tmp\leaderboard\leaderboard.md

BEST ON RETURN OVER DEEPEST FALL (rupees)
The highest ratios are the ETF screens (idea 3 at 6.9, idea 1 at 6.0, idea 2 at 5.2). They are screens on data already studied, and each holds less than its matched hold, so the ratio mostly rewards a smaller position. Among option spreads, the ATM200 call spread at one lot of 65 scores 4.8, and the frozen rule on its real lot scores 3.9. Both use the same two years of candles.

BEST ON T-STATISTIC
The ATM200 rule at one lot of 65 (2.72, descriptive), the vendor's IV-Imbalance algo held (2.71, vendor figures, no costs), and the frozen ATM200 rule (2.47). No row reaches the register's bar of about 3.8.

NEVER-SEEN OR FORWARD ONLY
- Dual momentum, 126 days, one Nifty ETF: about Rs 64,000 on Rs 1 lakh over May 2023 to Oct 2026, deepest fall Rs 25,800, 15.7 percent a year. It was chosen from 23 rules.
- Trend filter, 100 days: 8.3 percent a year, deepest fall Rs 8,687. Buy and hold Nifty ETF over the same period: 7.8 percent a year.
- ATM200 Sandbox bot, forward: minus Rs 4,774 after charges on two closed trades.
- Zen calls-only ledger, forward: six unseen trades, inconclusive.
- The eight-structure screen was never-seen for option tests when it ran: all eight rejected.

WHAT WAS SEEN DATA
Every option-spread rule in the register was found or tuned on the Oct 2024 to Oct 2026 candles, and the later figures were looked at many times. The Stratzy app figures are vendor-reported, gross of costs, and not ours.

WARNING
The register holds 361 trials (the brief says about 362). The best of many tried is the most likely to be luck. The best seen-data numbers come from rules picked on the candles they were scored on, and no seen-data row clears the register's bar of about 3.8 standard errors. Treat this as a list of what to test forward, not what works.

CAVEATS
The 2 November lot fix changed the structure and regime rows; corrected figures are used where the docs give them. Blank cells mean the docs give no such figure. Nothing was run, no file in openalgo-cloud or openalgo-data was edited, and no network was used.

## Full tables

# Leaderboard of every backtest and replay result we hold

Compiled read-only on 30 November 2026. No file in openalgo-cloud or openalgo-data was edited, no app or script was run, and nothing was fetched from the network.

Source paths: `docs/algos/...` means `D:\Github\openalgo-cloud\docs\algos\`. The Stratzy vendor file is `D:\tmp\stratzy-regimes\by_condition.csv`. Data-repo paths are under `D:\Github\openalgo-data\`.

## How to read this

- Net after costs is in rupees for one lot unless marked otherwise. "Double costs" means the same run with costs doubled, where the document gives it.
- Blank means the document does not give that figure. Nothing was estimated to fill a gap.
- "Seen" means the data was used to choose or shape the rule, or was looked at before the result was written. "Never-seen" means the rule was fixed on earlier data and tested once on a period it was not chosen on. "Forward" means a ledger or sandbox run on days after the rule was frozen.
- Lot correction: the 2 Nov 2026 lot fix (`docs/algos/lot-size-correction.md`) changed the option replays for Oct to Dec 2024 and Jan to Feb 2026. Where a corrected figure is in the docs it is used, and the pre-fix figure is noted.
- Trial counts: `docs/algos/TRIAL_REGISTER.md` ends at trial 361. The brief says about 362. The register states the pass bar as 0.025 divided by the running count, which it puts at about 3.8 standard errors. No row here reaches that bar.
- Vendor-reported figures (Stratzy app and the vendor decider pool) are gross of our costs, in percent of allocated capital, and are not our trials. They are shown for completeness and are kept out of the rankings.

## 1. Full register (one row per algo, rule or variant)

| # | Row | Family | Window | Seen or forward | Trades or days | Net after costs (Rs) | Net at double costs (Rs) | t | Worst trade or day (Rs) | Deepest fall (Rs) | Trial or count context | Verdict in the docs | Source |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| R01 | ATM200 call credit spread, frozen rule (base, lot by expiry) | Options spread | Oct 2024 to Oct 2026, 5-minute bars | Seen (rule found on these candles) | 388 | 1,71,325 | 1,10,290 | 2.47 | -8,935 | 43,723 | Exploratory looks 326 to 334 (approx.); the filter test is 361 | Replay only; Sandbox forward; not registered | validation-week1 s1, s6, s8. Before the lot fix: 1,67,102, t 2.39 |
| R02 | ATM200 same rule, one lot of 65 throughout (descriptive) | Options spread | Oct 2024 to Oct 2026 | Seen | 388 | 1,82,171 | 1,21,022 | 2.72 | -7,756 | 38,032 | Descriptive, not a trial | Descriptive only | validation-week1 s10 item 1 |
| R03 | ATM200 ungated (no VIX gate, no credit floor), base timing | Options spread | Oct 2024 to Oct 2026 | Seen | 409 | 1,58,084 | | | | | 361 | The gate adds something (weak: 21 skipped days lost 13,241); frozen rule unchanged | validation-week1 s10 item 2 |
| R04 | ATM200 timing stress c (stop checked inside each bar) | Options spread | Oct 2024 to Oct 2026 | Seen | | 1,01,539 | 40,459 | 1.37 | -9,006 | 51,871 | Stress run 25 Nov; no own number in the register | Pessimistic bound; frozen rule unchanged | validation-week1 s8 |
| R05 | ATM200 timing stress e (b, c and d combined) | Options spread | Oct 2024 to Oct 2026 | Seen | | 1,16,092 | 54,956 | 1.59 | -9,175 | 51,947 | As R04 | Not marked no-go under the owner's rule; weaker at double costs | validation-week1 s8; go-no-go-atm200-DRAFT s2 |
| R06 | ATM200 Sandbox bot, live forward run (Sandbox mode) | Options spread | 18 Nov to 26 Nov 2026 | Forward | 2 closed (a 27 Nov entry failed and is not booked) | -4,774 (after charges) | | | | | Not registered | Running in Sandbox only; no pass or fail set | go-no-go-atm200-DRAFT s3; SESSION_MEMORY.md |
| R07 | ATM100 call credit spread, 100 wide (base) | Options spread | Oct 2024 to Oct 2026 | Seen | 388 | 65,570 | 3,064 | 1.69 | -4,609 | 24,863 | Trial 360 | RETIRED by its registered stop sign (run once, 25 Nov) | narrow-spread-registration-2026-11 Result |
| R08 | ATM100 timing stress c | Options spread | Oct 2024 to Oct 2026 | Seen | | -1,18,273 | -1,80,970 | -2.59 | -4,593 | 1,24,803 | Trial 360 family | Retired with R07 | narrow-spread-registration-2026-11 Result |
| R09 | ATM100 timing stress e (b, c and d combined) | Options spread | Oct 2024 to Oct 2026 | Seen | | -1,23,412 | -1,86,023 | -2.68 | -4,632 | 1,26,907 | Trial 360 family | RETIRED: the registered stop sign is met | narrow-spread-registration-2026-11 Result |
| R10 | Zen-shaped 400-wide call spread, at the money, VIX gate | Zen replica | Oct 2024 to Oct 2026 | Seen (screen) | 388 | 2,74,298 | 2,14,506 | | | 66,633 | 322 to 325 (approx.), 4 cells | Screen only; earns a forward shadow ledger, not promoted | zen-structure-replay-2026-11 |
| R11 | Zen-shaped 400-wide call spread, no gate | Zen replica | Oct 2024 to Oct 2026 | Seen (screen) | 409 | 2,50,501 | 1,86,812 | | | 66,633 | As R10 | Screen only | zen-structure-replay-2026-11 |
| R12 | Zen-shaped 400-wide put spread, no gate | Zen replica | Oct 2024 to Oct 2026 | Seen (screen) | | -3,46,292 | | | | 3,49,286 | As R10 | Lost in both periods; fails | zen-structure-replay-2026-11 |
| R13 | Zen-shaped 400-wide, both sides (gate not stated) | Zen replica | Oct 2024 to Oct 2026 | Seen (screen) | | -95,791 | | | | 2,38,468 | As R10 | Fails | zen-structure-replay-2026-11 |
| R14 | Zen side cell: calls only, no stop, Zen filter | Zen replica | Jul 2025 to Oct 2026 | Seen | 175 | 1,18,495 | | 1.84 | -16,785 | | 36 Zen cells plus 3 forward | Survivor of 36; the docs call it a bet on a falling Nifty, not an edge. Cost basis not stated | stratzy-comparison.md, Zen section |
| R15 | Zen side cell: calls only, no stop, no filter | Zen replica | Jul 2025 to Oct 2026 | Seen | 188 | 92,817 | | 1.29 | -18,296 | | As R14 | As R14 | stratzy-comparison.md, Zen section |
| R16 | Zen published trade list (Stratzy's own record, 204 trades) | Zen replica | Jul 2025 to Aug 2026 | Vendor record, seen | 204 | | | | | | Not ours | Vendor totals in notes only: calls +6.15 lakh (98 trades), puts +1.32 lakh (106 trades). Lots and costs not stated | stratzy-comparison.md |
| R17 | Regime-gated, side A continuation, no gate (selection) | Options spread | 26 Sep 2024 to 13 Feb 2026, 342 sessions | Seen (used to choose the cells) | 220 episodes | -56,509 (pre-fix; corrected conservative -76,734) | -1,08,484 | | | 75,245 | 12 regime cells | Fail: nothing selected | regime-spread-results; cost-scenario-results; lot-size-correction |
| R18 | Regime-gated, side A, held-out third | Options spread | 16 Feb to 27 Oct 2026, 171 sessions | Seen twice | 94 episodes | -48,171 | -69,524 | | | 81,465 | As R17 | Fail | cost-scenario-results, held-out table |
| R19 | Regime-gated, side B opening-move fade, no gate (selection) | Options spread | As R17 | Seen | 216 episodes | -45,947 | -96,592 | | | 1,22,887 | As R17 | Fail | cost-scenario-results |
| R20 | Regime-gated, side B, held-out third | Options spread | As R18 | Seen twice | 96 episodes | -39,970 | -61,532 | | | 55,228 | As R17 | Fail | cost-scenario-results |
| R21 | Regime-gated, side C always sell calls, no gate (selection) | Options spread | As R17 | Seen | 218 episodes | +16,970 (corrected +11,822) | -34,147 | | | 57,148 | As R17 | Only cell positive at realistic costs; negative at double; fails the drawdown limit | cost-scenario-results; lot-size-correction |
| R22 | Regime-gated, side C, held-out third | Options spread | As R18 | Seen twice | 93 episodes | +7,611 | -12,760 | | | 36,175 | As R17 | Fail | cost-scenario-results, held-out table |
| R23 | S1 call spread, 250 wide, no stop (selection) | Options spread | Apr 2021 to Sep 2024, 342 sessions | Seen (selection) | 191 | 42,959 (corrected; 38,498 before) | 13,916 (corrected; 7,984 before) | | | 50,265 (before fix) | Structures: 4 plus 2 narrow | Candidate in selection only; fails drawdown and bootstrap in last third | structures-results; lot-size-correction |
| R24 | S1 call spread, 250 wide, no stop (last third) | Options spread | 16 Feb to 27 Oct 2026, 171 sessions | Seen twice | 87 | 52,956 | 39,346 | | -9,786 (day) | 26,601 | As R23 | Fails drawdown limit (20,000) and bootstrap | structures-results |
| R25 | S3 weekly call spread, 250 wide (selection) | Options spread | As R23 | Seen (selection) | 67 | 37,957 (corrected; 60,033 before) | 27,769 (corrected; 49,335 before) | | | 31,881 (before fix) | As R23 | Candidate in selection; fails drawdown and bootstrap | structures-results; lot-size-correction |
| R26 | S3 weekly call spread, 250 wide (last third) | Options spread | As R24 | Seen twice | 30 | 73,189 | 68,504 | | -13,352 (day) | 26,723 | As R23 | Fails drawdown limit and bootstrap | structures-results |
| R27 | S2 weekly iron condor (selection) | Options spread | As R23 | Seen (selection) | 68 | 962 (corrected; -19,873 before) | -18,291 | | | 57,776 | As R23 | Dropped | structures-results; lot-size-correction |
| R28 | S2 weekly iron condor (last third) | Options spread | As R24 | Seen twice | 30 | 7,273 | -1,523 | | -22,165 (day) | 32,968 | As R23 | Dropped | structures-results |
| R29 | S4 condor entered the afternoon before (selection) | Options spread | As R23 | Seen (selection) | 68 | 2,066 (corrected; -29,261 before) | -16,610 | | | 61,994 | As R23 | Dropped | structures-results; lot-size-correction |
| R30 | S4 condor entered the afternoon before (last third) | Options spread | As R24 | Seen twice | 29 | 15,844 | 7,821 | | -12,159 (day) | 17,210 | As R23 | Dropped | structures-results |
| R31 | S1n daily call spread, 100 wide (selection) | Options spread | As R23 | Seen (selection) | 194 | 10,213 (corrected; 12,588 before) | -20,040 | | | 30,458 | Structures narrow: 2 | Not a candidate | structures-narrow-results; lot-size-correction |
| R32 | S1n daily call spread, 100 wide (last third) | Options spread | As R24 | Seen twice | 88 | 14,477 | 271 | | -6,971 (day) | 18,082 | As R31 | Not promoted | structures-narrow-results |
| R33 | S3n weekly call spread, 100 wide (selection) | Options spread | As R23 | Seen (selection) | 68 | 23,431 (corrected; 35,380 before) | 12,769 (corrected; 24,171 before) | | | 15,013 | As R31 | Closest structure: inside the drawdown limit; fails the bootstrap; forward test registered (forward-s3n-registration) | structures-narrow-results; lot-size-correction; forward-s3n-registration |
| R34 | S3n weekly call spread, 100 wide (last third) | Options spread | As R24 | Seen twice | 30 | 35,530 | 30,697 | | -6,916 (day) | 13,425 | As R31 | Fails the bootstrap bound only (about -44 a day) | structures-narrow-results |
| R35 | Eight-structure screen, WC weekly call spread 100 wide | Options spread | Apr 2021 to Sep 2024 (primary), NSE end-of-day | Never-seen for option tests at run time | 139 weeks | -6,904 | -25,387 | | | 25,360 | Trials 312 to 319 | Rejected (5 of 6 gates failed) | eight-structure-screen-results |
| R36 | Eight-structure screen, WP weekly put spread 100 wide | Options spread | As R35 | As R35 | 138 weeks | -17,360 | -35,820 | | | 48,692 | As R35 | Rejected (5 of 6) | eight-structure-screen-results |
| R37 | Eight-structure screen, MC monthly call spread | Options spread | As R35 | As R35 | 32 weeks | 1,566 | -2,928 | | | 10,136 | As R35 | Rejected (4 of 6); the only positive primary total, lost at double costs | eight-structure-screen-results |
| R38 | Eight-structure screen, MP monthly put spread | Options spread | As R35 | As R35 | 31 weeks | -18,043 | -22,666 | | | 28,746 | As R35 | Rejected (5 of 6) | eight-structure-screen-results |
| R39 | Eight-structure screen, WK weekly condor | Options spread | As R35 | As R35 | 148 weeks | -18,517 | -55,857 | | | 64,449 | As R35 | Rejected (5 of 6) | eight-structure-screen-results |
| R40 | Eight-structure screen, MK monthly condor | Options spread | As R35 | As R35 | 34 weeks | -53,721 | -62,745 | | | 70,604 | As R35 | Rejected (5 of 6) | eight-structure-screen-results |
| R41 | Eight-structure screen, CAL calendar | Options spread | As R35 | As R35 | 137 weeks | -1,469 | -22,295 | | | 23,294 | As R35 | Rejected (5 of 6) | eight-structure-screen-results |
| R42 | Eight-structure screen, STR long straddle (control) | Options spread | As R35 | As R35 | 148 weeks | -1,20,071 | -1,40,330 | | | 1,26,551 | As R35 | Rejected (control loses, as expected) | eight-structure-screen-results |
| R43 | Mandate account: Zen, all days, one lot, cautious costs | Zen replica | Jan 2022 to Oct 2026 | Seen (the account table covers the whole period) | 492 | -93,490 (ended 6,510) | | | -7,001 | 95% of account (as stated) | Mandate searches: 150 candidates | Account lost slowly; chooser stands aside | mandate-results |
| R44 | Mandate account: Zen, bullish days | Zen replica | As R43 | Seen | 407 | -83,122 (ended 16,878) | | | -7,001 | 85% of account (as stated) | As R43 | As R43 | mandate-results |
| R45 | Mandate account: Zen, bearish days | Zen replica | As R43 | Seen | 85 | -10,368 (ended 89,632) | | | -3,044 | 21% of account (as stated) | As R43 | As R43; the least bad Zen cut | mandate-results |
| R46 | Mandate account: Mirror Zen | Options spread | As R43 | Seen | 255 | -65,668 (ended 34,332) | | | -9,058 | 78% of account (as stated) | As R43 | As R43 | mandate-results |
| R47 | Mandate account: Calm Condor | Options spread | As R43 | Seen | 237 | -91,278 (ended 8,722) | | | -4,172 | 91% of account (as stated) | As R43 | As R43 | mandate-results |
| R48 | Mandate search, best bullish candidate (60 tried) | Options spread | Untouched final quarter, Aug 2025 to Oct 2026 | Seen (only the winner read on the last quarter) | | -11.1% of account (untouched period) | | | | | 60 candidates | No edge; lost | mandate-results |
| R49 | Mandate search, best neutral candidate (30 iron condors) | Options spread | As R48 | As R48 | | -55.4% of account (untouched period) | | | | | 30 candidates | No edge; lost | mandate-results |
| R50 | ETF idea 3, band rebalance, Rs 80,000 cap | ETF rotation | 18 Jan 2013 to 29 Oct 2026 (development data) | Seen (screen) | | 1,23,277 (ended 2,23,277) | | | -5,895 | 17,960 | 15 ledgers screened in total | Screen only; below the matched hold; forward ledger running | idea-screening-2026-10-30 |
| R51 | ETF idea 1, 252-day dual momentum, Rs 80,000 cap | ETF rotation | As R50 | Seen (screen) | | 1,42,255 (ended 2,42,255) | | | -11,542 | 23,671 | As R50 | Screen only; below the matched hold | idea-screening-2026-10-30 |
| R52 | ETF idea 2, 100-day trend sleeves, Rs 40,000 each | ETF rotation | As R50 | Seen (screen) | | 80,894 (ended 1,80,894) | | | -5,763 | 15,481 | As R50 | Screen only; most expensive charges (19,161) | idea-screening-2026-10-30 |
| R53 | ETF c01 trend200 (Nifty ETF above 200-day average) | ETF rotation | 13.8 years, development data | Seen (screen) | | 3.9% a year (ledger, after charges) | | | | 21,872 | 23 ETF rules; 15 ledgers | Screen; does not beat the matched hold (7.3%) | candidate-registration; universe-results |
| R54 | ETF c02 cross50_200 | ETF rotation | As R53 | Seen | | 3.3% a year | | | | 41,079 | As R53 | Screen; matched hold 6.9% | candidate-registration |
| R55 | ETF c03 absmom252 | ETF rotation | As R53 | Seen | | 4.1% a year | | | | 31,819 | As R53 | Screen; matched hold 7.0% | candidate-registration |
| R56 | ETF c04 donchian55 | ETF rotation | As R53 | Seen | | 2.4% a year | | | | 13,448 | As R53 | Screen; matched hold 5.6% | candidate-registration |
| R57 | ETF c05 rsi2_uptrend | ETF rotation | As R53 | Seen | | -0.8% a year | | | | 27,118 | As R53 | Screen; matched hold 2.8% | candidate-registration |
| R58 | ETF c06 gold_trend100 | ETF rotation | As R53 | Seen | | 4.9% a year | | | | 24,568 | As R53 | Screen; matched hold 6.4% | candidate-registration |
| R59 | ETF c07 voltarget | ETF rotation | As R53 | Seen | | 4.8% a year | | | | 22,608 | As R53 | Screen; matched hold 7.1% | candidate-registration |
| R60 | ETF c08 drawdown_filter | ETF rotation | As R53 | Seen | | 3.6% a year | | | | 19,594 | As R53 | Screen; matched hold 7.0% | candidate-registration |
| R61 | ETF c09 both_trend200 | ETF rotation | As R53 | Seen | | 4.4% a year | | | | 13,881 | As R53 | Screen; matched hold 7.0% | candidate-registration |
| R62 | ETF c10 inverse_vol | ETF rotation | As R53 | Seen | | 5.4% a year | | | | 19,237 | As R53 | Screen; matched hold 8.0% | candidate-registration |
| R63 | ETF c11 dual126 | ETF rotation | As R53 | Seen | | 6.8% a year | | | | 23,859 | As R53 | Screen; closest to its matched hold (6.9%) | candidate-registration |
| R64 | ETF c12 risk_off_to_gold | ETF rotation | As R53 | Seen | | 5.1% a year | | | | 23,789 | As R53 | Screen; matched hold 7.9% | candidate-registration |
| R65 | Volatility-scaled Nifty ETF and gold, trial 320 (rule as registered) | ETF rotation | 31 Oct 2011 to 30 Oct 2026; decisions from 31 Jan 2013 | Seen (ETF history examined in earlier searches) | 3,385 sessions | 2,04,768 (as written in the doc; the doc says "net") | 1,93,981 | | -9,038 | 43,409 | Trial 320 | Rejected: fails 5 of 6 gates; loses to its matched hold in 13 of 14 years | vol-scaled-etf-results |
| R66 | Universe search winner: dual momentum, 126 days, one ETF (never-seen May 2023 to Oct 2026) | ETF rotation | May 2023 to Oct 2026 (never-seen); chosen on 2012 to 2019, checked to May 2023 | Never-seen | 3.4 years | About 64,000 (ended about 1,64,000; approximate) | | | 10,517 (day) | 25,800 | 23 rules searched | Beat cash and buy-and-hold on the never-seen period by the doc's own edge test; the doc says the sandbox ledger is the real test | universe-results; etf-sandbox-run |
| R67 | Universe search: trend filter, 100-day Nifty ETF (never-seen) | ETF rotation | As R66 | Never-seen | 3.4 years | 8.3% a year (rupee net not given) | | | | 8,687 | As R66 | Quieter alternative; passed the bar | universe-results |
| R68 | Benchmark: buy and hold Nifty ETF (never-seen) | Benchmark | As R66 | Never-seen | As R66 | 29,000 (ended 1,29,000; 7.8% a year) | | | 3,134 (day) | 16,229 | Not an algo | universe-results |
| R69 | Benchmark: half Nifty ETF and half gold ETF held (never-seen) | Benchmark | As R66 | Never-seen | As R66 | 14.5% a year (rupee net not given) | | | 5,591 (day) | 18,723 | Not an algo | universe-results |
| R70 | Forward ETF ledgers: ideas 1 to 3 and month-end c1 ledger (trial 311) | ETF rotation | From the first month-end in the data | Forward | | | | | | | Trial 311 (c1); the ideas are in the register | Running; no result recorded in the docs read | c1-registration; etf-sandbox-run; TRIAL_REGISTER |
| R71 | Vendor decider, walk-forward (the judged view) | Stratzy vendor | Vendor daily results, walk-forward, 194 days | Walk-forward, run once | 194 days | Not after our costs (vendor: -15.8 points, -0.08 a day) | | -0.10 | | | Trials 335 to 359 | FAIL | vendor-decider-results-2026-11 |
| R72 | Vendor decider, follow all 24 algos equally | Stratzy vendor | Vendor daily results, 293 days | Walk-forward, run once | 293 days | Not after our costs (vendor: +49.8 points) | | 0.92 | | | As R71 | Observation (the pool's own average) | vendor-decider-results-2026-11 |
| R73 | Vendor best warm-up algo held: IV-Imbalance Credit Spread Overnight | Stratzy vendor | Vendor daily results, 187 days | Chosen on warm-up, held on the rest; see note | 187 days | Not after our costs (vendor: +213.4 points) | | 2.71 | | | Not a registered hypothesis | Observation only, not a result | vendor-decider-results-2026-11 |
| R74 | Vendor best in hindsight, one algo per condition | Stratzy vendor | Vendor daily results, 101 days | In-sample | 101 days | Not after our costs (vendor: +175.9 points) | | 2.67 | | | As R71 | In-sample; not evidence | vendor-decider-results-2026-11 |
| R75 | Zen calls-only forward shadow ledger (trial 321) | Zen replica | Unseen Zen trades after 23 Sep 2026 | Forward | 6 unseen call spreads so far | | | | | | Trial 321 | Running; inconclusive below 20 trades | zen-follow-registration |

### 1b. Stratzy app algos (vendor-reported daily results, live days only)

These 30 rows come from `D:\tmp\stratzy-regimes\by_condition.csv`. The vendor reports percent of allocated capital per day, without our costs. "Sum" below is the vendor's sum of daily percent. Worst is the worst single day, in percent. Cells with fewer than 20 days are reported by the file as too few and are left blank. These are not our trials and are not seen-data tests by us.

| # | Row | Family | Live days | Vendor sum (pct points) | Vendor mean a day (pct) | Worst day (pct) | Verdict in the file |
|---|---|---|---|---|---|---|---|
| V01 | Girsanov Prism Option Buying | Stratzy vendor | 2 | | | | Too few days |
| V02 | Lyapunov Pulse Option Buying | Stratzy vendor | 19 | | | | Too few days |
| V03 | Kalman Pulse Option Buying | Stratzy vendor | 10 | | | | Too few days |
| V04 | Catalyst Partial Target | Stratzy vendor | 48 | 37.25 | 0.78 | -5.78 | Observation |
| V05 | Nash Drift Option Buying | Stratzy vendor | 19 | | | | Too few days |
| V06 | Nash Pulse Option Buying | Stratzy vendor | 9 | | | | Too few days |
| V07 | Settle-Down 40% TSL | Stratzy vendor | 75 | 59.54 | 0.79 | -7.51 | Observation; loses in calm and in up trends |
| V08 | Fixed RR 1:3 (30% SL) | Stratzy vendor | 132 | 277.37 | 2.10 | -21.49 | Observation; the file calls its non-expiry days flat |
| V09 | Index Sniper | Stratzy vendor | 436 | 181.97 | 0.42 | -18.50 | Observation; all profit on expiry days |
| V10 | Aristotle Cascade Credit Spread | Stratzy vendor | 4 | | | | Too few days |
| V11 | Sookshma-Nazar 25% SL | Stratzy vendor | 72 | 106.11 | 1.47 | -7.53 | Observation |
| V12 | Fermat Umber Credit Spread | Stratzy vendor | 0 | | | | No live days |
| V13 | Regime Gate Credit Spread | Stratzy vendor | 23 | -23.21 | -1.01 | -15.41 | Observation; lost in down trends |
| V14 | Seed-Fund 40% SL FixedRR 1:3 | Stratzy vendor | 58 | -6.00 | -0.10 | -10.31 | Observation; flat to losing |
| V15 | Watchful 33% SL Grid | Stratzy vendor | 48 | 18.54 | 0.39 | -4.19 | Observation |
| V16 | SkewHunter TSL | Stratzy vendor | 325 | 147.12 | 0.45 | -12.16 | Observation; lost in up trends |
| V17 | Prudent 30%SL FixedRR 1:3 | Stratzy vendor | 47 | 35.62 | 0.76 | -14.81 | Observation |
| V18 | Delta-Rotation Credit Spread Expiry | Stratzy vendor | 89 | 130.80 | 1.47 | -20.73 | Observation; non-expiry days flat |
| V19 | Entropy Alpha | Stratzy vendor | 62 | 22.56 | 0.36 | -6.30 | Observation; lost in up trends |
| V20 | Ornstein Drift Credit Spread | Stratzy vendor | 1 | | | | Too few days |
| V21 | SkewHunter | Stratzy vendor | 325 | 194.18 | 0.60 | -11.99 | Observation; positive in every cell with 20+ days |
| V22 | Delta-Leverage Credit Spread Overnight | Stratzy vendor | 72 | 83.20 | 1.16 | -15.47 | Observation; lost on non-expiry days |
| V23 | IV-Imbalance Credit Spread Overnight | Stratzy vendor | 194 | 232.85 | 1.20 | -13.78 | Observation; positive in every cell with 20+ days |
| V24 | Damper Credit Spread | Stratzy vendor | 248 | 139.58 | 0.56 | -11.35 | Observation |
| V25 | Ratio-Return Credit Spread Exit-Early | Stratzy vendor | 71 | 50.98 | 0.72 | -15.63 | Observation; lost on non-expiry days |
| V26 | Trend Surge | Stratzy vendor | 15 | | | | Too few days |
| V27 | Gamma-Fluxer Credit Spread Overnight | Stratzy vendor | 108 | 94.45 | 0.87 | -15.56 | Observation |
| V28 | Convex Credit Spread Overnight | Stratzy vendor | 155 | 150.22 | 0.97 | -21.98 | Observation |
| V29 | Delta-Ripple Credit Spread Overnight | Stratzy vendor | 104 | 81.20 | 0.78 | -20.89 | Observation |
| V30 | Curvature Credit Spread Overnight | Stratzy vendor | 186 | 193.44 | 1.04 | -12.07 | Observation |

`D:\Github\openalgo-data\research\stratzy_candidates\` (candidates.csv, pool_24.csv) holds selection metadata only. Its README says it has no performance figures, so it adds no rows. pool_24 is the 24-algo pool used by the vendor decider (R71 to R74).

## 2. Ranking by net after costs per rupee of deepest fall

Only rows with both a rupee net after costs and a rupee deepest fall are ranked. Ratio = net / deepest fall. Benchmarks are marked and are not algos.

| Rank | Row | Net (Rs) | Deepest fall (Rs) | Ratio | Window and status |
|---|---|---|---|---|---|
| 1 | ETF idea 3, band rebalance (R50) | 1,23,277 | 17,960 | 6.86 | Screen, seen; below its matched hold |
| 2 | ETF idea 1, 252-day dual momentum (R51) | 1,42,255 | 23,671 | 6.01 | Screen, seen; below its matched hold |
| 3 | ETF idea 2, 100-day trend sleeves (R52) | 80,894 | 15,481 | 5.23 | Screen, seen; below its matched hold |
| 4 | ATM200, one lot of 65, descriptive (R02) | 1,82,171 | 38,032 | 4.79 | Seen; descriptive |
| 5 | Volatility-scaled ETF, trial 320 (R65) | 2,04,768 | 43,409 | 4.72 | Seen; rejected; the doc's "net" read as profit |
| 6 | Zen-shaped 400 call spread, VIX gate (R10) | 2,74,298 | 66,633 | 4.12 | Seen screen |
| 7 | ATM200 frozen rule, base (R01) | 1,71,325 | 43,723 | 3.92 | Seen |
| 8 | Zen-shaped 400 call spread, no gate (R11) | 2,50,501 | 66,633 | 3.76 | Seen screen |
| 9 | Benchmark: half and half fully invested, 15 years (from idea-screening; not a register row) | 3,12,758 | 87,874 | 3.56 | Benchmark |
| 10 | S3 weekly call spread 250, last third (R26) | 73,189 | 26,723 | 2.74 | Seen twice |
| 11 | S3n weekly call spread 100, last third (R34) | 35,530 | 13,425 | 2.65 | Seen twice |
| 12 | ATM100 base (R07) | 65,570 | 24,863 | 2.64 | Seen; retired |
| 13 | Universe dual momentum 126, never-seen (R66) | About 64,000 | 25,800 | 2.48 | Never-seen; approximate net |
| 14 | ATM200 timing stress e (R05) | 1,16,092 | 51,947 | 2.23 | Seen; stress |
| 15 | S1 call spread 250, last third (R24) | 52,956 | 26,601 | 1.99 | Seen twice |
| 16 | ATM200 timing stress c (R04) | 1,01,539 | 51,871 | 1.96 | Seen; stress |
| 17 | Benchmark: buy and hold Nifty ETF, never-seen (R68) | 29,000 | 16,229 | 1.79 | Benchmark |
| 18 | S3n weekly call spread 100, selection, corrected (R33) | 23,431 | 15,013 | 1.56 | Seen; closest structure |
| 19 | S3 weekly call spread 250, selection, corrected (R25) | 37,957 | 31,881 | 1.19 | Seen; pre-fix drawdown |
| 20 | S4 condor, last third (R30) | 15,844 | 17,210 | 0.92 | Seen twice |
| 21 | S1 call spread 250, selection, corrected (R23) | 42,959 | 50,265 | 0.85 | Seen; pre-fix drawdown |
| 22 | S1n daily call 100, last third (R32) | 14,477 | 18,082 | 0.80 | Seen twice |
| 23 | S1n daily call 100, selection, corrected (R31) | 10,213 | 30,458 | 0.34 | Seen |
| 24 | Regime-gated C always calls, selection (R21) | 16,970 | 57,148 | 0.30 | Seen; pre-fix (corrected 11,822) |
| 25 | S2 weekly condor, last third (R28) | 7,273 | 32,968 | 0.22 | Seen twice |
| 26 | Regime-gated C always calls, held-out (R22) | 7,611 | 36,175 | 0.21 | Seen twice |
| 27 | Eight-structure MC monthly call (R37) | 1,566 | 10,136 | 0.15 | Never-seen at run; rejected |
| 28 | S4 condor, selection, corrected (R29) | 2,066 | 61,994 | 0.03 | Seen |
| 29 | S2 weekly condor, selection, corrected (R27) | 962 | 57,776 | 0.02 | Seen |
| 30 | Eight-structure CAL calendar (R41) | -1,469 | 23,294 | -0.06 | Never-seen at run; rejected |
| 31 | Eight-structure WC weekly call 100 (R35) | -6,904 | 25,360 | -0.27 | Never-seen at run; rejected |
| 32 | Eight-structure WK weekly condor (R39) | -18,517 | 64,449 | -0.29 | Never-seen at run; rejected |
| 33 | Eight-structure WP weekly put 100 (R36) | -17,360 | 48,692 | -0.36 | Never-seen at run; rejected |
| 34 | Regime-gated B, selection (R19) | -45,947 | 1,22,887 | -0.37 | Seen |
| 35 | Zen-shaped 400, both sides (R13) | -95,791 | 2,38,468 | -0.40 | Seen screen |
| 36 | Regime-gated A, held-out (R18) | -48,171 | 81,465 | -0.59 | Seen twice |
| 37 | Eight-structure MP monthly put (R38) | -18,043 | 28,746 | -0.63 | Never-seen at run; rejected |
| 38 | Regime-gated B, held-out (R20) | -39,970 | 55,228 | -0.72 | Seen twice |
| 39 | Regime-gated A, selection (R17) | -56,509 | 75,245 | -0.75 | Seen |
| 40 | Eight-structure MK monthly condor (R40) | -53,721 | 70,604 | -0.76 | Never-seen at run; rejected |
| 41 | Eight-structure STR straddle control (R42) | -1,20,071 | 1,26,551 | -0.95 | Never-seen at run; control |
| 42 | ATM100 timing stress c (R08) | -1,18,273 | 1,24,803 | -0.95 | Seen; retired |
| 43 | ATM100 timing stress e (R09) | -1,23,412 | 1,26,907 | -0.97 | Seen; retired |
| 44 | Zen-shaped 400 put spread, no gate (R12) | -3,46,292 | 3,49,286 | -0.99 | Seen screen |

Rows R43 to R47 of the register (the Zen account and mandate rows) are on a percent-of-account basis, which gives the same ratio because every figure there is against the same Rs 1,00,000. They are: Zen all days -0.98 (net -93.5%, deepest -95%); Zen bullish days -0.98 (-83.1% against -85%); Zen bearish days -0.50 (-10.4% against -21%); Mirror Zen -0.84 (-65.7% against -78%); Calm Condor -1.00 (-91.3% against -91%).

Left out of this ranking, with the reason:
- Rows with a net but no deepest fall in rupees: R03, R06, R14, R15, and R67 and R69 (% a year only). R70 and ETF c01 to c12 have no rupee net.
- Vendor rows: R16, R71 to R74 and V01 to V30 (points or percent of allocation, no costs, no rupee figures).
- R48 and R49: loss stated as a share of the account on the untouched period only.

## 3. Ranking by t-statistic

Only rows that the docs give a t-statistic for.

| Rank | Row | t | Window and status |
|---|---|---|---|
| 1 | ATM200, one lot of 65, descriptive (R02) | 2.72 | Seen; descriptive |
| 2 | Vendor best warm-up algo held, IV-Imbalance (R73) | 2.71 | Vendor; observation only |
| 3 | Vendor best in hindsight (R74) | 2.67 | In-sample; not evidence |
| 4 | ATM200 timing stress d (not a separate row; see note) | 2.49 | Seen |
| 5 | ATM200 frozen rule, base, lot by expiry (R01) | 2.47 | Seen |
| 6 | ATM200 timing stress b (not a separate row; see note) | 2.46 | Seen |
| 7 | ATM200 timing stress a (not a separate row; see note) | 2.32 | Seen |
| 8 | Zen calls only, VIX gate (R14) | 1.84 | Seen; Jul 2025 to Oct 2026 |
| 9 | ATM100 base (R07) | 1.69 | Seen; retired |
| 10 | ATM200 timing stress e (R05) | 1.59 | Seen |
| 11 | ATM200 timing stress c (R04) | 1.37 | Seen |
| 12 | Zen calls only, no filter (R15) | 1.29 | Seen |
| 13 | Vendor follow all 24 equally (R72) | 0.92 | Vendor |
| 14 | Vendor decider walk-forward (R71) | -0.10 | FAIL |
| 15 | ATM100 timing stress c (R08) | -2.59 | Retired |
| 16 | ATM100 timing stress e (R09) | -2.68 | Retired |

The ATM200 timing runs a, b and d are not given their own rows in section 1 (see the note under section 4), but their t values are shown here from `validation-week1-2026-11.md` section 8. Their net figures are: a 1,61,657 realistic / 1,00,667 double; b 1,69,954 / 1,08,870; d 1,72,851 / 1,11,814; worst trades -8,589, -9,066 and -9,111; deepest falls 45,227, 43,708 and 44,206.

No row reaches the register's bar of about 3.8 standard errors. The forward-ledger pass lines in the registrations use a t of at least 2.0 (for example the ATM100 and the end-of-day library drafts), and the seen-data rows do not pass that either as a forward result, because they are not forward.

## 4. Top 5 after the owner's honesty rules

The rule: only rows tested on data not used to choose them, or rows with a forward ledger. Seen-data rows are excluded however good they look.

Only five rows qualify, and most of them have no costed rupee figure. The list is short because almost nothing held up.

| Rank | Row | Measure | Why it qualifies | Caveat |
|---|---|---|---|---|
| 1 | Universe search winner: dual momentum 126 days, one ETF (R66) | Net about Rs 64,000 on Rs 1 lakh; deepest fall Rs 25,800 (ratio about 2.5) | Never-seen May 2023 to Oct 2026 | One never-seen period of 3.4 years with a gold rally; chosen from 23 rules; 2011 to 2026 ETF data is not fully independent; costs are the doc's itemised model |
| 2 | Universe search: trend filter, 100-day Nifty ETF (R67) | 8.3% a year; deepest fall Rs 8,687 | Never-seen May 2023 to Oct 2026 | Rupee net not given; the doc calls it the quieter alternative |
| 3 | Benchmark: buy and hold Nifty ETF, never-seen (R68) | Net Rs 29,000; deepest fall Rs 16,229 (ratio about 1.8) | Never-seen; reference only | Not an algo; shown so the two rules above can be read against it |
| 4 | ATM200 Sandbox bot, forward (R06) | Net -Rs 4,774 after charges on 2 closed trades | Forward ledger in Sandbox | Two trades; the only forward run with real trades, and it is negative so far |
| 5 | Zen calls-only forward ledger (R75) | No figures yet | Forward ledger on unseen Zen trades | Six trades so far; the docs call it inconclusive until 20 trades, and judged after 30 or by 31 May 2027 |

Not in the top 5, and why:
- Vendor IV-Imbalance held (R73), t 2.71, is the strongest t in the file. It is a vendor figure with no costs. The doc does not say cleanly whether its warm-up choice used the same days as the 187 days scored, so it qualifies only if that is read as out-of-sample. It is an observation, not a result.
- Vendor decider walk-forward (R71), t -0.10. It is the honest out-of-sample test in the file, and it failed.
- ETF screens c01 to c12 and ideas 1 to 3 are on the same 13.8 years the screen was built on. Their forward ledgers have no results yet.

## 5. Studies with no P&L, and drafts not run

These are not algos and are not ranked. They are listed so nobody reads them as missing.

- Linkage study, 292 pairs, and its first-to-second-half verification (`linkage-study-results.md`). Result: links exist for the gap; none for direction.
- Horizon study, 1,420 pairs (`horizon-study-results.md`). No direction predictor.
- Domino chain, 1,131 plus 58 pairs (`domino-chain-results.md`). Second domino almost absent.
- Intraday momentum, 12 pairs (`intraday-momentum-results.md`). None verified.
- Range model (`range-model-results.md`). Calibrated, but the registered test failed on rank correlation and R-squared.
- Variance risk premium (`vrp-results.md`). Premium exists in payoff points; the premium gate failed. No P&L with costs.
- Zen 36 side-rule cells (`stratzy-comparison.md`). 34 of 36 lost in the last third; only the two survivors are in the table, and the per-cell figures for the other 34 are not all in the text read.
- Daily real-price grid of 48 variants: 33 of 48 lost (`stratzy-comparison.md`). Cell figures not reproduced here.
- Drafts never run: `calm-skip-registration-DRAFT-2026-11.md`, `bulk-screen-plan-DRAFT-2026-11.md`, `eod-library-registration-DRAFT-2026-11-17.md` and its READER version. No trial counted.

## 6. Context for the reader

- The best rows on the rupee ratio are ETF screens, and they are on the development data. Their ratio rewards a small position: each one holds less than its matched hold and shows a smaller fall for that reason. The docs say so.
- The best option-spread numbers (ATM200, Zen-shaped 400) are on the same 2 years of candles, and the ATM200 and Zen 400 call-gated runs have the same trade count (388). They are very likely the same sessions, so they are not independent evidence of each other.
- The lot fix changed the structure and regime rows. Corrected figures are used where the doc gives them. The eight-structure screen is not in the list of re-run studies, so its figures may be on the pre-fix lot basis; the doc does not say.
- The ATM200 family has four stress and filter runs, all on candles already studied. Its forward evidence is 2 Sandbox trades.
- Honest warning: about 361 to 362 trials are on the register. The best of many tried is the most likely to be luck. The top seen-data t of 2.72 is a descriptive rerun of a rule picked on the same candles, and no seen-data row reaches the register's bar of about 3.8.
