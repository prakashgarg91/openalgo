# Review of Prakash's trading repos, 27 Nov 2026 (read-only)

## What each holds
- **openalgo (fork, his work in docs/algos and scripts):** sandbox bots, trial register (~361 trials), ATM200 call spread (backtest reproduces at Rs 1.8 lakh, mostly from Nifty falling; see atm200 files), ETF dual momentum (15.7%/yr vs 14.5% for 50/50 hold on unseen years), many rejected studies.
- **openalgo-data:** the most valuable asset. 2 years of 5-minute Nifty option candles (Oct 2024 to Nov 2026), Nifty 1-minute since 2022, NSE end-of-day futures and options with open interest 2015-2026, India VIX and 40+ global daily series, bid-ask snapshots, sandbox recorder.
- **trading-rex-ai:** Zen-style 400-wide credit spread "champion" plus ~12 challenger arms. Its Rs 2,37,819 / 204-trade backtest replays Zen's own trade dates on daily prices with older exits; on real 5-minute candles the same trades range from -Rs 8.16 lakh to +Rs 3.15 lakh depending on fill, and Zen's chosen days beat random days with p = 0.29. Verdicts 041, 063, 064, 066, 080, 099 all reject. Forward paper: 0 of 9 closed primary trades; challenger calls_only_nogap 9 trades, -Rs 3,379.
- **market-algo-creator-selector:** best engineering for honest testing (purged walk-forward, bootstrap, cost stress, Indian cost model, data availability contracts), but no data downloader and no stored results. Cost rates default to zero.
- **ecodata:** free collectors (500 stocks via yfinance, VIX, global indices, news sentiment, financial statements). Its backtest is not trustworthy: same-bar fills, survivorship bias, inflated Sharpe, news legs fixed at neutral in tests.
- **timesfm:** only ever run on a synthetic random walk; no accuracy measured on any market.
- **Forked public projects** (QuantDinger, TradingAgents, AI-Trader, Vibe-Trading, backtesting.py, tradingview-mcp, PowerTrader_AI, llm-agent-trader, banbot, openevolve): other people's tools, not reviewed in depth; none holds tests on his data.

## Build on
1. openalgo-data as the single data source.
2. market-algo-creator-selector's validation and cost code as the single test harness (set real cost rates).
3. trading-rex-ai's 5-minute replay scripts, kill switch and pilot loss ledger for risk.
4. The two open leads: ETF dual momentum, and participant-wise (FII/DII) open interest once downloaded.

## Drop
- Further credit-spread variants (Zen, ATM200 and relatives): dozens of rejections across three repos.
- ecodata's signal engine and timesfm as trading signals, until measured out-of-sample against a 50% baseline.
- Running three overlapping systems; one data repo plus one test harness is enough.
