"""Three intraday equity rules on 1-minute candles (read only). Registration: docs/algos/intraday-equity-registration-2026-11.md.

R1 range breakout, R2 VWAP pullback, R3 gap fade; Rs 25,000 a trade, MIS charges, 0.03 percent slippage a side.
Conventions fixed here and tested (the registration names times; bars are labelled by their start minute):
- "HH:MM close" means the close of the bar labelled HH:MM; the 15:15 exit is the close of the bar labelled 15:15.
- Entry reference and the target and stop distances use that signal close; the fill is the close plus 0.03 percent against the trade.
- Target and stop fills are at the level plus 0.03 percent against the trade; a bar that opens beyond the stop fills at its open;
  a bar that touches both target and stop counts as the stop.
- VWAP is the running volume-weighted typical price (high, low, close) from 09:15.
- R3 trades only if its target is on the profitable side of the entry.

    uv run python -m scripts.algo_backtest.intraday_equity_study [data_dir]
"""

import sys
from dataclasses import dataclass
from datetime import date, time
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from scripts.algo_backtest.intraday_framework_backtest import (  # noqa: E402
    DATA_DIR,
    UNIVERSE,
    load_frame,
)
from scripts.algo_backtest.lead_lag_study import leg_charges  # noqa: E402

CAPITAL = 25000.0
SLIP = 0.0003
WINDOW_A = (date(2022, 1, 3), date(2024, 12, 31))
WINDOW_B = (date(2025, 1, 2), date(2026, 11, 27))
RULES = ("R1", "R2", "R3")
WIN_TARGET_NET = 125.0  # 0.5 percent of Rs 25,000, reported only


@dataclass(frozen=True)
class Plan:
    rule: str
    idx: int  # row of the signal bar in the day frame
    side: int  # +1 long, -1 short
    target_pct: float
    stop_pct: float
    exit_label: time
    target_price: float | None = None  # overrides target_pct when set


def _t(hh: int, mm: int) -> time:
    return time(hh, mm)


def _label_index(day: pd.DataFrame, label: time) -> int | None:
    labels = day.index.time
    hit = np.flatnonzero(labels == label)
    return int(hit[0]) if len(hit) else None


def plan_r1(day: pd.DataFrame) -> Plan | None:
    start, end = _label_index(day, _t(9, 15)), _label_index(day, _t(9, 44))
    if start is None or end is None:
        return None
    window = day.iloc[start : end + 1]
    hi, lo = float(window["high"].max()), float(window["low"].min())
    for i in range(end + 1, len(day)):
        label = day.index[i].time()
        if label < _t(9, 45):
            continue
        if label > _t(13, 0):
            break
        close = float(day["close"].iloc[i])
        if close > hi:
            return Plan("R1", i, 1, 0.0065, 0.0035, _t(15, 15))
        if close < lo:
            return Plan("R1", i, -1, 0.0065, 0.0035, _t(15, 15))
    return None


def plan_r2(day: pd.DataFrame) -> Plan | None:
    i0 = _label_index(day, _t(9, 45))
    if i0 is None:
        return None
    typical = (day["high"] + day["low"] + day["close"]) / 3.0
    volume = day["volume"].astype(float)
    vwap = (typical * volume).cumsum() / volume.cumsum().replace(0.0, np.nan)
    day_open = float(day["open"].iloc[0])
    close0, vwap0 = float(day["close"].iloc[i0]), float(vwap.iloc[i0])
    if close0 > vwap0 and close0 > day_open:
        trend = 1
    elif close0 < vwap0 and close0 < day_open:
        trend = -1
    else:
        return None
    for i in range(i0 + 1, len(day)):
        label = day.index[i].time()
        if label < _t(10, 0):
            continue
        if label > _t(13, 30):
            break
        v = float(vwap.iloc[i])
        if not np.isfinite(v):
            continue
        row = day.iloc[i]
        if trend > 0 and row["close"] > v and row["low"] <= v * 1.0015 and row["close"] > row["open"]:
            return Plan("R2", i, 1, 0.0065, 0.0030, _t(15, 15))
        if trend < 0 and row["close"] < v and row["high"] >= v * 0.9985 and row["close"] < row["open"]:
            return Plan("R2", i, -1, 0.0065, 0.0030, _t(15, 15))
    return None


def plan_r3(day: pd.DataFrame, prev_close: float | None) -> Plan | None:
    if prev_close is None or prev_close <= 0:
        return None
    i_open, i_sig = _label_index(day, _t(9, 15)), _label_index(day, _t(9, 20))
    if i_open is None or i_sig is None:
        return None
    gap = float(day["open"].iloc[i_open]) / prev_close - 1.0
    entry = float(day["close"].iloc[i_sig])
    if gap > 0.007:
        side, target = -1, max(entry * (1.0 - 0.0065), prev_close)
        if target >= entry:
            return None
    elif gap < -0.007:
        side, target = 1, min(entry * (1.0 + 0.0065), prev_close)
        if target <= entry:
            return None
    else:
        return None
    return Plan("R3", i_sig, side, 0.0065, 0.0050, _t(11, 30), target_price=target)


def run_trade(day: pd.DataFrame, plan: Plan, multiplier: float = 1.0) -> dict | None:
    entry_ref = float(day["close"].iloc[plan.idx])
    side = plan.side
    qty = max(1, int(CAPITAL // entry_ref))
    stop = entry_ref * (1.0 - side * plan.stop_pct)
    target = (
        plan.target_price
        if plan.target_price is not None
        else entry_ref * (1.0 + side * plan.target_pct)
    )
    exit_i = _label_index(day, plan.exit_label)
    if exit_i is None:
        later = np.flatnonzero(day.index.time <= plan.exit_label)
        exit_i = int(later[-1]) if len(later) else None
    if exit_i is None or exit_i <= plan.idx:
        return None
    reason, exit_px, bar = "time", float(day["close"].iloc[exit_i]), exit_i
    for j in range(plan.idx + 1, exit_i + 1):
        o, h, lo = float(day["open"].iloc[j]), float(day["high"].iloc[j]), float(day["low"].iloc[j])
        stop_hit = lo <= stop if side > 0 else h >= stop
        target_hit = h >= target if side > 0 else lo <= target
        gap_stop = o <= stop if side > 0 else o >= stop
        if gap_stop:
            reason, exit_px, bar = "stop", o, j
            break
        if stop_hit:
            reason, exit_px, bar = "stop", stop, j
            break
        if target_hit:
            reason, exit_px, bar = "target", target, j
            break
    fill_in = entry_ref * (1.0 + SLIP * side)
    fill_out = exit_px * (1.0 - SLIP * side)
    gross = (fill_out - fill_in) * qty * side
    entry_side, exit_side = ("buy", "sell") if side > 0 else ("sell", "buy")
    charges = leg_charges(qty * fill_in, entry_side, multiplier) + leg_charges(
        qty * fill_out, exit_side, multiplier
    )
    return {
        "rule": plan.rule,
        "day": pd.Timestamp(day.index[0]).normalize(),
        "side": side,
        "qty": qty,
        "reason": reason,
        "gross": gross,
        "charges": charges,
        "net": gross - charges,
    }


def trades_for_stock(
    frame: pd.DataFrame, symbol: str, lo: date, hi: date, multiplier: float = 1.0
) -> list[dict]:
    out = []
    prev_close = None
    for d, day in frame.groupby(frame.index.date):
        if lo <= d <= hi:
            plans = (plan_r1(day), plan_r2(day), plan_r3(day, prev_close))
            for plan in plans:
                if plan is None:
                    continue
                trade = run_trade(day, plan, multiplier)
                if trade is not None:
                    trade["stock"] = symbol
                    out.append(trade)
        prev_close = float(day["close"].iloc[-1])
    return out


def day_t(trades: pd.DataFrame, days: list) -> float:
    daily = trades.groupby("day")["net"].sum() if len(trades) else pd.Series(dtype=float)
    daily = daily.reindex(pd.DatetimeIndex(days), fill_value=0.0)
    sd = daily.std(ddof=1)
    return float(daily.mean() / sd * np.sqrt(len(daily))) if len(daily) > 1 and sd else float("nan")


def daily_series(trades: pd.DataFrame, days: list) -> pd.Series:
    daily = trades.groupby("day")["net"].sum() if len(trades) else pd.Series(dtype=float)
    return daily.reindex(pd.DatetimeIndex(days), fill_value=0.0)


def deepest_fall(daily: pd.Series) -> float:
    curve = np.r_[0.0, daily.cumsum().to_numpy()]
    return float(np.max(np.maximum.accumulate(curve) - curve))


def judge(rule: str, a: pd.DataFrame, b: pd.DataFrame, b2: pd.DataFrame, days_b: list) -> list[str]:
    fails = []
    if len(b) < 150:
        fails.append("B trades >= 150")
    if b["net"].sum() <= 0:
        fails.append("B realistic net > 0")
    if b2["net"].sum() <= 0:
        fails.append("B doubled net > 0")
    if not (day_t(b, days_b) >= 2.0):
        fails.append("B day-level t >= 2.0")
    if not (len(b) and b["net"].mean() >= 50.0):
        fails.append("B mean net/trade >= Rs 50")
    daily = daily_series(b, days_b)
    if not (len(daily) and daily.min() > -750.0):
        fails.append("B worst day better than -Rs 750")
    if not (len(daily) and deepest_fall(daily) < 2500.0):
        fails.append("B deepest fall < Rs 2,500")
    if a["net"].sum() <= 0:
        fails.append("A realistic net > 0")
    return fails


def main(argv: list | None = None) -> int:
    args = sys.argv[1:] if argv is None else argv
    data_dir = Path(args[0]) if args else DATA_DIR
    frames = {}
    for sym in UNIVERSE:
        frame, _ = load_frame(data_dir / f"{sym}.csv.gz")
        frames[sym] = frame
    days_a = sorted({d for f in frames.values() for d in f.index.date if WINDOW_A[0] <= d <= WINDOW_A[1]})
    days_b = sorted({d for f in frames.values() for d in f.index.date if WINDOW_B[0] <= d <= WINDOW_B[1]})
    cols = ["rule", "day", "side", "qty", "reason", "gross", "charges", "net", "stock"]
    results = {}
    for window, (lo, hi), mults in (("A", WINDOW_A, (1.0,)), ("B", WINDOW_B, (1.0, 2.0))):
        for mult in mults:
            rows = []
            for sym, frame in frames.items():
                rows += trades_for_stock(frame, sym, lo, hi, mult)
            results[(window, mult)] = pd.DataFrame(rows, columns=cols)
            print(f"window {window} multiplier {mult}: {len(rows)} trades", flush=True)
    for rule in RULES:
        a = results[("A", 1.0)].query("rule == @rule")
        b = results[("B", 1.0)].query("rule == @rule")
        b2 = results[("B", 2.0)].query("rule == @rule")
        for name, t, dd in (("A", a, days_a), ("B", b, days_b)):
            wins = t[t["net"] > 0]
            daily = daily_series(t, dd)
            print(
                f"{rule} {name}: trades={len(t)} net={t['net'].sum():.0f} mean={t['net'].mean() if len(t) else float('nan'):.2f} "
                f"day_t={day_t(t, dd):.3f} worst_day={daily.min() if len(daily) else float('nan'):.0f} "
                f"deepest_fall={deepest_fall(daily) if len(daily) else float('nan'):.0f} "
                f"win_share_ge_125={(t['net'] >= WIN_TARGET_NET).mean() if len(t) else float('nan'):.3f} "
                f"mean_net_per_winner={wins['net'].mean() if len(wins) else float('nan'):.1f} "
                f"exits={t['reason'].value_counts().to_dict()}",
                flush=True,
            )
        print(f"{rule} B doubled: net={b2['net'].sum():.0f}", flush=True)
        fails = judge(rule, a, b, b2, days_b)
        print(f"PASS ({rule})" if not fails else f"FAIL ({rule}): " + "; ".join(fails), flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
