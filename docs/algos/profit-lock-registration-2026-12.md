# Pre-registration: daily profit lock on the 200-wide spread, Rs 1,000 and Rs 500 (4 December 2026)

STATUS: FROZEN with the commit that adds this line (owner: "Yes, build both", then "go forward", 3 Dec 2026; design reviewed with GPT-6.2 Astra in the Codex app, which changed no file). Trials 369 (Rs 1,000) and 370 (Rs 500). Nothing has been run.

## Rule
The frozen ATM 200-wide call credit spread exactly as registered (enter 10:16 with its VIX gate and credit floor, target 31 percent, stop 250 percent of credit, exit 15:00 next session, lot by expiry). The control is its combined timing variant (e_all: entry on the next bar close, stop checked inside the bar, exit on the next bar after it is decided), because that is the realistic one. The lock copy is the same trade with one addition: on any 5-minute bar whose close puts the open spread at a gross profit of at least the lock (Rs 1,000 for trial 369, Rs 500 for trial 370, at the lot of that expiry), both legs are closed together at the NEXT bar close, the short leg bought back first in the accounting, and the trade is over. If the target, stop or time exit is decided first, nothing changes. Only one entry a day exists already, so "no more entries today" needs no extra rule.

## Data and limits
The stored 5-minute option bars of the 388 replayed trades (Oct 2024 to Oct 2026), already looked at many times. The data can reject a lock; it can never prove one. A minute-by-minute lock cannot be replayed on 5-minute bars, so the lock sees only bar closes; the real minute-level effect needs forward data. Charges are the stored official costs, reported at realistic and doubled.

## Pass lines (fixed now), per lock, against the control, same 388 trades
All of: net after realistic charges above zero; net at doubled charges above zero; deepest fall (day sequence, trade net) no worse than the control's; the lock trade is exited early on at least 100 trades (otherwise it is idle and reported as such); a paired improvement (lock net minus control net, per trade, resampling whole weeks 2,000 times) whose 95 percent lower bound is above zero. Anything else is a fail.

## What each outcome permits
Pass: eligibility for a forward shadow ledger of that one lock beside the control, 60 trades; never a real order, never a change to the counted Sandbox bot. Fail: the lock is retired as tested; nothing is tuned. The Rs 500 trial is judged on its own lines and not as a rescue of the Rs 1,000 trial.

## Honest prior, written before the run
Break-even at Rs 1,000 a win against Rs 6,500 to 9,100 losses is a win rate of 87 to 90 percent; the control wins roughly six in ten. A lock lifts the win rate by cutting winners, so the expected result is FAIL on the paired improvement.
