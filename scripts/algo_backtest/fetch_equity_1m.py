"""Save 1-minute candles of liquid NSE stocks for the intraday study (read only; places no order).

Reads Upstox history with the analytics token from the environment (UPSTOX_ANALYTICS_TOKEN, never printed) through the
same paced helper as the nightly capture, month by month, and writes <data_repo>/equity_1m/<SYMBOL>.csv.gz
(timestamp in India time, open, high, low, close, volume). Existing files are extended, never rewritten from scratch.

    uv run python -m scripts.algo_backtest.fetch_equity_1m [SYMBOL ...]
"""

import sys
from datetime import date, timedelta
from pathlib import Path

import pandas as pd

from services import option_capture as oc
from utils.logging import get_logger

logger = get_logger(__name__)

DATA_REPO = Path("D:/Github/openalgo-data")
SYMBOLS = (
    "RELIANCE",
    "HDFCBANK",
    "ICICIBANK",
    "INFY",
    "TCS",
    "SBIN",
    "AXISBANK",
    "ITC",
    "LT",
    "BHEL",
    "TATASTEEL",
)
FIRST_DAY = date(2022, 1, 3)


def month_starts(first: date, last: date):
    day = first.replace(day=1)
    while day <= last:
        nxt = (day.replace(day=28) + timedelta(days=4)).replace(day=1)
        yield max(day, first), min(nxt - timedelta(days=1), last)
        day = nxt


def fetch_symbol(history, symbol: str, last: date, exchange: str = "NSE") -> int:
    folder = "equity_1m" if exchange == "NSE" else "index_1m"
    out = DATA_REPO / folder / f"{symbol}.csv.gz"
    out.parent.mkdir(parents=True, exist_ok=True)
    have = pd.read_csv(out, parse_dates=["timestamp"]) if out.exists() else pd.DataFrame()
    start = (have["timestamp"].max().date() + timedelta(days=1)) if len(have) else FIRST_DAY
    frames = [have] if len(have) else []
    for a, b in month_starts(start, last):
        try:
            df = history(symbol, exchange, "1m", a.isoformat(), b.isoformat())
        except Exception:
            logger.exception("History failed for %s %s to %s", symbol, a, b)
            continue
        if df is None or len(df) == 0:
            continue
        df = df.reset_index() if "timestamp" not in df.columns else df
        stamp = pd.to_datetime(df["timestamp"], unit="s", utc=True, errors="coerce")
        if stamp.isna().all():
            stamp = pd.to_datetime(df["timestamp"], utc=True, errors="coerce")
        df["timestamp"] = stamp.dt.tz_convert("Asia/Kolkata").dt.tz_localize(None)
        frames.append(df[["timestamp", "open", "high", "low", "close", "volume"]])
    if not frames:
        return 0
    allrows = pd.concat(frames).drop_duplicates("timestamp").sort_values("timestamp")
    allrows.to_csv(out, index=False, compression="gzip")
    return len(allrows)


def main() -> int:
    import os

    token = os.environ.get("UPSTOX_ANALYTICS_TOKEN") or ""
    if not token:
        print("UPSTOX_ANALYTICS_TOKEN is not set for this Windows user.")
        return 1
    history = oc.default_history(token)
    # SYMBOL or SYMBOL:EXCHANGE (for example BANKNIFTY:NSE_INDEX); the default exchange is NSE
    items = [a.upper().partition(":") for a in sys.argv[1:]] or [(s, "", "") for s in SYMBOLS]
    last = date.today() - timedelta(days=1)
    for symbol, _, exch in items:
        count = fetch_symbol(history, symbol, last, exch or "NSE")
        print(f"{symbol}: {count} rows")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
