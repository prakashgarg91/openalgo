import numpy as np
import pandas as pd

from scripts.algo_backtest import atm200_profit_lock as pl
from scripts.algo_backtest import atm200_timing_stress as ts


def _bars(values, start="2026-01-05 10:15"):
    idx = pd.date_range(start, periods=len(values), freq="5min")
    rows = [{"open": v, "high": v + 1.0, "low": v - 1.0, "close": v} for v in values]
    return pd.DataFrame(rows, index=idx)


def test_no_lock_equals_the_combined_timing_variant():
    rng = np.random.default_rng(3)
    for _ in range(25):
        n = 40
        long_ = 50 + np.cumsum(rng.normal(0, 1.0, n))
        gap = 100 + np.cumsum(rng.normal(0, 3.0, n))
        sold = _bars(long_ + gap)
        longb = _bars(long_)
        end = sold.index[-1]
        a = pl.replay_lock(sold, longb, sold.index[0], end, 60.0, None)
        b = ts.replay_trade(sold, longb, sold.index[0], end, 60.0, "e_all")
        assert (a is None) == (b is None)
        if a is not None:
            assert a["gross"] == b["gross"]
            assert a["why"] == b["why"]
            assert a["exit_ts"] == b["exit_ts"]


def test_lock_closes_early_on_a_steady_winner():
    long_ = np.full(30, 50.0)
    gap = np.linspace(100.0, 60.0, 30)
    sold = _bars(long_ + gap)
    longb = _bars(long_)
    end = sold.index[-1]
    free = pl.replay_lock(sold, longb, sold.index[0], end, 60.0, None)
    locked = pl.replay_lock(sold, longb, sold.index[0], end, 60.0, 500.0)
    assert locked["why"] == "lock"
    assert locked["exit_ts"] < free["exit_ts"]
    assert locked["gross"] > 0
