# Fast market-condition detection on Nifty, plan frozen 29 Nov 2026 before running

Question: can a regime model spot a bad market early enough to beat holding Nifty, out of sample?
Models (2 states each, from the published literature): (1) statistical jump model (Shu, Yu, Mulvey 2024) on exponentially weighted return and downside-risk features (half-lives 5, 10, 21 days), jump penalty shown for 10, 30, 100 (no picking); (2) Gaussian hidden Markov model on the same features.
Protocol: train on all data before each calendar year, refit every January, first traded year 2011. Each day the state is inferred from data up to that close only; position changes at the next close (one-day delay). Good state = hold Nifty (price index +1.3% dividends); bad state = cash at 6% a year. Costs 0.1% a side.
Report: yearly return, Sharpe, deepest fall, switches, how many days after the start of the big falls (2011, 2015-16, 2018, Mar 2020, 2022, 2024-26) the model turned bad, and t of the daily excess return over holding.
