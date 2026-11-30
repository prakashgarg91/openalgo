"""Backtester for the intraday framework (Stage 3 of docs/algos/intraday-framework-spec-2026-11.md).

Drives the causal signal engine in services/algos/intraday_fw over 1-minute history
the way a live loop would. At every completed 5-minute bar end inside the entry
window it calls signals.scan with 1-minute bars cut at that time (nothing at or
after the decision time is visible). The best ranked signal is filled at the open
of the next 5-minute bar plus 0.03 percent adverse slippage, then managed minute
by minute with setups.exit_on_bar until it exits. Sizing, charges and caps come
from the engine's own modules.

Reads 1-minute files only. Prints reports; writes nothing and places no order.

Scope and simplifications (repeated in the printed report):
- Section 3 data-quality checks (bars per previous session, gaps between bars) are
  skipped in the walk through a relaxed config. The spread filter is skipped (no
  quotes). The engine's OHLC and timestamp checks, its liquidity filter and its
  staleness check still run.
- Exits are managed on 1-minute bars, so a stop is seen in the minute it trades.
- Stops, gap exits and square-offs pay the 0.03 percent slippage; target fills
  are limit fills and pay none.
- The doubled-cost stress keeps the same trades (decisions are made at 1x costs,
  as the engine does) and doubles slippage and charges on their realised fills.
- Ablation switches patch three engine functions for one run, in memory only:
  conflict (setups.conflict), volume (setups.breakout_volume_ok) and room
  (setups.nearest_opposing_edge returns None, which also removes the zone target
  cap). No engine file is edited.

Usage (a full study is run by the owner's coordinator after review; this file does
not run it):
    uv run python scripts/algo_backtest/intraday_framework_backtest.py \
        --symbols BHEL --start 2025-03-01 --end 2025-03-31
"""

import argparse
import math
import random
import sys
import time as clock
from collections import Counter, defaultdict
from contextlib import contextmanager
from dataclasses import dataclass, field, replace
from datetime import date, datetime, time
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from services.algos.intraday_fw import indicators, setups, signals, sizing  # noqa: E402
from services.algos.intraday_fw.config import FrameworkConfig  # noqa: E402
from services.algos.intraday_fw.setups import BUY, SELL  # noqa: E402

DATA_DIR = Path("D:/Github/openalgo-data/equity_1m")
UNIVERSE = (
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
BENCH_ETF = "NIFTYBEES"
WINDOW_A = (date(2022, 1, 1), date(2024, 12, 31))
WINDOW_B = (date(2025, 1, 1), date(2026, 11, 27))
LOOKBACK = pd.Timedelta(days=35)
MINUTE_NS = 60_000_000_000
GRID_MINUTES = 375  # 09:15 to 15:29 inclusive
MIN_BARS_DAY = 300
ABLATIONS = ("none", "conflict", "volume", "room")
BOOT_RESAMPLES = 2000
BOOT_SEED = 20261130
CONTROL_SEEDS = 100
# Decision offsets in minutes after 09:15: 09:45 (30) to 13:30 (255), every 5 minutes.
DECISION_OFFSETS = tuple(range(30, 256, 5))


# ---------------------------------------------------------------------------
# Data
# ---------------------------------------------------------------------------


def load_frame(path: Path) -> tuple[pd.DataFrame, int]:
    """1-minute OHLCV frame: weekdays, 09:15 to 15:29, days with at least 300 bars.

    Returns the frame and the number of dropped stock-days (fewer than 300 bars).
    """
    raw = pd.read_csv(path, compression="gzip", parse_dates=["timestamp"])
    df = raw.set_index("timestamp").sort_index()
    df = df[df.index.dayofweek < 5].between_time("09:15", "15:29")
    df = df[~df.index.duplicated(keep="first")][["open", "high", "low", "close", "volume"]]
    df = df.astype(float)
    counts = pd.Series(1, index=df.index).groupby(df.index.date).size()
    keep = set(counts[counts >= MIN_BARS_DAY].index)
    dropped = int((counts < MIN_BARS_DAY).sum())
    mask = np.array([d in keep for d in df.index.date], dtype=bool)
    return df[mask], dropped


@dataclass
class Stock:
    symbol: str
    frame: pd.DataFrame
    ns: np.ndarray
    o: np.ndarray
    h: np.ndarray
    low: np.ndarray
    c: np.ndarray
    days: dict  # date -> (start, end) slice bounds into the arrays above
    atr5: pd.Series  # Wilder ATR(14) on 5-minute bars, labelled by bar start
    close5: pd.Series


def build_stock(symbol: str, frame: pd.DataFrame) -> Stock:
    ns = frame.index.asi8.astype(np.int64)
    dates = np.array(frame.index.date)
    days: dict = {}
    if len(dates):
        change = np.flatnonzero(np.r_[True, dates[1:] != dates[:-1]])
        ends = np.r_[change[1:], len(dates)]
        for s, e in zip(change, ends, strict=True):
            days[dates[s]] = (int(s), int(e))
    b5 = signals.resample(frame, 5)
    atr = indicators.atr(
        b5["high"].to_numpy(float), b5["low"].to_numpy(float), b5["close"].to_numpy(float), 14
    )
    return Stock(
        symbol=symbol,
        frame=frame,
        ns=ns,
        o=frame["open"].to_numpy(float),
        h=frame["high"].to_numpy(float),
        low=frame["low"].to_numpy(float),
        c=frame["close"].to_numpy(float),
        days=days,
        atr5=pd.Series(atr, index=b5.index),
        close5=b5["close"],
    )


def _day_arrays(s: Stock, d: date) -> tuple[np.ndarray, ...]:
    lo, hi = s.days[d]
    return s.ns[lo:hi], s.o[lo:hi], s.h[lo:hi], s.low[lo:hi], s.c[lo:hi]


def _day_grid(d: date) -> np.ndarray:
    base = pd.Timestamp(datetime.combine(d, time(9, 15))).value
    return np.int64(base) + np.arange(GRID_MINUTES, dtype=np.int64) * MINUTE_NS


def _has_bar(ns: np.ndarray, t: int) -> bool:
    j = int(np.searchsorted(ns, t))
    return j < len(ns) and int(ns[j]) == int(t)


def _history(s: Stock, now: datetime) -> pd.DataFrame:
    """1-minute bars that started before now, going back LOOKBACK (nothing at or after now)."""
    idx = s.frame.index
    lo = idx.searchsorted(pd.Timestamp(now) - LOOKBACK, side="left")
    hi = idx.searchsorted(pd.Timestamp(now), side="left")
    return s.frame.iloc[lo:hi]


def window_of(d: date) -> str:
    return "A" if d <= WINDOW_A[1] else "B"


def backtest_config(base: FrameworkConfig) -> FrameworkConfig:
    """Config used for scan(): section 3 bar and gap checks switched off (see module doc)."""
    return replace(base, min_bars_prev_session=0, max_bar_gap_minutes=10**6)


# ---------------------------------------------------------------------------
# Trades
# ---------------------------------------------------------------------------


@dataclass(frozen=True)
class Plan:
    stock: str
    side: str
    setup: str
    regime: str
    decision: datetime
    stop: float
    target: float
    qty: int
    source: str


@dataclass
class Trade:
    window: str
    day: date
    stock: str
    source: str
    setup: str
    regime: str
    side: str
    decision: datetime
    fill: datetime
    qty: int
    raw_entry: float
    entry_fill: float
    init_stop: float
    target: float
    exit_time: datetime
    exit_px: float
    exit_reason: str
    gross: float
    slip_cost: float
    charges1: float
    charges2: float
    net1: float
    net2: float
    r_plan: float
    planned_net: float
    notional: float
    sq_stop_breach: bool = False


def _sign(side: str) -> float:
    return 1.0 if side == BUY else -1.0


def _legs(side: str, entry_fill: float, exit_px: float) -> tuple[float, float]:
    """(buy price, sell price) for the round trip."""
    return (entry_fill, exit_px) if side == BUY else (exit_px, entry_fill)


def _close(
    plan: Plan,
    win: str,
    day: date,
    raw_entry: float,
    entry_fill: float,
    init_stop: float,
    raw_exit: float,
    market: bool,
    reason: str,
    t_ns: int,
    sq_breach: bool,
    cfg: FrameworkConfig,
    cfg2: FrameworkConfig,
) -> Trade:
    sign = _sign(plan.side)
    qty = plan.qty
    exit_px = raw_exit * (1 - sign * cfg.slippage) if market else raw_exit
    gross = sign * (exit_px - entry_fill) * qty
    slip_cost = abs(entry_fill - raw_entry) * qty
    if market:
        slip_cost += abs(exit_px - raw_exit) * qty
    buy, sell = _legs(plan.side, entry_fill, exit_px)
    charges1 = sizing.round_trip_charges(buy, sell, qty, cfg)
    charges2 = sizing.round_trip_charges(buy, sell, qty, cfg2)
    pb, ps = _legs(plan.side, entry_fill, init_stop)
    planned_net = -qty * abs(entry_fill - init_stop) - sizing.round_trip_charges(pb, ps, qty, cfg)
    return Trade(
        window=win,
        day=day,
        stock=plan.stock,
        source=plan.source,
        setup=plan.setup,
        regime=plan.regime,
        side=plan.side,
        decision=plan.decision,
        fill=plan.decision,
        qty=qty,
        raw_entry=raw_entry,
        entry_fill=entry_fill,
        init_stop=init_stop,
        target=plan.target,
        exit_time=pd.Timestamp(int(t_ns) + MINUTE_NS).to_pydatetime(),
        exit_px=exit_px,
        exit_reason=reason,
        gross=gross,
        slip_cost=slip_cost,
        charges1=charges1,
        charges2=charges2,
        net1=gross - charges1,
        net2=gross - slip_cost - charges2,
        r_plan=qty * abs(entry_fill - init_stop),
        planned_net=planned_net,
        notional=qty * (entry_fill + exit_px),
        sq_stop_breach=sq_breach,
    )


def _run_trade(
    plan: Plan,
    bars: tuple[np.ndarray, ...],
    grid: np.ndarray,
    fill_k: int,
    realised_before: float,
    cfg: FrameworkConfig,
    cfg2: FrameworkConfig,
    sq_ns: int,
    win: str,
    day: date,
) -> tuple[Trade | None, int]:
    """Fill at the open of grid[fill_k] (plus slippage) and manage minute by minute.

    Returns the closed trade (None when the fill is refused) and the grid index of the
    exit minute. Management uses setups.exit_on_bar on each 1-minute bar.
    """
    ns, o, h, low, c = bars
    sign = _sign(plan.side)
    j0 = int(np.searchsorted(ns, grid[fill_k]))
    raw_entry = float(o[j0])
    entry_fill = raw_entry * (1 + sign * cfg.slippage)
    init_stop = plan.stop
    stop = plan.stop
    initial_risk = abs(entry_fill - init_stop)
    if initial_risk <= 0:
        return None, fill_k
    be = False
    last_close = raw_entry
    for kk in range(fill_k, len(grid)):
        t = int(grid[kk])
        j = int(np.searchsorted(ns, t))
        if j >= len(ns) or int(ns[j]) != t:
            if t >= sq_ns:
                trade = _close(
                    plan,
                    win,
                    day,
                    raw_entry,
                    entry_fill,
                    init_stop,
                    last_close,
                    True,
                    "square_off_forced",
                    t,
                    False,
                    cfg,
                    cfg2,
                )
                return trade, kk
            continue
        bar = (float(o[j]), float(h[j]), float(low[j]), float(c[j]))
        last_close = bar[3]
        bar_end = pd.Timestamp(t + MINUTE_NS).to_pydatetime()
        res = setups.exit_on_bar(
            plan.side, entry_fill, stop, plan.target, initial_risk, bar, bar_end, be, cfg
        )
        if res.action in ("square_off", "stop", "stop_gap", "target"):
            sq_breach = False
            if res.action == "square_off":
                # The engine checks the square-off before the stop on the 15:15 bar;
                # count the bars where a stop was also breached (reported, not changed).
                sq_breach = bool(bar[2] <= stop) if sign > 0 else bool(bar[1] >= stop)
            market = res.action != "target"
            trade = _close(
                plan,
                win,
                day,
                raw_entry,
                entry_fill,
                init_stop,
                float(res.price),
                market,
                res.action,
                t,
                sq_breach,
                cfg,
                cfg2,
            )
            return trade, kk
        stop = res.stop
        be = res.breakeven_moved
        buy, sell = _legs(plan.side, entry_fill, bar[3])
        charges = sizing.round_trip_charges(buy, sell, plan.qty, cfg)
        unreal = sign * (bar[3] - entry_fill) * plan.qty - charges
        if realised_before + unreal <= -cfg.daily_loss_cap + 1e-9:
            trade = _close(
                plan,
                win,
                day,
                raw_entry,
                entry_fill,
                init_stop,
                bar[3],
                True,
                "daily_loss_cap",
                t,
                False,
                cfg,
                cfg2,
            )
            return trade, kk
    trade = _close(
        plan,
        win,
        day,
        raw_entry,
        entry_fill,
        init_stop,
        last_close,
        True,
        "eod_forced",
        int(grid[-1]),
        False,
        cfg,
        cfg2,
    )
    return trade, len(grid) - 1


# ---------------------------------------------------------------------------
# Walk (real signals)
# ---------------------------------------------------------------------------


@dataclass
class WalkOutput:
    trades: list = field(default_factory=list)
    days_walked: int = 0
    decisions: int = 0
    outcome: Counter = field(default_factory=Counter)  # (win, stock, regime, key)
    setup_reasons: Counter = field(default_factory=Counter)  # (win, regime, setup, reason)
    blocked: Counter = field(default_factory=Counter)  # (win, cap reason)
    cancelled: Counter = field(default_factory=Counter)  # (win, reason)
    geometry: list = field(default_factory=list)  # (win, stop_atr, target_atr)


def _tally(out: WalkOutput, win: str, res, now: datetime, stocks: dict) -> dict:
    reg: dict = {}
    for e in res.log:
        reg[e["stock"]] = e["regime"]
        key = ("qualified:" + e["reason"]) if e["status"] == "qualified" else e["reason"]
        out.outcome[(win, e["stock"], e["regime"], key)] += 1
    for r in res.rejections:
        out.setup_reasons[(win, reg.get(r.stock, "-"), r.setup or "-", r.reason)] += 1
    for sig in res.signals:
        v = stocks[sig.stock].atr5.get(pd.Timestamp(now) - pd.Timedelta(minutes=5))
        if v is None or not np.isfinite(v) or v <= 0:
            continue
        out.geometry.append(
            (
                win,
                abs(sig.entry_reference - sig.stop) / float(v),
                abs(sig.target - sig.entry_reference) / float(v),
            )
        )
    return reg


def walk(
    stocks: dict, days: list, base: FrameworkConfig, bt: FrameworkConfig, cfg2: FrameworkConfig
) -> WalkOutput:
    out = WalkOutput()
    for d in days:
        day_stocks = [sym for sym, s in stocks.items() if d in s.days]
        if not day_stocks:
            continue
        grid = _day_grid(d)
        bars = {sym: _day_arrays(stocks[sym], d) for sym in day_stocks}
        sq_ns = int(grid[0]) + (15 * 60 + 15 - (9 * 60 + 15)) * MINUTE_NS
        win = window_of(d)
        realised = 0.0
        entries = 0
        consec = 0
        out.days_walked += 1
        k = 0
        while k < len(grid) - 1:
            now = pd.Timestamp(int(grid[k]) + MINUTE_NS).to_pydatetime()
            if not _decision_time(now, base):
                k += 1
                continue
            state = sizing.DayState(
                realised_pnl=realised,
                open_pnl=0.0,
                entries=entries,
                consecutive_losses=consec,
                open_positions=0,
            )
            blocked = sizing.entry_block_reason(state, base)
            if blocked is not None:
                out.blocked[(win, blocked)] += 1
                k += 1
                continue
            universe = {}
            for sym, s in stocks.items():
                sub = _history(s, now)
                if len(sub):
                    universe[sym] = sub
            out.decisions += 1
            res = signals.scan(universe, now, bt)
            reg = _tally(out, win, res, now, stocks)
            if not res.signals:
                k += 1
                continue
            best = res.signals[0]
            fill_k = k + 1
            if best.stock not in bars or not _has_bar(bars[best.stock][0], grid[fill_k]):
                out.cancelled[(win, "no_bar_at_fill")] += 1
                k += 1
                continue
            plan = Plan(
                stock=best.stock,
                side=best.side,
                setup=best.setup,
                regime=reg.get(best.stock, "-"),
                decision=now,
                stop=best.stop,
                target=best.target,
                qty=int(best.qty),
                source="signal",
            )
            trade, exit_k = _run_trade(
                plan, bars[best.stock], grid, fill_k, realised, base, cfg2, sq_ns, win, d
            )
            if trade is None:
                out.cancelled[(win, "fill_refused")] += 1
                k += 1
                continue
            out.trades.append(trade)
            realised += trade.net1
            entries += 1
            consec = consec + 1 if trade.net1 < 0 else 0
            k = exit_k + 1
    return out


def _decision_time(now: datetime, cfg: FrameworkConfig) -> bool:
    if not (cfg.entry_start <= now.time() <= cfg.entry_end):
        return False
    return (now.hour * 60 + now.minute - (9 * 60 + 15)) % 5 == 0 and now.second == 0


# ---------------------------------------------------------------------------
# Random-entry control
# ---------------------------------------------------------------------------


def random_control(
    stocks: dict,
    days: list,
    seed: int,
    base: FrameworkConfig,
    cfg2: FrameworkConfig,
    stop_med: float,
    target_med: float,
) -> dict:
    """One random long-or-short entry per day, same stocks, window, sizing, exits and costs.

    The entry is at a random completed 5-minute bar end in the entry window, on a
    random stock, filled at the next bar's open. Stop and target sit at the median
    real-signal distances in ATR units. Returns {window: [net1, net2, trades]}.
    """
    rng = random.Random(seed)
    syms = sorted(stocks)
    acc: dict = defaultdict(lambda: [0.0, 0.0, 0])
    for d in days:
        off = DECISION_OFFSETS[rng.randrange(len(DECISION_OFFSETS))]
        sym = syms[rng.randrange(len(syms))]
        side = BUY if rng.random() < 0.5 else SELL
        s = stocks[sym]
        if d not in s.days:
            continue
        grid = _day_grid(d)
        bar_start = pd.Timestamp(int(grid[off]) - 5 * MINUTE_NS)
        ref = s.close5.get(bar_start)
        atr = s.atr5.get(bar_start)
        if ref is None or atr is None or not np.isfinite(atr) or atr <= 0:
            continue
        bars = _day_arrays(s, d)
        if not _has_bar(bars[0], grid[off]):
            continue
        sign = _sign(side)
        stop = float(ref) - sign * stop_med * float(atr)
        target = float(ref) + sign * target_med * float(atr)
        sz = sizing.size_position(float(ref), stop, base)
        if sz.reason is not None or sz.qty < 1:
            continue
        plan = Plan(
            stock=sym,
            side=side,
            setup="RANDOM",
            regime="random",
            decision=pd.Timestamp(int(grid[off])).to_pydatetime(),
            stop=stop,
            target=target,
            qty=int(sz.qty),
            source="random",
        )
        sq_ns = int(grid[0]) + 360 * MINUTE_NS
        win = window_of(d)
        trade, _ = _run_trade(plan, bars, grid, off, 0.0, base, cfg2, sq_ns, win, d)
        if trade is not None:
            a = acc[win]
            a[0] += trade.net1
            a[1] += trade.net2
            a[2] += 1
    return acc


# ---------------------------------------------------------------------------
# Benchmarks and statistics
# ---------------------------------------------------------------------------


def buy_and_hold(frames: dict, lo: date, hi: date, capital: float, slip: float) -> float:
    """Equal split of capital, bought at the first bar open and sold at the last bar close.

    Fractional shares are allowed (a benchmark, not an order). Costs: slippage only,
    at both ends. Returns the net rupee result over [lo, hi].
    """
    if not frames:
        return 0.0
    alloc = capital / len(frames)
    total = 0.0
    for frame in frames.values():
        w = frame[(frame.index.date >= lo) & (frame.index.date <= hi)]
        if w.empty:
            continue
        entry = float(w["open"].iloc[0]) * (1 + slip)
        exit_px = float(w["close"].iloc[-1]) * (1 - slip)
        total += alloc * (exit_px / entry - 1.0)
    return total


def deepest_fall(daily: np.ndarray) -> float:
    if len(daily) == 0:
        return 0.0
    cum = np.cumsum(daily)
    peak = np.maximum.accumulate(np.r_[0.0, cum])[1:]
    return float(np.min(cum - peak))


def t_stat(x: np.ndarray) -> float:
    if len(x) < 2:
        return float("nan")
    sd = float(np.std(x, ddof=1))
    if sd == 0:
        return float("nan")
    return float(np.mean(x) / (sd / math.sqrt(len(x))))


def day_block_bootstrap(day_n: np.ndarray, day_s: np.ndarray) -> tuple[float, float] | None:
    """95 percent interval of mean net per trade, resampling whole days."""
    if len(day_n) == 0 or day_n.sum() == 0:
        return None
    rng = np.random.default_rng(BOOT_SEED)
    idx = rng.integers(0, len(day_n), size=(BOOT_RESAMPLES, len(day_n)))
    sn = day_n[idx].sum(axis=1)
    ss = day_s[idx].sum(axis=1)
    ok = sn > 0
    lo, hi = np.percentile(ss[ok] / sn[ok], [2.5, 97.5])
    return float(lo), float(hi)


def _money(x: float) -> str:
    return f"{x:,.2f}"


def _pf(wins: float, losses: float) -> str:
    if losses == 0:
        return "n/a"
    return f"{wins / abs(losses):.2f}"


def _table(rows: list, headers: list) -> str:
    return pd.DataFrame(rows, columns=headers).to_string(index=False)


def window_block(label: str, lo: date, hi: date, days: list, trades: list) -> list[str]:
    lines = [f"== {label}: {lo} to {hi} ({len(days)} trading days) =="]
    if not days:
        lines.append("no trading days in this window")
        return lines
    wd = [t for t in trades if lo <= t.day <= hi]
    n = len(wd)
    day_net1 = defaultdict(float)
    day_net2 = defaultdict(float)
    day_n = defaultdict(int)
    for t in wd:
        day_net1[t.day] += t.net1
        day_net2[t.day] += t.net2
        day_n[t.day] += 1
    d1 = np.array([day_net1.get(d, 0.0) for d in days])
    d2 = np.array([day_net2.get(d, 0.0) for d in days])
    dn = np.array([day_n.get(d, 0) for d in days], dtype=float)
    net1 = float(sum(t.net1 for t in wd))
    net2 = float(sum(t.net2 for t in wd))
    wins = sum(t.net1 for t in wd if t.net1 > 0)
    losses = sum(t.net1 for t in wd if t.net1 < 0)
    rs = [t.net1 / t.r_plan for t in wd if t.r_plan > 0]
    turnover = float(sum(t.notional for t in wd))
    ci = day_block_bootstrap(dn, d1)
    lines.append(f"trades {n}   trades per day {n / len(days):.3f}")
    lines.append(f"net after realistic charges   Rs {_money(net1)}")
    lines.append(f"net after doubled costs       Rs {_money(net2)}")
    if n:
        lines.append(
            f"mean net per trade  realistic Rs {_money(net1 / n)}   doubled Rs {_money(net2 / n)}"
        )
        lines.append(f"mean net per unit of risk (R) {np.mean(rs):.3f}" if rs else "R n/a")
        lines.append(
            f"win rate {sum(1 for t in wd if t.net1 > 0) / n:.3f}   "
            f"profit factor {_pf(wins, losses)}"
        )
    else:
        lines.append("no trades")
    lines.append(
        f"deepest fall of cumulative daily net Rs {_money(deepest_fall(d1))}   "
        f"worst day Rs {_money(float(d1.min()))}"
    )
    lines.append(f"turnover (both legs) Rs {_money(turnover)}")
    lines.append(
        f"day-level t-stat of daily net {t_stat(d1):.3f}   "
        f"(doubled-cost daily t-stat {t_stat(d2):.3f})"
    )
    if ci is None:
        lines.append("day-block bootstrap 95% interval of mean net per trade: n/a")
    else:
        lines.append(
            f"day-block bootstrap 95% interval of mean net per trade: "
            f"Rs {_money(ci[0])} to Rs {_money(ci[1])} ({BOOT_RESAMPLES} resamples)"
        )
    if wd:
        by_reg = defaultdict(lambda: [0, 0.0])
        by_setup = defaultdict(lambda: [0, 0.0])
        for t in wd:
            by_reg[t.regime][0] += 1
            by_reg[t.regime][1] += t.net1
            by_setup[t.setup][0] += 1
            by_setup[t.setup][1] += t.net1
        lines.append("trades per regime:")
        lines.append(
            _table(
                [(r, v[0], _money(v[1]), _money(v[1] / v[0])) for r, v in sorted(by_reg.items())],
                ["regime", "trades", "net Rs", "mean Rs"],
            )
        )
        lines.append("trades per setup:")
        lines.append(
            _table(
                [(r, v[0], _money(v[1]), _money(v[1] / v[0])) for r, v in sorted(by_setup.items())],
                ["setup", "trades", "net Rs", "mean Rs"],
            )
        )
        by_exit = defaultdict(list)
        for t in wd:
            by_exit[t.exit_reason].append(t)
        lines.append(
            "planned versus actual, by exit reason (planned = stop at the initial stop, "
            "no slippage):"
        )
        lines.append(
            _table(
                [
                    (
                        r,
                        len(v),
                        _money(float(np.mean([x.planned_net for x in v]))),
                        _money(float(np.mean([x.net1 for x in v]))),
                        _money(float(sum(x.net1 - x.planned_net for x in v))),
                    )
                    for r, v in sorted(by_exit.items())
                ],
                ["exit", "n", "mean planned Rs", "mean actual Rs", "total excess Rs"],
            )
        )
        breaches = sum(1 for t in wd if t.sq_stop_breach)
        lines.append(
            f"square-off bars that also breached the stop (engine checks square-off first, "
            f"counted not corrected): {breaches}"
        )
        gaps = by_exit.get("stop_gap", [])
        lines.append(
            f"gap-through-stop losses: {len(gaps)}"
            + (
                f", mean actual Rs {_money(float(np.mean([x.net1 for x in gaps])))} against "
                f"planned Rs {_money(float(np.mean([x.planned_net for x in gaps])))}"
                if gaps
                else ""
            )
        )
    return lines


def decision_report(out: WalkOutput) -> list[str]:
    lines = ["== Decision log (pooled over the windows walked) =="]
    lines.append(f"decisions (5-minute scans run): {out.decisions}; days walked {out.days_walked}")
    if out.blocked:
        lines.append(
            "entries blocked by caps (no scan run): "
            + ", ".join(f"{w}:{r}={c}" for (w, r), c in sorted(out.blocked.items()))
        )
    if out.cancelled:
        lines.append(
            "cancelled fills: "
            + ", ".join(f"{w}:{r}={c}" for (w, r), c in sorted(out.cancelled.items()))
        )
    stock_rows: dict = defaultdict(Counter)
    regime_rows: dict = defaultdict(Counter)
    for (_, stock, regime, key), c in out.outcome.items():
        stock_rows[stock][key] += c
        regime_rows[regime][key] += c
    cols = sorted({key for (_, _, _, key) in out.outcome})
    if stock_rows:
        df = pd.DataFrame(
            [[stock_rows[s].get(k, 0) for k in cols] for s in sorted(stock_rows)],
            index=sorted(stock_rows),
            columns=cols,
        )
        lines.append("qualification and rejection per stock (first reason per decision):")
        lines.append(df.to_string())
        df2 = pd.DataFrame(
            [[regime_rows[r].get(k, 0) for k in cols] for r in sorted(regime_rows)],
            index=sorted(regime_rows),
            columns=cols,
        )
        lines.append("qualification and rejection per regime (first reason per decision):")
        lines.append(df2.to_string())
    setup_counts: Counter = Counter()
    for (_, regime, setup, reason), c in out.setup_reasons.items():
        setup_counts[(setup, reason, regime)] += c
    if setup_counts:
        rows = sorted(setup_counts.items(), key=lambda kv: (-kv[1], kv[0]))
        lines.append("setup-level rejection reasons (setup, reason, regime, count), top 40:")
        lines.append(
            _table(
                [(s, r, g, c) for (s, r, g), c in rows[:40]],
                ["setup", "reason", "regime", "count"],
            )
        )
    return lines


# ---------------------------------------------------------------------------
# Ablation switches (in memory; no engine file edited)
# ---------------------------------------------------------------------------


@contextmanager
def ablation(name: str):
    orig = (setups.conflict, setups.breakout_volume_ok, setups.nearest_opposing_edge)
    try:
        if name == "conflict":
            setups.conflict = lambda view, i, cfg: False
        elif name == "volume":
            setups.breakout_volume_ok = lambda view, i, cfg: True
        elif name == "room":
            setups.nearest_opposing_edge = lambda direction, entry, structure: None
        yield
    finally:
        setups.conflict, setups.breakout_volume_ok, setups.nearest_opposing_edge = orig


# ---------------------------------------------------------------------------
# Benchmarks and control reports
# ---------------------------------------------------------------------------


def control_block(
    stocks: dict,
    days: list,
    base: FrameworkConfig,
    cfg2: FrameworkConfig,
    geometry: list,
    real: dict,
    seeds: int,
) -> list[str]:
    lines = ["== Random-entry control =="]
    if not geometry:
        return lines + ["no real signals qualified, so no stop or target distance to copy"]
    stop_med = float(np.median([g[1] for g in geometry]))
    target_med = float(np.median([g[2] for g in geometry]))
    lines.append(
        f"median real-signal stop {stop_med:.3f} ATR, target {target_med:.3f} ATR "
        f"(from {len(geometry)} qualified signals; pooled over the windows walked)"
    )
    per_seed = {"A": [], "B": [], "Pooled": []}
    for seed in range(1, seeds + 1):
        acc = random_control(stocks, days, seed, base, cfg2, stop_med, target_med)
        a = acc.get("A", [0.0, 0.0, 0])
        b = acc.get("B", [0.0, 0.0, 0])
        per_seed["A"].append(a[0])
        per_seed["B"].append(b[0])
        per_seed["Pooled"].append(a[0] + b[0])
    rows = []
    for label in ("A", "B", "Pooled"):
        arr = np.array(per_seed[label])
        if len(arr) == 0:
            continue
        r = real.get(label)
        share = float(np.mean(arr >= r)) if r is not None else float("nan")
        rows.append(
            (
                label,
                _money(float(np.median(arr))),
                _money(float(np.percentile(arr, 95))),
                f"{share:.2f}",
                _money(r) if r is not None else "n/a",
            )
        )
    lines.append(f"seeds 1 to {seeds}; net after realistic charges per window")
    lines.append(
        _table(
            rows,
            ["window", "median Rs", "95th pct Rs", "share of seeds >= real", "real Rs"],
        )
    )
    return lines


def benchmark_block(
    frames: dict, bench_frame: pd.DataFrame | None, ranges: list, capital: float, slip: float
) -> list[str]:
    lines = ["== Benchmarks (net rupees over the same window; no charges beyond slippage) =="]
    rows = []
    for label, lo, hi in ranges:
        eq = buy_and_hold(frames, lo, hi, capital, slip)
        nb = (
            buy_and_hold({BENCH_ETF: bench_frame}, lo, hi, capital, slip)
            if bench_frame is not None
            else float("nan")
        )
        rows.append((label, f"{lo} to {hi}", _money(0.0), _money(eq), _money(nb)))
    lines.append(
        _table(
            rows,
            ["window", "range", "cash Rs", "equal-weight stocks Rs", "NIFTYBEES Rs"],
        )
    )
    return lines


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------


def main(argv: list | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--symbols", default=",".join(UNIVERSE))
    ap.add_argument("--data-dir", default=str(DATA_DIR))
    ap.add_argument("--start", default=str(WINDOW_A[0]))
    ap.add_argument("--end", default=str(WINDOW_B[1]))
    ap.add_argument("--ablate", choices=ABLATIONS, default="none")
    ap.add_argument("--seeds", type=int, default=CONTROL_SEEDS)
    ap.add_argument("--no-control", action="store_true")
    args = ap.parse_args(argv)

    t0 = clock.time()
    base = FrameworkConfig()
    bt = backtest_config(base)
    cfg2 = replace(base, cost_multiplier=2.0)
    start = date.fromisoformat(args.start)
    end = date.fromisoformat(args.end)
    data_dir = Path(args.data_dir)
    symbols = [s.strip().upper() for s in args.symbols.split(",") if s.strip()]

    stocks: dict = {}
    frames: dict = {}
    dropped: dict = {}
    for sym in symbols:
        frame, nd = load_frame(data_dir / f"{sym}.csv.gz")
        frames[sym] = frame
        dropped[sym] = nd
        stocks[sym] = build_stock(sym, frame)
    bench_frame, _ = load_frame(data_dir / f"{BENCH_ETF}.csv.gz")

    days = sorted({d for s in stocks.values() for d in s.days if start <= d <= end})
    print("Intraday framework backtest (Stage 3)")
    print(f"stocks: {', '.join(symbols)}   range {start} to {end}   ablation: {args.ablate}")
    print(
        "dropped stock-days with under 300 bars: " + ", ".join(f"{s}={dropped[s]}" for s in symbols)
    )
    print(
        "skipped in this walk: section 3 bar and gap checks, spread (no quotes). "
        "Kept: OHLC and timestamp checks, liquidity, staleness."
    )
    print(f"trading days in range: {len(days)}")

    with ablation(args.ablate):
        out = walk(stocks, days, base, bt, cfg2)

    windows = [
        ("A", max(start, WINDOW_A[0]), min(end, WINDOW_A[1])),
        ("B", max(start, WINDOW_B[0]), min(end, WINDOW_B[1])),
        ("Pooled", start, end),
    ]
    windows = [w for w in windows if w[1] <= w[2]]
    day_sets = {
        "A": [d for d in days if d <= WINDOW_A[1]],
        "B": [d for d in days if d >= WINDOW_B[0]],
        "Pooled": days,
    }
    trades_by = {"A": out.trades, "B": out.trades, "Pooled": out.trades}
    for label, lo, hi in windows:
        print()
        for line in window_block(label, lo, hi, day_sets[label], trades_by[label]):
            print(line)
    print()
    for line in decision_report(out):
        print(line)
    print()
    for line in benchmark_block(frames, bench_frame, windows, base.capital, base.slippage):
        print(line)

    if not args.no_control:
        real = {}
        for label, lo, hi in windows:
            real[label] = sum(t.net1 for t in out.trades if lo <= t.day <= hi)
        print()
        for line in control_block(stocks, days, base, cfg2, out.geometry, real, args.seeds):
            print(line)
    print()
    print(f"run time {clock.time() - t0:.1f} s")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
