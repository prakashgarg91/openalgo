# ChatGPT (GPT-6.2, Medium effort; no "Astra" model in his picker) review of the 29 Nov results
Chat title in his ChatGPT: "Quant Strategy Review".

## What it said (summary in my words)
- Conclusions mostly sound; rejecting non-significant results is good discipline.
- Flaws to fix: fixed 1.3% dividends (use real Nifty TRI); gold proxy misses import duty and domestic premium; tax regimes changed over time; check HMM uses filtered not smoothed probabilities; futures costs and rollover; OI must be known before the trade; use block-bootstrap t-stats; the switcher depends on 2020.
- Core: half Nifty/half gold is sensible but 50% gold may be hindsight. Test 50 India / 20 gold / 20 global / 10 debt (its preferred) and 60/20/20.
- Strategy worth testing: cross-sectional stock momentum, like Nifty200 Momentum 30 (Nifty 200 universe, vol-adjusted 6 and 12 month returns, top 30, rebalance every 6 months, next-day execution, benchmark Nifty 200 TRI). Beating 15% after tax is unproven.
- Stop optimising regime indicators; keep Nov 2026 onward as untouched forward test.

## My check against the code
- HMM/jump: no look-ahead. Each day's state uses only the 250 days up to that day (last point of predict_proba = filtered), traded with 2-day shift.
- OI point is fair for the futures switcher: signal used close-of-day OI and traded at that same close. Fixing it can only weaken a strategy already rejected.
- Dividends and gold proxy caveats were already stated; they change levels, not the t-stat conclusions.
- Stock momentum cannot be tested with current data: openalgo-data nse_fo_eod holds only Nifty. Needs NSE equity bhavcopy history (blocked here) via a local download script.
