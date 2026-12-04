import numpy as np
import pandas as pd
import pytest

from scripts.algo_backtest.lead_lag_study import (
    LEADERS,
    bootstrap_ic,
    build_features,
    build_targets,
    leg_charges,
    ridge_fit,
    round_trip_charges,
    trade_simulation,
    trade_simulation_reference,
)


def _fixture_bars(days=4, bars_per_day=20):
    rows = []
    starts = pd.date_range("2024-01-02", periods=days, freq="B")
    for di, day in enumerate(starts):
        for minute in range(bars_per_day):
            close = 100 + di * 5 + minute * (0.03 + di * 0.02)
            row = {
                "timestamp": day + pd.Timedelta(hours=9, minutes=15 + minute),
                "stock": "TEST",
                "close": close,
            }
            row.update(
                {
                    leader: close * (1 + (j + 1) * minute * 0.00001)
                    for j, leader in enumerate(LEADERS)
                }
            )
            rows.append(row)
    return pd.DataFrame(rows)


def _daily(rows):
    return pd.DataFrame(rows, columns=["timestamp_utc", "close"])


def test_features_do_not_look_ahead_and_truncate_consistently():
    bars = _fixture_bars()
    sp = _daily([("2024-01-01", 100), ("2024-01-02", 101), ("2024-01-03", 99), ("2024-01-04", 103)])
    vix = _daily([("2023-12-01", 12), ("2023-12-02", 13), ("2024-01-01", 14), ("2024-01-02", 11)])
    baseline = build_features(bars, sp, vix)
    target_time = pd.Timestamp("2024-01-04 09:25")
    changed = bars.copy()
    future = changed.timestamp > target_time
    changed.loc[future, list(LEADERS) + ["close"]] *= 1.7
    after = build_features(changed, sp, vix)
    cols = [f"f{i}" for i in range(1, 9)]
    np.testing.assert_allclose(
        baseline.loc[baseline.timestamp == target_time, cols].to_numpy(),
        after.loc[after.timestamp == target_time, cols].to_numpy(),
        equal_nan=True,
    )
    truncated = build_features(bars.loc[bars.timestamp <= target_time], sp, vix)
    np.testing.assert_allclose(
        baseline.loc[baseline.timestamp == target_time, cols].to_numpy(),
        truncated.loc[truncated.timestamp == target_time, cols].to_numpy(),
        equal_nan=True,
    )


def test_sp_change_uses_strictly_previous_available_row():
    bars = _fixture_bars(days=3)
    sp = _daily([("2024-01-01", 100), ("2024-01-02", 110), ("2024-01-03", 99)])
    vix = _daily([("2023-12-01", 10), ("2023-12-02", 11)])
    got = build_features(bars, sp, vix)
    row = got.loc[got.day == pd.Timestamp("2024-01-03")].iloc[0]
    assert row.f7 * row.vol_scale == pytest.approx(0.1)


def test_volatility_scale_uses_prior_days_only_and_target_is_same_day():
    bars = _fixture_bars(days=4)
    sp = _daily([("2023-12-01", 100), ("2023-12-02", 101)])
    vix = _daily([("2023-12-01", 12), ("2023-12-02", 13)])
    feats = build_features(bars, sp, vix)
    day0 = bars.loc[bars.timestamp.dt.normalize() == pd.Timestamp("2024-01-02"), "close"]
    prior_returns = day0.div(day0.shift(5)).sub(1.0).dropna().to_numpy()
    scale = feats.loc[feats.day == pd.Timestamp("2024-01-03"), "vol_scale"].iloc[0]
    assert scale == pytest.approx(np.std(prior_returns, ddof=1))
    targeted = build_targets(feats, (5,))
    last_day = targeted.day.max()
    assert targeted.loc[targeted.day == last_day, "y5"].tail(5).isna().all()


def test_ridge_recovers_planted_weight():
    rng = np.random.default_rng(42)
    x = rng.normal(size=(5000, 3))
    planted = np.array([1.75, 0.0, 0.0])
    y = x @ planted + rng.normal(scale=0.001, size=len(x))
    fitted = ridge_fit(x, y, alpha=0.001)
    assert fitted[0] == pytest.approx(planted[0], abs=0.002)
    assert abs(fitted[1]) < 0.002


def test_cluster_bootstrap_ci_contains_planted_ic():
    rng = np.random.default_rng(7)
    days = np.repeat(np.arange(80), 30)
    latent = rng.normal(size=len(days))
    pred = latent + rng.normal(scale=0.5, size=len(days))
    target = latent + rng.normal(scale=0.5, size=len(days))
    ci = bootstrap_ic(pred, target, days, draws=1000, seed=20261130)
    planted = 6 / np.pi * np.arcsin(0.8 / 2)
    assert ci[0] < planted < ci[1]


def test_rs_25000_round_trip_charges_are_in_registered_range():
    amount = round_trip_charges(25_000)
    assert amount == pytest.approx(38.30, abs=0.15)
    assert 36 <= amount <= 40
    assert leg_charges(25_000, "sell") > leg_charges(25_000, "buy")


def test_trade_simulation_holds_for_horizon_without_overlapping_positions():
    timestamps = pd.date_range("2024-01-02 09:30", periods=16, freq="min")
    frame = pd.DataFrame(
        {
            "timestamp": timestamps,
            "day": timestamps.normalize(),
            "stock": "TEST",
            "close": np.linspace(100, 101.5, len(timestamps)),
        }
    )
    trades = trade_simulation(frame, np.ones(len(frame)), horizon=5, threshold=0.5)
    assert len(trades) >= 2
    assert trades.iloc[0].exit_time - trades.iloc[0].entry_time == pd.Timedelta(minutes=5)
    assert trades.iloc[1].entry_time > trades.iloc[0].exit_time


def test_fast_trade_simulation_equals_the_reference_on_random_data():
    rng = np.random.default_rng(7)
    rows = []
    for stock in ("AAA", "BBB"):
        price = 100.0
        for d in pd.bdate_range("2024-03-04", periods=6):
            for m in range(375):
                if rng.random() < 0.03:
                    continue
                price *= 1 + rng.normal(0, 0.0005)
                ts = pd.Timestamp(d) + pd.Timedelta(hours=9, minutes=15 + m)
                rows.append({"stock": stock, "timestamp": ts, "day": pd.Timestamp(d), "close": price})
    frame = pd.DataFrame(rows)
    pred = rng.normal(0, 1, len(frame))
    for horizon in (5, 15):
        for mult in (1.0, 2.0):
            a = trade_simulation(frame, pred, horizon, 1.5, mult)
            b = trade_simulation_reference(frame, pred, horizon, 1.5, mult)
            pd.testing.assert_frame_equal(a.reset_index(drop=True), b.reset_index(drop=True))
    signs = rng.choice(np.array([-1, 1]), len(frame))
    a = trade_simulation(frame, pred, 5, 1.5, 1.0, random_signs=signs)
    b = trade_simulation_reference(frame, pred, 5, 1.5, 1.0, random_signs=signs)
    pd.testing.assert_frame_equal(a.reset_index(drop=True), b.reset_index(drop=True))
    assert len(a) > 10
