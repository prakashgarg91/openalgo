# Does the ATM 200 stop rest at the broker? (check of 7 Dec 2026)

Asked for in the ZCode review "GLM 5.4 backtesting strategy switching prompts" (6 Dec 2026): before the
sandbox-mode forward test, confirm whether the stop-loss actually rests at the broker.

## Answer: no

The ATM 200 stop is not an order. It is a decision taken by the 5-minute `check` run on the owner's
computer, and nothing is left resting at the broker or in the Sandbox order book between checks.

Evidence in the code (main at 052f16c):

- `services/algos/sandbox_bot_atm200.py`, `enter_spread`: the entry sends two `LIMIT` orders (hedge buy,
  then the call sell). Nothing else is placed after the fills.
- `check_spread` reads both last prices, computes the spread value and calls `rule.exit_decision`;
  only when it returns `stop`, `target` or `time` does `_close` send two `MARKET` orders (buy back the
  call, then sell the hedge).
- No call in the bot or its base `services/algos/sandbox_bot.py` uses `SL`, `SL-M` or the GTT
  endpoints. `services/algos/live_executor_atm200.py` subclasses the same bot and changes only the
  label, prefix, venue and guards, so a Live run would behave the same way.
- The test `test_nothing_rests_at_the_broker_so_the_stop_needs_the_five_minute_check`
  (`test/test_algos_sandbox_bot_atm200.py`) now pins this: past the stop with no check run, nothing
  moves; the next check closes with `MARKET` orders. Adding a resting order is a deliberate change and
  must update that test.

## What this means

- The stop fires only while the computer, OpenAlgo and the scheduled task are all running. Days with
  no checks so far: 20 Nov (PC off), 2 Dec (PC off after about 09:35). On 27 Nov a lone hedge sat
  2 h 45 min because the AI session had run out of usage. None of these had a spread open past its stop, so no
  loss came from it, but the gap is real.
- The schedule leaves part of each exit day unwatched. The runbook says checks run 09:20 to 15:25;
  the code's own note says 10:20 to 15:00. Whichever the Windows task uses, a gap at the 09:15 open is
  seen only at the first check.
- The hedge, not the stop, is the hard limit. The bought call 200 points above caps the loss at the
  width minus the credit: about Rs 6,500 to 9,100 for one lot of 65 (go-no-go draft). The stop at
  250 percent of the credit cuts losses earlier only when a check runs.
- The infrastructure for a resting stop exists: the Sandbox engine holds `SL` and `SL-M` orders in
  "trigger pending" and fires them on the last price (`sandbox/execution_engine.py`), and the Upstox
  plugin has GTT place, modify and cancel (`broker/upstox/api/gtt_api.py`). The bot simply does not
  use them.

## Why a resting order cannot copy the rule exactly

The rule's stop is on the spread value (sold call minus bought call), checked on bar closes. A
resting order sits on one contract's price. A stop-loss buy on the sold call at 250 percent of the
credit fires earlier than the rule whenever the hedge has also risen, so it would change the counted
trades. A resting order can only be a disaster backstop set well past the rule's stop, and then it
also changes what the replay measured unless the replay is re-run with it.

## Options for the sandbox-mode forward test (not built; for the owner's pick)

1. Keep as is, and count any missed check as a machinery failure (already the owner's rule). The hedge
   stays the hard limit. No change to the frozen rule or the counted ledger.
2. Add a watchdog, not an order: alert on Telegram when a spread is open and no check has run for
   10 minutes in market hours. No change to trading; catches PC-off days at once.
3. Add an opt-in disaster backstop: after both legs fill, rest one `SL` buy on the sold call at a
   pre-registered level well past the rule's stop (for example the price at which the spread would be
   near its full 200-point width), cancelled before every normal exit. This is a new trial: register it
   before any code runs, replay it on the stored candles, and run it on a separate drill bot first.

Recommendation: option 2 now (cheap, no trading change), option 3 only as a registered trial before
any funded pilot. Live trading stays off throughout.
