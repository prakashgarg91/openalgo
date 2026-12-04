# Go or no-go file: ATM 200-wide call credit spread (DRAFT, started 26 Nov 2026; final due about 19 Dec 2026)

GPT-6-Astra's week-4 file (docs/algos/astra-review-2026-11-23.md). Filled as evidence arrives. The decision is the
owner's; this file states the evidence and a recommendation.

## 1. Capital and limits (owner, 25 Nov)
- Real cash Rs 32,041; funding of about Rs 26,000 only after a go.
- Pilot limits: daily loss budget Rs 5,000, pause at Rs 10,000, max 3 entries a week, skip any trade whose largest
  loss does not fit. Budget rises to Rs 10,000 for one lot only after 10 closed counted Sandbox trades net positive
  after charges, no machinery failure, and a go.
- One lot's largest loss: (200 - credit) x 65, about Rs 6,500 to 9,100.

## 2. Past-data evidence (all on data already looked at; about 361 trials so far)
- Replay, lot by expiry: 388 trades, net Rs 1,71,325 realistic, t 2.47, deepest fall Rs 43,723.
- At one lot of 65: net Rs 1,82,171, t 2.72, deepest fall Rs 38,032.
- Timing stress, combined: net Rs 1,16,092 (lot by expiry), t 1.59; the stop checked inside each bar is what hurts.
- Filters: the 21 gate-skipped days lost; gated beats ungated (weak, 21 trades).
- Weekly premium exceeded the following move on 64 percent of days, mostly in the nervous half of VIX.
- Costs match official rates; lot table fixed (January 2025); 20 trades hand-checked.
- 100-wide version retired by its own stop sign (trial 360).

## 3. Sandbox evidence (to be completed)
| Trade | Entry | Exit | Reason | Net after charges |
| --- | --- | --- | --- | --- |
| 1 | 18 Nov | 19 Nov 15:00 | time | Rs -2,954 |
| 2 | 25 Nov | 26 Nov 15:00 | time | Rs -1,820 |

| 3 | 27 Nov 10:16 | none | ENTRY FAILED: the hedge bought at 83.40, the limit sell of the sold call (163.55) did not fill and was cancelled by the bot's timeout; flattened by hand at 13:02, hedge sold at 39.65 | not booked in trades.csv; the stranded hedge cost 43.75 points, about Rs -2,844 before charges |

| 4 | 30 Nov 10:16 | none | ENTRY FAILED: the hedge limit buy (44.65, the ask) did not fill and was cancelled; nothing was open | no trade, no cost |

| 5 | 3 Dec 10:16 (sold 25600CE 211.70, bought 25800CE 119.70, credit 92.0) | 4 Dec 15:00 | time (target and stop not reached; the spread was Rs 985 to Rs 2,340 gross down during 4 Dec) | exit value 121.95 points, gross Rs -1,947, net Rs -2,094 after charges |

Trade 5 is the first entry and exit with the marketable-limit fix and auto-unwind live: both legs filled at once, the exit ran on time, no alert beyond the normal ones. Counted ledger after trade 5: 3 closed trades, cumulative net Rs -6,867, 0 of the 10 net-positive trades the budget raise needs; no machinery failure since the fix (the 27 and 30 Nov failures are before it and still count as failures for the owner's condition). 1 Dec was a correct expiry-day skip; 2 Dec was missed (PC off after about 09:35, not a bot fault).

Cause of both failed entries (27 and 30 Nov), found 30 Nov: limit orders at the bid/ask touch do not fill in Sandbox when the
last traded price is outside the touch. Fixed 30 Nov (marketable limits: sell at the lower of bid and last, buy at the
higher of ask and last), plus an optional automatic unwind of a lone hedge. Both count as execution failures for the
owner's "no machinery failure" condition; the fix is tested and the counted bot runs it from the next entry.

Machinery event, 27 Nov: the safety design worked (alert at 10:17, nothing re-sent, state flagged) but the lone hedge sat
open for 2 hours 45 minutes because the owner was away; a live run would have carried a one-sided long call for the same
time. Counts as an execution failure for the owner's "no machinery failure" condition. Lesson to decide: should the bot
unwind a lone hedge at market after a few minutes instead of waiting for a person (owner decision, not changed).

Machinery: first cycle end to end clean; failure drills passed on a separate test bot (25 Nov). Missed days:
20 Nov (PC off), 24 Nov (holiday, correct), 23 Nov (expiry day, correct skip).

## 4. Execution
Sandbox fills within about Rs 42 of screen prices on trade 1. Untested live: partial fills, a refused hedge, a stale quote.

## 5. Recommendation (to be written on the due date)
Fixed now so it is not shaped by the result: GO for a one-lot manual pilot only if all hold on the due date:
(a) no machinery failure in the counted Sandbox trades; (b) the owner's 10-trade condition is met, or the owner
chooses to start under the Rs 5,000 budget (in which case no trade fits and the pilot simply waits);
(c) funding is in place. Otherwise NO-GO for now, Sandbox continues.
