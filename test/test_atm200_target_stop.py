import numpy as np
import pandas as pd

from scripts.algo_backtest import atm200_profit_lock as pl
from scripts.algo_backtest import atm200_target_stop as tsr


def _bars(values, start="2026-01-05 10:15"):
    idx = pd.date_range(start, periods=len(values), freq="5min")
    rows = [{"open": v, "high": v + 1.0, "low": v - 1.0, "close": v} for v in values]
    return pd.DataFrame(rows, index=idx)


def test_no_target_and_no_stop_equals_the_control():
    rng = np.random.default_rng(5)
    for _ in range(20):
        n = 40
        long_ = 50 + np.cumsum(rng.normal(0, 1.0, n))
        gap = 100 + np.cumsum(rng.normal(0, 3.0, n))
        sold, longb = _bars(long_ + gap), _bars(long_)
        end = sold.index[-1]
        a = tsr.replay_band(sold, longb, sold.index[0], end, 60.0, None, stop=None)
        b = pl.replay_lock(sold, longb, sold.index[0], end, 60.0, None)
        assert (a is None) == (b is None)
        if a is not None:
            assert a["gross"] == b["gross"]
            assert a["why"] == b["why"]


def test_stop_fires_on_a_rising_spread_and_loss_is_near_the_stop():
    long_ = np.full(30, 50.0)
    gap = np.linspace(100.0, 140.0, 30)
    sold, longb = _bars(long_ + gap), _bars(long_)
    out = tsr.replay_band(sold, longb, sold.index[0], sold.index[-1], 60.0, None)
    assert out["why"] == "stop1000"
    assert -1500.0 < out["gross"] < -900.0


def test_a_gap_open_past_the_stop_fills_at_the_open():
    long_ = np.full(12, 50.0)
    gap = np.r_[np.full(6, 100.0), np.full(6, 170.0)]
    sold, longb = _bars(long_ + gap), _bars(long_)
    out = tsr.replay_band(sold, longb, sold.index[0], sold.index[-1], 60.0, None)
    assert out["why"] == "stop1000"
    assert out["gross"] < -3000.0
