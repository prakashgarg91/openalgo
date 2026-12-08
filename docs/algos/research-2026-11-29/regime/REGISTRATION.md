# Regime switcher on Nifty futures, registered 27 Nov 2026 before any result was seen

Asked for by Prakash on 27 Nov 2026 (one algo per market condition, using open interest). Written and frozen before the first run. Data: NSE end-of-day Nifty futures and options 2015-01-01 to 2026-10-30 (openalgo-data/nse_fo_eod) and India VIX daily closes. Trial numbers in his register would be about 362 to 364.

## Signals at each day's close (nothing from the future)
- Trend: near-month futures close above its 50-day average AND above its close 20 sessions ago = up; below both = down; otherwise sideways.
- Fear: India VIX close above the 80th percentile of its own past 250 closes = high fear.
- Futures open-interest reading over the last 5 sessions (all futures expiries summed): price up and OI up = long build-up; price down and OI up = short build-up; price up and OI down = short covering; price down and OI down = long unwinding.
- Put-call ratio: total put OI / total call OI across all option strikes and expiries that day.

## Strategy A (fixed expert rules, no tuning)
- Up trend, not high fear, not short build-up: LONG one unit.
- Down trend and short build-up: SHORT one unit.
- Everything else: FLAT.

## Strategy B (walk-forward learner)
Six market conditions: up/down/sideways x fear high/normal. Each January, for each condition, pick LONG, SHORT or FLAT by which earned most (after costs) over the previous 3 calendar years in that condition; FLAT unless the best choice earned more than 2% a year in it. Apply the picks to that year only. First traded year 2018.

## Trading and costs
Position set at close of day t, held on the near-month contract to close of day t+1 (on expiry day, next month's contract). One unit = 1x notional, no leverage. Costs per side: STT on the sell side (0.01% to Mar 2023, 0.0125% to Sep 2024, 0.02% after), exchange 0.002%, stamp 0.002% on buys, brokerage 0.002% (Rs 20 on about Rs 10 lakh), GST 18% on brokerage and exchange, slippage 1 index point. A position held through expiry pays one roll (close and reopen). Second run at doubled costs.

## Benchmarks
Buy and hold the near-month future (with roll costs); long above the 200-day average else flat.

## Pass bar
Against buy and hold over 2018 to 2026: higher return per unit of risk (Sharpe) AND smaller worst fall, at both cost levels, AND the daily excess return over buy-and-hold has t of at least 3.8 (his register: 0.025 / about 362 trials). Anything short of that is a rejection, reported as such. A replay on history can only reject; a pass would only earn a sandbox forward test.

Note added before the first run: the put-call ratio is recorded for description only; neither strategy uses it.
