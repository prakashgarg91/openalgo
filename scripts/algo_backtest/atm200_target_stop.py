"""Rs 1,000 take-profit with a Rs 1,000 stop on the ATM 200 spread (read only).

Registration: docs/algos/target-stop-1000-registration-2026-12.md. Reuses the replay loop of atm200_profit_lock
(same trades, same costs, same control); only the per-trade exit rule differs.
"""

import sys
from pathlib import Path

sys.dont_write_bytecode = True
REPO_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO_ROOT))

import numpy as np  # noqa: E402

from scripts.algo_backtest import atm200_profit_lock as pl  # noqa: E402
from scripts.algo_backtest import atm200_timing_stress as ts  # noqa: E402
from services.algos import atm200_rule as rule  # noqa: E402

TARGET = 1000.0
STOP = 1000.0
WORST_FIVE_PCT_LIMIT = -2500.0


def replay_band(sold, long_, entry_ts, end_ts, gate_credit, take, lot=rule.LOT, stop=STOP):
    """The e_all trade plus a rupee take-profit (bar close) and a rupee stop (inside the bar)."""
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
    stop_value = credit + (stop / lot if stop is not None else 1e9)
    exit_value = float(path.iloc[-1].close_sold - path.iloc[-1].close_long)
    why, chosen = "time", len(path) - 1
    for i, row in enumerate(path.itertuples()):
        value = float(row.close_sold - row.close_long)
        reason = rule.exit_decision(credit, value, is_last_bar=(i == len(path) - 1))
        worst = float(row.high_sold - row.low_long)
        if worst >= rule.STOP * credit:
            reason = "stop"
        if stop is not None and worst >= stop_value:
            reason = "stop1000"
        if (
            reason is None
            and take is not None
            and rule.pnl_rupees(credit, value, lot) >= take
        ):
            reason = "lock"
        if reason is not None:
            exit_value, why, chosen = value, reason, i
            break
    row = path.iloc[chosen]
    sold_exit, long_exit = float(row.close_sold), float(row.close_long)
    stopped_intrabar = False
    if why in ("stop", "stop1000"):
        level = rule.STOP * credit if why == "stop" else stop_value
        fill = min(float(rule.WIDTH), max(level, float(row.open_sold - row.open_long)))
        exit_value = fill
        long_exit = float(row.open_long)
        sold_exit = long_exit + fill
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


def _control(sold, long_, entry_ts, end_ts, gate_credit, take, lot=rule.LOT):
    return pl.replay_lock(sold, long_, entry_ts, end_ts, gate_credit, None, lot)


def main() -> int:
    original = pl.replay_lock

    def dispatch(sold, long_, entry_ts, end_ts, gate_credit, lock, lot=rule.LOT):
        if lock is None:
            return original(sold, long_, entry_ts, end_ts, gate_credit, None, lot)
        return replay_band(sold, long_, entry_ts, end_ts, gate_credit, lock, lot)

    pl.replay_lock = dispatch
    pl.LOCKS = {"band1000": TARGET}
    frames = pl.run(ts.DATA_REPO)
    ctrl = frames["control"]
    for name, frame in frames.items():
        res = ts.summarize(frame)
        print(
            f"{name}: trades={res['trades']} net={res['realistic']} doubled={res['doubled']} "
            f"mean={res['mean']:.2f} t={res['t']:.3f} worst={res['worst']} deepest_fall={res['dd']} "
            f"wins={(frame['net'] > 0).mean():.3f} "
            f"exits={frame['why'].value_counts().to_dict()} p05_trade={np.quantile(frame['net'], 0.05):.0f}"
        )
        if name != "control":
            mean_imp, lb = pl.paired_lower_bound(ctrl, frame)
            print(f"  paired improvement mean={mean_imp:.2f} lower95={lb:.2f}")
            fails = []
            if res["realistic"] <= 0:
                fails.append("net not above zero")
            if res["doubled"] <= 0:
                fails.append("doubled net not above zero")
            if res["dd"] > ts.summarize(ctrl)["dd"]:
                fails.append("deepest fall worse than control")
            if float(np.quantile(frame["net"], 0.05)) < WORST_FIVE_PCT_LIMIT:
                fails.append("the Rs 1,000 stop does not hold (5th percentile trade below -2,500)")
            if lb <= 0:
                fails.append("paired lower bound not above zero")
            print("  PASS" if not fails else "  FAIL: " + "; ".join(fails))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
