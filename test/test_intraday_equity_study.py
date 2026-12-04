import numpy as np
import pandas as pd

from scripts.algo_backtest import intraday_equity_study as st
from scripts.algo_backtest.lead_lag_study import leg_charges


def make_day(closes, start="2025-03-03 09:15", spread=0.0004, volume=1000):
    idx = pd.date_range(start, periods=len(closes), freq="1min")
    c = np.asarray(closes, float)
    o = np.r_[c[0], c[:-1]]
    h = np.maximum(o, c) * (1 + spread)
    lo = np.minimum(o, c) * (1 - spread)
    return pd.DataFrame(
        {"open": o, "high": h, "low": lo, "close": c, "volume": float(volume)}, index=idx
    )


def flat_then(values, n_flat=30, level=100.0):
    return np.r_[np.full(n_flat, level), np.asarray(values, float)]


def test_r1_long_on_first_close_above_the_opening_range():
    closes = flat_then([100.0, 100.0, 101.0, 101.2, 101.4], level=100.0)
    day = make_day(np.r_[closes, np.full(400 - len(closes), 101.4)][:375])
    plan = st.plan_r1(day)
    assert plan is not None and plan.side == 1
    assert day.index[plan.idx].time() == st._t(9, 47)


def test_r1_ignores_breakouts_after_13_00():
    closes = np.full(375, 100.0)
    closes[225:] = 105.0  # 13:00 is minute 225 (9:15 + 225)
    day = make_day(closes)
    assert st.plan_r1(day) is None or day.index[st.plan_r1(day).idx].time() <= st._t(13, 0)


def test_stop_beats_target_when_one_bar_touches_both():
    day = make_day(np.full(375, 100.0))
    day.iloc[40, day.columns.get_loc("high")] = 102.0
    day.iloc[40, day.columns.get_loc("low")] = 98.0
    plan = st.Plan("R1", 35, 1, 0.0065, 0.0035, st._t(15, 15))
    trade = st.run_trade(day, plan)
    assert trade["reason"] == "stop"


def test_gap_open_beyond_the_stop_fills_at_the_open():
    closes = np.full(375, 100.0)
    day = make_day(closes)
    day.iloc[40, day.columns.get_loc("open")] = 98.0
    day.iloc[40, day.columns.get_loc("low")] = 97.5
    plan = st.Plan("R1", 35, 1, 0.0065, 0.0035, st._t(15, 15))
    trade = st.run_trade(day, plan)
    assert trade["reason"] == "stop"
    assert trade["gross"] < -0.015 * 250  # a 2 percent adverse open, 250 shares


def test_time_exit_happens_at_the_close_of_the_bar_labelled_15_15():
    closes = np.full(375, 100.0)
    closes[360:] = 100.1  # label 15:15 is minute 360
    day = make_day(closes, spread=0.0)
    plan = st.Plan("R1", 35, 1, 0.0065, 0.0035, st._t(15, 15))
    trade = st.run_trade(day, plan)
    assert trade["reason"] == "time"
    qty = trade["qty"]
    expected = (100.1 * (1 - st.SLIP) - 100.0 * (1 + st.SLIP)) * qty
    assert abs(trade["gross"] - expected) < 1e-6


def test_quantity_is_capital_over_entry_and_charges_match_the_leg_function():
    closes = np.full(375, 123.0)
    day = make_day(closes, spread=0.0)
    plan = st.Plan("R1", 35, -1, 0.0065, 0.0035, st._t(15, 15))
    trade = st.run_trade(day, plan)
    assert trade["qty"] == int(25000 // 123.0)
    fill_in = 123.0 * (1 - st.SLIP)
    fill_out = 123.0 * (1 + st.SLIP)
    expected = leg_charges(trade["qty"] * fill_in, "sell") + leg_charges(trade["qty"] * fill_out, "buy")
    assert abs(trade["charges"] - expected) < 1e-9
    assert abs(st.run_trade(day, plan, 2.0)["charges"] - 2 * expected) < 1e-9


def test_r3_shorts_a_gap_up_and_targets_the_nearer_of_the_two_levels():
    closes = np.full(375, 101.0)
    day = make_day(closes, spread=0.0)
    day.iloc[0, day.columns.get_loc("open")] = 101.0
    plan = st.plan_r3(day, prev_close=100.0)
    assert plan is not None and plan.side == -1
    assert plan.target_price == max(101.0 * (1 - 0.0065), 100.0)
    assert plan.exit_label == st._t(11, 30)


def test_r3_is_skipped_for_a_small_gap_or_a_missing_previous_close():
    day = make_day(np.full(375, 100.2), spread=0.0)
    assert st.plan_r3(day, prev_close=100.0) is None
    assert st.plan_r3(day, prev_close=None) is None


def test_r2_long_in_an_up_trend_when_a_green_bar_dips_to_vwap():
    n = 375
    closes = np.linspace(100.0, 103.0, n)
    day = make_day(closes, spread=0.0)
    i = 60  # label 10:15
    vwap_guess = float(((day["high"] + day["low"] + day["close"]) / 3.0).iloc[: i + 1].mean())
    day.iloc[i, day.columns.get_loc("low")] = vwap_guess * 1.001
    day.iloc[i, day.columns.get_loc("open")] = day["close"].iloc[i] - 0.05
    plan = st.plan_r2(day)
    assert plan is not None
    assert plan.side == 1
    assert day.index[plan.idx].time() >= st._t(10, 0)


def test_judge_fails_a_rule_with_too_few_trades():
    empty = pd.DataFrame(columns=["net", "day"])
    assert "B trades >= 150" in st.judge("R1", empty, empty, empty, [])
