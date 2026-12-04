# Pre-registration: Rs 1,000 take-profit with a Rs 1,000 stop on the 200-wide spread (4 December 2026)

STATUS: FROZEN with the commit that adds this line (owner, 4 Dec 2026: "if it is not based on minute candles, how can we say there would be a loss, as we can stop the loss at 1000 also"). Trial 371. Nothing has been run.

## The owner's point, and what the first lock test did and did not show
The lock test (trials 369 and 370, profit-lock-registration-2026-12.md) used the stored 5-minute option bars, not minute bars: the lock saw bar closes and closed at the next bar close. Our option history is 5-minute only (minute option candles exist only for contracts captured nightly since November); Nifty itself has minute bars. So it cannot show what a lock watching every minute would do. It also had no tight stop: the losses stayed as large as the frozen rule makes them (Rs 6,500 to Rs 9,175), while winners were cut at Rs 1,000. A tight stop is the missing half, and this trial tests it.

## Rule
The frozen 200-wide spread, its combined timing variant as the control (entry on the next bar close). Two exits added to it, both on gross rupees at the lot of that expiry:
- Take profit: when a bar close shows a gross gain of at least Rs 1,000, close both legs at the next bar close.
- Stop: when the worst price inside a bar (short call high minus long call low) shows a gross loss of at least Rs 1,000, close both legs in that bar at the worse of the Rs 1,000 level and the bar's opening spread, capped at the 200-point width. An overnight gap that opens past the stop fills at the open, so the loss can exceed Rs 1,000; that is part of the result, not an error.
The frozen target, stop and time exit still apply if they come first. One entry a day, so no further entries.

## Limits
Seen data, 388 trades, 5-minute bars: it can reject the rule and can never prove it. A minute-level version needs minute option data, which only the nightly capture is building (since November).

## Pass lines (fixed now), against the control, same 388 trades
All of: net after realistic charges above zero; net at doubled charges above zero; deepest fall no worse than the control's; the 5th percentile (worst 5 percent) of single-trade net no worse than minus Rs 2,500, which checks that the Rs 1,000 stop really holds; the paired improvement per trade (rule net minus control net, resampling whole weeks 2,000 times) has a 95 percent lower bound above zero. Anything else is a fail.

## Prior, written before the run
The spread's value moves by Rs 1,000 (about 15 points) on ordinary swings, so a Rs 1,000 stop will fire often on noise and the overnight gap will skip it on bad days. Likely FAIL on net and on the stop-holds line.
