"""Framework v2 calibration: count qualified signals per stock per month on window A only.

Registration: docs/algos/intraday-framework-v2-registration-2026-12.md. This counts signals and nothing else:
no price outcome, stop, target, rupee or win rate is computed. Levels L0 to L5 are applied cumulatively in the
registered order; the run stops at the first level that meets the frequency target.

    uv run python -u -m scripts.algo_backtest.framework_v2_calibration
"""

import statistics
import sys
from collections import defaultdict
from dataclasses import replace
from datetime import date
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from scripts.algo_backtest import intraday_framework_backtest as bt  # noqa: E402
from services.algos.intraday_fw import signals  # noqa: E402
from services.algos.intraday_fw.config import FrameworkConfig  # noqa: E402

LADDER = (
    ("L0", {}),
    ("L1", {"adx_trend_min": 18.0, "adx_range_max": 20.0}),
    ("L2", {"volatile_atr_pct": 0.012}),
    ("L3", {"s1_max_pullback": 10, "s1_depth_max_atr": 2.0}),
    ("L4", {"breakout_volume_mult": 1.0}),
    ("L5", {"stop_max_atr": 2.5, "room_mult": 1.0}),
)
MEDIAN_LOW, MEDIAN_HIGH, MAX_ONE_STOCK = 1.0, 3.0, 6.0


def level_config(upto: int) -> FrameworkConfig:
    cfg = FrameworkConfig()
    for _, changes in LADDER[: upto + 1]:
        cfg = replace(cfg, **changes)
    return cfg


def count_level(stocks: dict, days: list, cfg: FrameworkConfig) -> dict:
    """Return {stock: set of dates with at least one qualified signal}."""
    cfg_scan = bt.backtest_config(cfg)
    hit: dict = defaultdict(set)
    for d in days:
        grid = bt._day_grid(d)
        for k in range(len(grid) - 1):
            now = pd.Timestamp(int(grid[k]) + bt.MINUTE_NS).to_pydatetime()
            if not bt._decision_time(now, cfg):
                continue
            universe = {}
            for sym, s in stocks.items():
                if d not in s.days:
                    continue
                sub = bt._history(s, now)
                if len(sub):
                    universe[sym] = sub
            if not universe:
                continue
            for sig in signals.scan(universe, now, cfg_scan).signals:
                hit[sig.stock].add(d)
    return hit


def per_month(hit: dict, symbols: list, days: list) -> dict:
    months = len({(d.year, d.month) for d in days})
    return {s: len(hit.get(s, ())) / months for s in symbols}


def main(argv: list | None = None) -> int:
    only = [int(a) for a in (argv if argv is not None else sys.argv[1:])]
    symbols = list(bt.UNIVERSE)
    stocks = {}
    for sym in symbols:
        frame, _ = bt.load_frame(bt.DATA_DIR / f"{sym}.csv.gz")
        stocks[sym] = bt.build_stock(sym, frame)
    days = sorted(
        {d for s in stocks.values() for d in s.days if bt.WINDOW_A[0] <= d <= date(2024, 12, 31)}
    )
    print(f"window A trading days: {len(days)}")
    for i, (name, _) in enumerate(LADDER):
        if only and i not in only:
            continue
        cfg = level_config(i)
        hit = count_level(stocks, days, cfg)
        rate = per_month(hit, symbols, days)
        med = statistics.median(rate.values())
        top = max(rate.values())
        print(f"{name}: median signals/stock/month={med:.2f} max={top:.2f}")
        print("  " + ", ".join(f"{s}={rate[s]:.2f}" for s in symbols))
        if med >= MEDIAN_LOW:
            over = med > MEDIAN_HIGH or top > MAX_ONE_STOCK
            print(f"CHOSEN {name}" + (" (overshoots the 1 to 3 target; reported, kept)" if over else ""))
            return 0
    print("NO LEVEL MET THE TARGET: framework retired as not producing enough signals.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
