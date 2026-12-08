# ETF dual momentum: independent check, plan frozen 29 Nov 2026 before running

Rule under test (from openalgo docs/algos/universe-results.md): on each month's last trading day, compare the 126-day return of Nifty and of gold in rupees; next day at the close hold whichever rose more, if it rose; otherwise cash at 6% a year.

Data (Yahoo ETF prices are blocked from this machine, so rebuilt from openalgo-data): Nifty 50 price index plus 1.3% a year for dividends, less 0.05% fees (NIFTYBEES stand-in); gold = COMEX gold futures x USD/INR, less 0.8% fees (GOLDBEES stand-in; ignores Indian import-duty changes). 2008 to Oct 2026, so 2008-2011 is new data the original never saw.

Costs 0.15% a side per switch. After-tax version: gains taxed when sold, 20% if held under a year and 12.5% after, losses carried forward; holds taxed once at the end at 12.5%.

Checks: lookbacks 63/126/189/252 days (plateau); periods 2008-11 (new), 2012-Nov 2019, Nov 2019-May 2023, May 2023-Oct 2026; benchmarks Nifty hold and half-Nifty half-gold rebalanced yearly; t of monthly return over the half-and-half hold; share of rolling 3-year windows that beat it; worst year and deepest fall.
Pass for "worth running forward in sandbox": beats the half-and-half hold after tax over the full period and in at least 3 of the 4 periods, with a deepest fall no worse than Nifty hold's.
