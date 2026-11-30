# Pre-registration: skip calm days in the 200-wide call credit spread (frozen 30 November 2026)

STATUS: FROZEN

Status: DRAFT for the owner's yes. Nothing run, no trial counted yet. If approved, this file and its code are frozen
by one commit; a defect found later may be fixed, but the re-run counts as a new trial.

## Why

The 26 Nov research (validation-week1-2026-11.md, section 10) found that the 10:15 at-the-money straddle exceeded the
move to expiry on 71 percent of days when the previous VIX was at or above its trailing 60-session median, and on
59 percent below it, with the straddle about equal to the move on calm days before costs. A public study read on
23 Nov also found option selling lost money in the calmest third of the market. Question: does skipping calm days
improve the frozen 200-wide rule?

## The rule (identical to the frozen 200-wide rule plus one extra skip)

All of services/algos/atm200_rule.py (width 200, VIX gate at 20, credit floor 5, target 31 percent, stop 250 percent,
exit 15:00 next session, lot by expiry), PLUS: skip the day when the previous session's India VIX close is BELOW the
median of the 60 India VIX closes on the 60 sessions strictly before that previous session (fewer than 30 closes: no skip). The 60-session
window is the one already used on 26 Nov and is not searched.

## The honest limit of past data

The 5-minute option bars (Oct 2024 to Oct 2026) are the window on which the rule was found, and the calm split was
looked at on 26 Nov. A past replay therefore cannot confirm the idea; it is run once as a DESCRIPTION. Fewer days
also means fewer trades (about half), so its t-statistic will be lower by arithmetic.

## Steps and pass lines (fixed now)

1. One replay on the stored bars with the six timing settings (base, a to e): trades, net realistic and doubled, t,
   worst trade, deepest fall, plus the trades the calm skip removes, on their own. One counted trial.
   Stop sign: if the combined run (e) with the calm skip is no better than the frozen rule's combined run
   (Rs 1,16,092 net) on net rupees AND per trade, the idea is retired; fewer trades with the same or lower profit
   is not an improvement.
2. If it passes step 1: a forward SHADOW ledger (as built for the 100-wide test: no orders, from stored one-minute
   candles), judged after 30 completed trades with the owner's pre-set lines: net positive at realistic costs and
   better per trade than the counted Sandbox bot over the same days. Anything else is a fail.
3. A pass never changes the frozen rule by itself; it is shown to the owner with the evidence.

## What it will not do

Search the window, the gate level or any other setting; touch the frozen rule or its Sandbox bot; place an order.

## Cost and risk

One worker job (GLM 5.3 Flash) to add the skip to the stress replay, one run. The trial count rises to about 362.
Risk: low. The chance of a lucky false find on a half-sample is real; step 1 is a stop sign only, never a pass.

## Result (30 November 2026): stop sign NOT MET, so step 2 (forward shadow ledger) is allowed; this is NOT a pass

One run (trial 362), six timing settings, same 388 gated trades split by the calm rule:

| Run | Gated net (realistic) | Gated + calm skip: trades, net, per trade, t | Deepest fall gated -> calm skip | Calm-skipped trades |
| --- | --- | --- | --- | --- |
| base | 1,71,325 | 164, 76,713, 468, 1.76 | 43,723 -> 20,870 | 224, net 94,612 |
| e_all (all timing together) | 1,16,092 | 164, 69,991, 427, 1.57 | 51,947 -> 20,617 | 224, net 46,102 |
| c intrabar stop | 1,01,539 | 164, 66,015, 403, 1.48 | 51,871 -> 21,507 | 224, net 35,524 |

Reading: the stop sign (calm-skip e_all no better than the frozen rule on BOTH net rupees and per trade) is NOT MET,
because per trade rises (Rs 427 against Rs 299) while net rupees fall (Rs 69,991 against Rs 1,16,092). The skip removes
58 percent of the trades, and those trades were profitable on average (base Rs 94,612), so it gives up profit to cut
the deepest fall by about half (Rs 20,600 against Rs 51,900). It is a smaller, calmer version of the same rule, not a
better one: t falls (1.57 against 1.59, 1.76 against 2.47) because the sample is smaller. This is seen data; the
idea earns only a forward shadow ledger, judged after 30 completed trades (about 4 to 5 months at about 6 trades a
month) against the pre-set lines. The ledger is not built yet.
