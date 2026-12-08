# Regime switcher results, run once on 27 Nov 2026 (registration in REGISTRATION.md)

Period scored: 2018-01-01 to 2026-10-30, Nifty near-month futures, 1x notional. Returns are above what idle cash earns (futures already price in interest), so add the cash rate to every row for a cash-plus-futures account.

| Strategy | Yearly return | Sharpe | Worst fall | Trades | t vs buy-and-hold |
| --- | --- | --- | --- | --- | --- |
| Buy and hold | 3.7% | 0.30 | -40.8% | 1 | - |
| Long above 200-day average | 1.3% | 0.17 | -23.4% | 84 | -0.73 |
| A: expert rules (trend, VIX, futures OI) | 9.1% | 0.78 | -17.5% | 601 | 0.57 |
| B: walk-forward learner (6 conditions) | 4.2% | 0.42 | -28.6% | 261 | -0.08 |

Doubled costs: A 7.8%, Sharpe 0.68, worst fall -19.2%, t 0.47; B 3.2%, t -0.16.

By year, A: 2018 -3.9%, 2019 -9.8%, 2020 +76.7%, 2021 +22.6%, 2022 0.0%, 2023 +11.7%, 2024 -1.7%, 2025 +4.4%, 2026 -1.0%.
Without 2020: A 2.9% a year (Sharpe 0.30) against buy-and-hold 3.4% (Sharpe 0.24); A's worst fall -17.5% against -27.7%.

Verdict against the frozen bar: A passes Sharpe and worst fall at both cost levels but its t of 0.57 is far below 3.8, and its gain comes almost entirely from the 2020 crash and rebound. B fails every gate. Both REJECTED. What A does show: it roughly halves the worst fall without giving up return outside 2020, which is risk control, not a profit edge.

Descriptive only (next-day Nifty move, basis points, 2018+): short build-up -6.2 (577 days) against +3.9 to +9.3 for the other OI readings; highest put-call-ratio fifth +8.9 against -2.6 to +5.5. A typical day moves about 100 bp, so these gaps are around 1 to 2 standard errors: hints, not edges.
