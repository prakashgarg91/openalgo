"""Profit-lock replay of the ATM 200 spread (read only). Registration: docs/algos/profit-lock-registration-2026-12.md.

Control = the combined timing variant (e_all). Lock copy = same trade, closed at the next 5-minute bar close once a bar close shows
a gross profit of at least the lock. One run, no tuning.
"""

import csv
import sys
from pathlib import Path

sys.dont_write_bytecode = True
REPO_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO_ROOT))

import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

from scripts.algo_backtest import atm200_timing_stress as ts  # noqa: E402
from services.algos import atm200_rule as rule  # noqa: E402
from services.algos import eod_screen as es  # noqa: E402
from services.algos import nse_lots  # noqa: E402

LOCKS = {"lock1000": 1000.0, "lock500": 500.0}
BOOT = 2000
SEED = 20261204


def replay_lock(sold, long_, entry_ts, end_ts, gate_credit, lock, lot=rule.LOT):
    """The e_all trade, plus the profit lock when lock is not None (lock=None must equal e_all)."""
    if entry_ts not in sold.index or entry_ts not in long_.index:
        return None
    entry_index = sold.index.get_loc(entry_ts)
    fill_index = entry_index + 1
    if fill_index >= len(sold.index):
        return None
    fill_ts = sold.index[fill_index]
    if fill_ts not in long_.index:
        return None
    sold_entry = float(sold.loc[fill_ts, "close"])
    long_entry = float(long_.loc[fill_ts, "close"])
    credit = sold_entry - long_entry
    if gate_credit <= rule.MIN_CREDIT_POINTS or credit <= 0:
        return None
    aligned = sold.join(long_, lsuffix="_sold", rsuffix="_long", how="inner")
    path = aligned.loc[(aligned.index > fill_ts) & (aligned.index <= end_ts)]
    if path.empty:
        return None
    exit_value = float(path.iloc[-1].close_sold - path.iloc[-1].close_long)
    why, chosen = "time", len(path) - 1
    for i, row in enumerate(path.itertuples()):
        value = float(row.close_sold - row.close_long)
        reason = rule.exit_decision(credit, value, is_last_bar=(i == len(path) - 1))
        if float(row.high_sold - row.low_long) >= rule.STOP * credit:
            reason = "stop"
        if reason is None and lock is not None and rule.pnl_rupees(credit, value, lot) >= lock:
            reason = "lock"
        if reason is not None:
            exit_value, why, chosen = value, reason, i
            break
    row = path.iloc[chosen]
    sold_exit, long_exit = float(row.close_sold), float(row.close_long)
    stopped_intrabar = False
    if why == "stop":
        stop_fill = min(
            float(rule.WIDTH), max(rule.STOP * credit, float(row.open_sold - row.open_long))
        )
        exit_value = stop_fill
        long_exit = float(row.open_long)
        sold_exit = long_exit + stop_fill
        stopped_intrabar = True
    if not stopped_intrabar and chosen < len(path) - 1:
        chosen += 1
        row = path.iloc[chosen]
        sold_exit, long_exit = float(row.close_sold), float(row.close_long)
        exit_value = sold_exit - long_exit
    exit_value = min(float(rule.WIDTH), max(0.0, exit_value))
    return {
        "credit": credit,
        "exit": exit_value,
        "why": why,
        "sold_entry": sold_entry,
        "long_entry": long_entry,
        "sold_exit": sold_exit,
        "long_exit": long_exit,
        "exit_ts": path.index[chosen],
        "gross": rule.pnl_rupees(credit, exit_value, lot),
    }


def run(repo: Path) -> dict[str, pd.DataFrame]:
    with (repo / "MANIFEST.csv").open(encoding="utf-8") as fh:
        expiries = sorted(pd.Timestamp(row["expiry"]) for row in csv.DictReader(fh))
    idx = (
        pd.read_csv(repo / "index" / "nifty_1m.csv", parse_dates=["timestamp"])
        .set_index("timestamp")
        .sort_index()["close"]
    )
    vix = ts.zsr.daily(repo, "_INDIAVIX.csv")
    sessions = sorted(set(idx.index.normalize()))
    entry_offset, exit_offset = pd.Timedelta(hours=10, minutes=15), pd.Timedelta(hours=15)
    names = ["control", *LOCKS]
    output = {n: [] for n in names}
    for expiry in expiries:
        data = ts.load_expiry(repo, expiry.strftime("%Y-%m-%d"))
        lot = nse_lots.nifty_lot(expiry)
        if lot is None:
            continue
        for day in sessions:
            if not (0 < (expiry - day).days <= rule.MAX_DAYS_TO_EXPIRY):
                continue
            later = [s for s in sessions if s > day]
            if not later or later[0] > expiry:
                continue
            next_day = later[0]
            t0 = day + entry_offset
            if t0 not in idx.index:
                continue
            prev = [s for s in sessions if s < day]
            vix_prev = vix.get(prev[-1]) if prev else None
            sold_strike = rule.atm_strike(float(idx.loc[t0]))
            sold, long_ = data.get(("CE", sold_strike)), data.get(("CE", sold_strike + rule.WIDTH))
            if sold is None or long_ is None or t0 not in sold.index or t0 not in long_.index:
                continue
            plan = rule.plan_entry(
                float(idx.loc[t0]),
                vix_prev,
                float(sold.loc[t0, "close"]),
                float(long_.loc[t0, "close"]),
            )
            if (
                plan.skipped_reason is not None
                or plan.sold_strike != sold_strike
                or plan.bought_strike != sold_strike + rule.WIDTH
            ):
                continue
            end_ts = next_day + exit_offset
            for name in names:
                lock = LOCKS.get(name)
                trade = replay_lock(sold, long_, t0, end_ts, float(plan.credit_points), lock, lot)
                if trade is None:
                    continue
                cost = es.leg_cost(-1, trade["sold_entry"], trade["sold_exit"], day, next_day, lot)
                cost += es.leg_cost(1, trade["long_entry"], trade["long_exit"], day, next_day, lot)
                output[name].append(
                    {
                        "date": day,
                        "why": trade["why"],
                        "gross": trade["gross"],
                        "cost": cost,
                        "net": trade["gross"] - cost,
                        "net2x": trade["gross"] - 2 * cost,
                    }
                )
    return {n: pd.DataFrame(rows) for n, rows in output.items()}


def paired_lower_bound(control: pd.DataFrame, lock: pd.DataFrame) -> tuple[float, float]:
    """Mean per-trade improvement and its 95 percent lower bound, resampling whole weeks."""
    m = control[["date", "net"]].merge(lock[["date", "net"]], on="date", suffixes=("_c", "_l"))
    m["diff"] = m["net_l"] - m["net_c"]
    m["week"] = m["date"].dt.to_period("W")
    groups = [g["diff"].to_numpy() for _, g in m.groupby("week")]
    rng = np.random.default_rng(SEED)
    means = []
    for _ in range(BOOT):
        pick = rng.integers(0, len(groups), len(groups))
        vals = np.concatenate([groups[i] for i in pick])
        means.append(vals.mean())
    return float(m["diff"].mean()), float(np.quantile(means, 0.05))


def main() -> int:
    frames = run(ts.DATA_REPO)
    ctrl = frames["control"]
    for name, frame in frames.items():
        res = ts.summarize(frame)
        early = int((frame["why"] == "lock").sum())
        print(
            f"{name}: trades={res['trades']} net={res['realistic']} doubled={res['doubled']} "
            f"mean={res['mean']:.2f} t={res['t']:.3f} worst={res['worst']} "
            f"deepest_fall={res['dd']} lock_exits={early} wins={(frame['net'] > 0).mean():.3f}"
        )
        if name != "control":
            mean_imp, lb = paired_lower_bound(ctrl, frame)
            print(f"  paired improvement mean={mean_imp:.2f} lower95={lb:.2f}")
            fails = []
            if res["realistic"] <= 0:
                fails.append("net not above zero")
            if res["doubled"] <= 0:
                fails.append("doubled net not above zero")
            if res["dd"] > ts.summarize(ctrl)["dd"]:
                fails.append("deepest fall worse than control")
            if early < 100:
                fails.append("fewer than 100 lock exits")
            if lb <= 0:
                fails.append("paired lower bound not above zero")
            print("  PASS" if not fails else "  FAIL: " + "; ".join(fails))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
