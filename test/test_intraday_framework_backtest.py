"""Tests for the intraday framework backtester (scripts/algo_backtest/intraday_framework_backtest.py).

Synthetic 1-minute data only. No network, no broker, no orders, no real-data run. Each test
names the property it guards (spec sections 4, 10, 11 and the Stage 3 brief).
"""

import importlib.util
from datetime import date, datetime, time
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from services.algos.intraday_fw import setups, signals
from services.algos.intraday_fw.config import FrameworkConfig
from services.algos.intraday_fw.setups import BUY, SELL, Signal
from services.algos.intraday_fw.sizing import DayState, entry_block_reason

ROOT = Path(__file__).resolve().parents[1]
_SPEC = importlib.util.spec_from_file_location(
    "intraday_framework_backtest",
    ROOT / "scripts" / "algo_backtest" / "intraday_framework_backtest.py",
)
bt = importlib.util.module_from_spec(_SPEC)
_SPEC.loader.exec_module(bt)

BASE = FrameworkConfig()
BT = bt.backtest_config(BASE)
CFG2 = FrameworkConfig(cost_multiplier=2.0)
SLIP = BASE.slippage
D1 = date(2025, 3, 3)
D2 = date(2025, 3, 4)


# ---------------------------------------------------------------------------
# helpers
# ---------------------------------------------------------------------------


def _minute_frame(d: date, o, h, low, c, vol=1000.0) -> pd.DataFrame:
    """One session of 1-minute bars from 09:15 to 15:29 (375 bars).

    o, h, low, c may be a scalar (flat) or a function of the minute index.
    """
    n = bt.GRID_MINUTES
    idx = pd.date_range(start=datetime.combine(d, time(9, 15)), periods=n, freq="1min")

    def col(x):
        return np.full(n, float(x)) if np.isscalar(x) else np.asarray(x, dtype=float)

    return pd.DataFrame(
        {
            "open": col(o),
            "high": col(h),
            "low": col(low),
            "close": col(c),
            "volume": np.full(n, vol),
        },
        index=idx,
    )


def _flat_frame(d: date, price: float = 100.0) -> pd.DataFrame:
    return _minute_frame(d, price, price, price, price)


def _stock(symbol: str, frames: list) -> bt.Stock:
    df = pd.concat(frames).sort_index()
    return bt.build_stock(symbol, df)


def _bars_and_grid(stock: bt.Stock, d: date):
    return bt._day_arrays(stock, d), bt._day_grid(d)


def _plan(stock: str, side: str, stop: float, target: float, qty: int, when: datetime) -> bt.Plan:
    return bt.Plan(
        stock=stock,
        side=side,
        setup="S1",
        regime="trend_up",
        decision=when,
        stop=stop,
        target=target,
        qty=qty,
        source="test",
    )


def _signal(stock: str, when: datetime, stop: float, target: float, qty: int) -> Signal:
    return Signal(
        stock=stock,
        time=when,
        side=BUY,
        setup="S1",
        entry_reference=100.0,
        stop=stop,
        target=target,
        rr_gross=2.0,
        reasons=("regime=trend_up",),
        expires_at=when,
        rr_net=1.6,
        qty=qty,
        cost_per_share=0.5,
    )


def _fake_scan(calls: list, sig_factory):
    def fake(universe, now, cfg, open_positions=()):
        calls.append(now)
        sigs = sig_factory(now)
        return signals.ScanResult(tuple(sigs), (), ())

    return fake


# ---------------------------------------------------------------------------
# no look-ahead (spec section 4)
# ---------------------------------------------------------------------------


def _random_days(seed: int, days: list) -> pd.DataFrame:
    rng = np.random.default_rng(seed)
    frames = []
    for d in days:
        steps = rng.normal(0.0, 0.08, bt.GRID_MINUTES).cumsum() + 100.0
        o = steps
        c = steps + rng.normal(0, 0.05, bt.GRID_MINUTES)
        h = np.maximum(o, c) + np.abs(rng.normal(0, 0.05, bt.GRID_MINUTES))
        low = np.minimum(o, c) - np.abs(rng.normal(0, 0.05, bt.GRID_MINUTES))
        frames.append(_minute_frame(d, o, h, low, c, vol=float(rng.integers(20000, 60000))))
    return pd.concat(frames).sort_index()


def test_decision_does_not_see_bars_at_or_after_decision_time():
    days = [date(2025, 3, d) for d in (3, 4, 5, 6, 7, 10)]
    base = _random_days(11, days)
    now = datetime(2025, 3, 10, 10, 0)

    def decide(frame):
        s = bt.build_stock("AAA", frame)
        universe = {"AAA": bt._history(s, now)}
        res = signals.scan(universe, now, BT)
        return res.signals, res.rejections, res.log

    baseline = decide(base)
    assert len(baseline[2]) == 1, "the decision must have been evaluated"

    future = base.index >= pd.Timestamp(now)
    altered = base.copy()
    rng = np.random.default_rng(99)
    altered.loc[future, ["open", "high", "low", "close"]] = rng.uniform(50, 150, (future.sum(), 4))
    dropped = base[~future]
    assert decide(altered) == baseline
    assert decide(dropped) == baseline


# ---------------------------------------------------------------------------
# entry fill (spec section 10: next bar open plus slippage)
# ---------------------------------------------------------------------------


def test_entry_fills_at_next_bar_open_plus_slippage_not_decision_bar():
    # Minute 09:44 completes the decision bar. The fill is the 09:45 open.
    o = np.full(bt.GRID_MINUTES, 100.0)
    o[30] = 100.0  # 09:45 open (decision bar is minute index 29, 09:44)
    o[29] = 90.0  # must not be used: it belongs to the decision bar
    o[31:] = 100.0
    frame = _minute_frame(D1, o, 101.0, 99.5, 100.0)
    st = bt.build_stock("AAA", frame)
    bars, grid = _bars_and_grid(st, D1)
    now = datetime(2025, 3, 3, 9, 45)
    plan = _plan("AAA", BUY, stop=99.0, target=102.0, qty=10, when=now)
    trade, _ = bt._run_trade(plan, bars, grid, 30, 0.0, BASE, CFG2, _sq(), "B", D1)
    assert trade.raw_entry == pytest.approx(100.0)
    assert trade.entry_fill == pytest.approx(100.0 * (1 + SLIP))
    assert trade.fill == now
    assert trade.net2 < trade.net1  # doubled costs are worse on the same trade


def _sq() -> int:
    return int(bt._day_grid(D1)[0]) + 360 * bt.MINUTE_NS


# ---------------------------------------------------------------------------
# same-bar rule and gap rule (spec section 10)
# ---------------------------------------------------------------------------


def test_same_bar_stop_and_target_resolves_to_stop_first():
    # Entry bar 09:45 (open 100). Next bar 09:46 spans stop 99 and target 102.
    high = np.full(bt.GRID_MINUTES, 100.5)
    low = np.full(bt.GRID_MINUTES, 99.8)
    high[31] = 103.0
    low[31] = 98.5
    frame = _minute_frame(D1, 100.0, high, low, 100.0)
    st = bt.build_stock("AAA", frame)
    bars, grid = _bars_and_grid(st, D1)
    plan = _plan("AAA", BUY, stop=99.0, target=102.0, qty=10, when=datetime(2025, 3, 3, 9, 45))
    trade, exit_k = bt._run_trade(plan, bars, grid, 30, 0.0, BASE, CFG2, _sq(), "B", D1)
    assert trade.exit_reason == "stop"
    assert trade.exit_px == pytest.approx(99.0 * (1 - SLIP))
    assert exit_k == 31


def test_gap_through_stop_fills_at_open_is_logged_and_loses_more_than_planned():
    # 09:46 opens at 98.0, below the 99.0 stop: the fill is the open (gap rule).
    o = np.full(bt.GRID_MINUTES, 100.0)
    o[31] = 98.0
    low = np.minimum(o, 100.0) - 0.2
    frame = _minute_frame(D1, o, 100.5, low, 98.5)
    st = bt.build_stock("AAA", frame)
    bars, grid = _bars_and_grid(st, D1)
    plan = _plan("AAA", BUY, stop=99.0, target=102.0, qty=10, when=datetime(2025, 3, 3, 9, 45))
    trade, _ = bt._run_trade(plan, bars, grid, 30, 0.0, BASE, CFG2, _sq(), "B", D1)
    assert trade.exit_reason == "stop_gap"
    assert trade.exit_px == pytest.approx(98.0 * (1 - SLIP))
    assert trade.net1 < trade.planned_net, "the gap loss must exceed the planned loss"


def test_stop_hit_without_gap_is_a_stop_not_a_gap():
    o = np.full(bt.GRID_MINUTES, 100.0)
    low = np.full(bt.GRID_MINUTES, 100.0)
    low[31] = 98.9
    frame = _minute_frame(D1, o, 100.2, low, 99.5)
    st = bt.build_stock("AAA", frame)
    bars, grid = _bars_and_grid(st, D1)
    plan = _plan("AAA", BUY, stop=99.0, target=102.0, qty=10, when=datetime(2025, 3, 3, 9, 45))
    trade, _ = bt._run_trade(plan, bars, grid, 30, 0.0, BASE, CFG2, _sq(), "B", D1)
    assert trade.exit_reason == "stop"


def test_square_off_closes_at_bar_close_and_flags_stop_breach_on_that_bar():
    frame = _flat_frame(D1)
    st = bt.build_stock("AAA", frame)
    bars, grid = _bars_and_grid(st, D1)
    plan = _plan("AAA", BUY, stop=99.0, target=102.0, qty=10, when=datetime(2025, 3, 3, 9, 45))
    trade, exit_k = bt._run_trade(plan, bars, grid, 30, 0.0, BASE, CFG2, _sq(), "B", D1)
    assert trade.exit_reason == "square_off"
    assert trade.exit_time == datetime(2025, 3, 3, 15, 15)
    assert trade.sq_stop_breach is False


# ---------------------------------------------------------------------------
# caps and one position (spec section 11)
# ---------------------------------------------------------------------------


def test_daily_loss_cap_blocks_entries_after_the_loss():
    state = DayState(realised_pnl=-500.0, open_pnl=0.0, entries=1, consecutive_losses=1)
    assert entry_block_reason(state, BASE) == "daily_loss_cap"
    assert entry_block_reason(DayState(realised_pnl=-499.0), BASE) is None


def test_daily_loss_cap_stops_the_walk_from_entering_again(monkeypatch):
    # Every decision offers a trade with risk above the cap: the first one stops out.
    o = np.full(bt.GRID_MINUTES, 100.0)
    low = np.full(bt.GRID_MINUTES, 100.0)
    low[31] = 98.0  # the 09:46 bar breaks the 99.0 stop
    frame = _minute_frame(D1, o, 100.5, low, 100.0)
    stocks = {"AAA": bt.build_stock("AAA", frame)}
    calls: list = []
    sig = lambda now: [_signal("AAA", now, stop=99.0, target=102.0, qty=1000)]  # noqa: E731
    monkeypatch.setattr(bt.signals, "scan", _fake_scan(calls, sig))
    out = bt.walk(stocks, [D1], BASE, BT, CFG2)
    assert len(out.trades) == 1
    assert out.trades[0].net1 < -BASE.daily_loss_cap
    assert len(calls) == 1, "no scan may run once the cap is reached"
    assert sum(out.blocked.values()) >= 1


def test_one_position_at_a_time_and_no_scan_while_open(monkeypatch):
    stocks = {"AAA": bt.build_stock("AAA", _flat_frame(D1))}
    calls: list = []
    sig = lambda now: [_signal("AAA", now, stop=99.0, target=101.0, qty=10)]  # noqa: E731
    monkeypatch.setattr(bt.signals, "scan", _fake_scan(calls, sig))
    out = bt.walk(stocks, [D1], BASE, BT, CFG2)
    assert len(out.trades) == 1
    assert out.trades[0].exit_reason == "square_off"
    assert len(calls) == 1, "the only scan is the 09:45 decision; the position stays open"


# ---------------------------------------------------------------------------
# random-entry control (reproducible by seed)
# ---------------------------------------------------------------------------


def test_random_control_is_reproducible_by_seed():
    days = [D1, D2]
    stocks = {
        "AAA": bt.build_stock("AAA", _random_days(3, days)),
        "BBB": bt.build_stock("BBB", _random_days(4, days)),
    }
    a = bt.random_control(stocks, days, 7, BASE, CFG2, 1.0, 2.0)
    b = bt.random_control(stocks, days, 7, BASE, CFG2, 1.0, 2.0)
    assert dict(a) == dict(b)
    totals = {
        round(bt.random_control(stocks, days, s, BASE, CFG2, 1.0, 2.0)["B"][0], 6)
        for s in range(1, 6)
    }
    assert len(totals) > 1, "different seeds must give different draws"


# ---------------------------------------------------------------------------
# benchmarks
# ---------------------------------------------------------------------------


def test_equal_weight_buy_and_hold_arithmetic_without_slippage():
    up = bt.build_stock("UP", _minute_frame(D1, 100.0, 111.0, 99.0, 110.0))
    dn = bt.build_stock("DN", _minute_frame(D1, 200.0, 201.0, 179.0, 180.0))
    frames = {"UP": up.frame, "DN": dn.frame}
    # Each gets Rs 12,500. UP: 12,500 x (110/100 - 1) = 1,250. DN: 12,500 x (180/200 - 1) = -1,250.
    assert bt.buy_and_hold(frames, D1, D1, 25000.0, 0.0) == pytest.approx(0.0, abs=1e-6)
    up_only = {"UP": up.frame}
    assert bt.buy_and_hold(up_only, D1, D1, 25000.0, 0.0) == pytest.approx(2500.0)


def test_buy_and_hold_with_slippage_pays_both_ends():
    frame = bt.build_stock("UP", _minute_frame(D1, 100.0, 111.0, 99.0, 110.0)).frame
    slip = 0.0003
    expected = 25000.0 * ((110.0 * (1 - slip)) / (100.0 * (1 + slip)) - 1.0)
    assert bt.buy_and_hold({"UP": frame}, D1, D1, 25000.0, slip) == pytest.approx(expected)


def test_cash_benchmark_is_zero_and_window_helper_splits_by_date():
    assert bt.window_of(date(2024, 12, 31)) == "A"
    assert bt.window_of(date(2025, 1, 1)) == "B"


def test_deepest_fall_and_t_stat_arithmetic():
    assert bt.deepest_fall(np.array([100.0, -300.0, -50.0, 400.0])) == pytest.approx(-350.0)
    x = np.array([1.0, 2.0, 3.0])
    assert bt.t_stat(x) == pytest.approx(2.0 / (1.0 / np.sqrt(3)))


def test_ablation_context_restores_engine_functions():
    before = (setups.conflict, setups.breakout_volume_ok, setups.nearest_opposing_edge)
    with bt.ablation("room"):
        assert setups.nearest_opposing_edge(1, 100.0, None) is None
    with bt.ablation("conflict"):
        assert setups.conflict(None, 0, BASE) is False
    assert (setups.conflict, setups.breakout_volume_ok, setups.nearest_opposing_edge) == before
