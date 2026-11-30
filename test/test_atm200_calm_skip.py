"""Synthetic tests of the calm-day skip: the median window, the drop decision and the 30-close floor.

The unit tests feed hand-built VIX close series straight into trailing_median and calm_days. The
repo test builds one expiry (Thursday 2026-01-08, lot 65) with a flat 80-point spread at every
bar and 31 December VIX closes at 15.0, so the trailing median is 15.0 and a day's fate depends
only on the previous session's close: 12.0 is below (calm, removed), 17.0 is above (kept, and
under the frozen rule's 20 VIX gate so the day is traded at all).
"""

import io
import tarfile

import pandas as pd

from scripts.algo_backtest.atm200_calm_skip import (
    calm_days,
    run_calm_skip,
    split_calm,
    trailing_median,
)

EXPIRY = "2026-01-08"
DAYS = ("2026-01-05", "2026-01-06", "2026-01-07", "2026-01-08")
BAR_CLOCKS = ("10:15:00", "10:20:00", "15:00:00")


def test_median_uses_only_the_last_60_sessions_strictly_before_the_previous_one():
    # 62 sessions before the previous one: two huge closes that must fall outside the window,
    # then 1..60 inside it, then the previous session and the trade day with closes that must
    # not be counted either. Median of 1..60 is 30.5; any wider window gives 31.
    dates = pd.date_range("2025-09-01", periods=64, freq="D")
    closes = [9000.0, 9000.0] + [float(v) for v in range(1, 61)] + [8000.0, 7000.0]
    vix = pd.Series(closes, index=dates)
    assert trailing_median(vix, dates[62]) == 30.5


def test_a_previous_close_below_the_median_marks_only_that_day_calm():
    # 60 window sessions at 15.0, so the median is 15.0; the previous session closed at 12.0.
    dates = pd.date_range("2025-11-01", periods=62, freq="D")
    vix = pd.Series([15.0] * 60 + [12.0, 15.0], index=dates)
    sessions = list(vix.index)
    assert calm_days(vix, sessions) == {sessions[-1]}
    # The middle pairs sit exactly at the median and are kept: below means strictly below.


def test_a_previous_close_at_or_above_the_median_keeps_the_day():
    for prev_close in (15.0, 17.0):
        dates = pd.date_range("2025-11-01", periods=62, freq="D")
        vix = pd.Series([15.0] * 60 + [prev_close, 15.0], index=dates)
        assert calm_days(vix, list(vix.index)) == set()


def test_fewer_than_30_prior_closes_skip_nothing():
    # 29 closes before the previous session, whose own close is far below all of them.
    dates = pd.date_range("2025-11-01", periods=31, freq="D")
    vix = pd.Series([100.0] * 29 + [1.0, 100.0], index=dates)
    sessions = list(vix.index)
    assert trailing_median(vix, sessions[-2]) is None
    assert calm_days(vix, sessions) == set()


def test_split_calm_removes_only_the_calm_days_trades():
    dates = pd.date_range("2026-01-05", periods=3, freq="D")
    frame = pd.DataFrame({"date": dates, "net": [10.0, 20.0, 30.0]})
    kept, removed = split_calm(frame, {dates[1]})
    assert list(kept["date"]) == [dates[0], dates[2]]
    assert list(kept["net"]) == [10.0, 30.0]
    assert list(removed["date"]) == [dates[1]]
    assert list(removed["net"]) == [20.0]


def option_bars(constant):
    rows = []
    for day in DAYS:
        for clock in BAR_CLOCKS:
            rows.append(
                {
                    "timestamp": f"{day} {clock}",
                    **dict(zip(("open", "high", "low", "close"), (constant,) * 4, strict=False)),
                }
            )
    return pd.DataFrame(rows)[["timestamp", "open", "high", "low", "close"]]


def make_repo(root):
    repo = root / "data"
    (repo / "context" / "daily").mkdir(parents=True)
    (repo / "index").mkdir(parents=True)
    (repo / "bars5m").mkdir(parents=True)
    (repo / "MANIFEST.csv").write_text(f"expiry\n{EXPIRY}\n", encoding="utf-8")
    pd.DataFrame(
        {"timestamp": [f"{day} 10:15:00" for day in DAYS], "close": [25010.0] * len(DAYS)}
    ).to_csv(repo / "index" / "nifty_1m.csv", index=False)
    vix_rows = [f"2025-12-{day:02d} 10:00:00+00:00,15.0" for day in range(1, 32)]
    vix_rows += [
        "2026-01-05 10:00:00+00:00,12.0",  # below the 15.0 median: 2026-01-06 is calm
        "2026-01-06 10:00:00+00:00,17.0",  # above the median and under the 20 gate
        "2026-01-07 10:00:00+00:00,17.0",
    ]
    (repo / "context" / "daily" / "_INDIAVIX.csv").write_text(
        "timestamp,close\n" + "\n".join(vix_rows) + "\n", encoding="utf-8"
    )
    with tarfile.open(repo / "bars5m" / f"{EXPIRY}.tar.gz", "w:gz") as tar:
        for name, frame in (
            ("NIFTY_CE_25000.csv", option_bars(100.0)),
            ("NIFTY_CE_25200.csv", option_bars(20.0)),
        ):
            payload = frame.to_csv(index=False).encode("utf-8")
            info = tarfile.TarInfo(name)
            info.size = len(payload)
            tar.addfile(info, io.BytesIO(payload))
    return repo


def test_run_calm_skip_drops_the_below_median_day_and_keeps_the_above_median_day(tmp_path):
    repo = make_repo(tmp_path)
    frames = run_calm_skip(repo)
    jan5, jan6, jan7 = (pd.Timestamp(day) for day in DAYS[:3])  # 2026-01-08 is expiry day itself
    for _name, variant in frames.items():
        assert set(variant["gated"]["date"]) == {jan5, jan6, jan7}
        assert set(variant["calm_skip"]["date"]) == {jan5, jan7}
        assert set(variant["calm_skipped"]["date"]) == {jan6}
        assert variant["calm_skipped"]["vix_prev"].tolist() == [12.0]
    kept_rows = len(frames["base"]["calm_skip"])
    removed_rows = len(frames["base"]["calm_skipped"])
    assert kept_rows + removed_rows == len(frames["base"]["gated"])
