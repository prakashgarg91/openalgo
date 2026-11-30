# ETF core: the frozen rule and a one-page order guide (30 November 2026)

For the owner to READ. Nothing here buys anything; the owner places every order, in their own account, by hand.
General information, not investment advice.

## What the evidence actually says (read this first)
- The rule is "c11 dual126" from docs/algos/candidate-registration.md, the same one run in the forward ledgers
  (strategies/examples/etf_momentum_rotation.py, ETF_MODE best, lookback 126).
- Screening on 13.8 years of development data, Rs 1,00,000: 6.8 percent a year, deepest fall Rs 23,859, charges
  Rs 6,645. A plain hold with the same average exposure made 6.9 percent. So the rule did NOT beat simply holding the
  same mix of equity and gold; most of its result is owning equities and gold, and some risk reduction from cash.
- Forward ledgers: about 15 sessions, a few percent: nothing can be read from that yet. The 252-session verdict is not due
  before about November 2027.
- Planning range (both reviews agree): 6 to 10 percent a year nominal after costs, before personal tax, with losing
  years possible (it lost in 2013, 2018, 2022 and 2024). It is a steady base, not a 30 to 40 percent engine.

## The frozen rule (do not tune)
- Universe: NIFTYBEES (Nifty 50 ETF) and GOLDBEES (gold ETF), or cash.
- Decision: once a month, on the first trading day, at about 15:15, using closing prices up to the previous day.
  Compare the 126-trading-day return of each ETF. If the higher of the two is above zero, hold that ETF. If neither
  is above zero, hold cash.
- Size: Rs 25,000 of the current Rs 32,041 goes to the rule, Rs 7,000 stays as cash for costs and safety. At Rs 1 lakh:
  Rs 80,000 rule, Rs 20,000 cash. Whole units only. Leave an unchanged position alone; trim only if it has grown more
  than 5 percent past its cap at a month end.
- No other change is allowed: lookback, the two ETFs, the cash rule and the monthly timing stay as written.

## One-page order guide (monthly, about 10 minutes)
1. First trading day of the month, about 15:00: open the OpenAlgo Python page, run the ETF ledger in DRY_RUN
   (it prints the 126-day returns and the order it would place). Or work it out from any chart: close of the previous
   day divided by the close 126 trading days earlier, for each ETF.
2. Decide by the rule above: Nifty ETF, gold ETF, or cash.
3. If the answer is the same as last month: do nothing.
4. If it changed: in your Upstox app, sell the old ETF first with a LIMIT order near the last traded price (a few paise
   inside it so it fills), wait until it is complete, then buy the new ETF with a LIMIT order. Delivery (CNC) product.
   Whole units; keep Rs 7,000 aside.
5. Write down the date, the ETF, the price, the units and the charges in a simple sheet. Compare the order statement
   and the contract note with your sheet at month end. Any difference you cannot explain: stop and tell me.
6. Do not add money or trade in between. Skip nothing. If you miss a month, follow the rule the next trading day.

## Stop and review lines (fixed now)
- Review, do not panic-sell: any single month down more than 8 percent of the Rs 25,000, or a total fall of Rs 6,000.
- Stop the rule and tell me: a rejected or part-filled order that leaves you in the wrong ETF, or a difference between
  your sheet and the contract note.
- Tax and charges: delivery charges, STT and taxes apply on each switch; gains are taxed under the capital-gains rules
  (holding period decides the rate; confirm with a chartered accountant). The replay's itemised costs are about 0.7
  percent of capital a year.

## What I will do and not do
Do: keep the forward ledgers running, report the monthly signal on the first trading day, compare a month's real fills
with the replay. Not do: place or approve any order, change the rule, or add a second rule.
