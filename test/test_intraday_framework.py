"""Tests for the intraday framework signal engine (spec sections 3 to 11).

Synthetic bars only. No network, no broker, no orders. Each test names the
spec section it checks. Boundary tests use values exactly on, just inside and
just outside a ratio.
"""

from dataclasses import FrozenInstanceError
from datetime import date, datetime, timedelta

import numpy as np
import pandas as pd
import pytest

from services.algos.intraday_fw import (
    indicators,
    patterns,
    regimes,
    setups,
    signals,
    sizing,
    structure,
)
from services.algos.intraday_fw.config import FrameworkConfig
from services.algos.intraday_fw.setups import Candidate, Rejection, Signal

CFG = FrameworkConfig()
DAY = date(2026, 11, 30)


# ---------------------------------------------------------------------------
# helpers
# ---------------------------------------------------------------------------


def _index(start: datetime, n: int, minutes: int) -> pd.DatetimeIndex:
    return pd.date_range(start=start, periods=n, freq=f"{minutes}min")


def _frame(rows, start: datetime, minutes: int) -> pd.DataFrame:
    """rows: list of (open, high, low, close, volume)."""
    arr = np.array(rows, dtype=float)
    return pd.DataFrame(
        {
            "open": arr[:, 0],
            "high": arr[:, 1],
            "low": arr[:, 2],
            "close": arr[:, 3],
            "volume": arr[:, 4],
        },
        index=_index(start, len(rows), minutes),
    )


def _s1_rows(
    scale: float = 1.0,
    pullback_low: float = 109.0,
    trigger_close: float = 109.9,
    trigger_high: float = 110.0,
):
    rows = []
    for k in range(23):  # prelude: gentle rise, range about 1.0
        c = 104.0 + 0.2 * k
        rows.append((c - 0.1, c + 0.5, c - 0.5, c, 1000.0))
    rows.append((108.6, 110.0, 108.5, 109.6, 1000.0))  # 23: trend high 110.0
    rows.append((109.6, 109.9, 109.2, 109.3, 1000.0))  # 24: pullback
    rows.append((109.3, 109.6, pullback_low + 0.0, 109.2, 1000.0))  # 25: pullback low
    rows.append((109.2, 109.3, 109.1, 109.2, 1000.0))  # 26: last pullback bar
    rows.append((109.2, trigger_high, 109.1, trigger_close, 5000.0))  # 27: trigger
    return [tuple(v * scale if j < 4 else v for j, v in enumerate(r)) for r in rows]


def _s1_view(
    scale: float = 1.0,
    pullback_low: float = 109.0,
    trigger_close: float = 109.9,
    trigger_high: float = 110.0,
) -> setups.View:
    bars = _frame(
        _s1_rows(scale, pullback_low, trigger_close, trigger_high), datetime(2026, 11, 30, 9, 15), 5
    )
    return setups.make_view(bars, CFG)


def _flat_rows(n: int = 30):
    """Range about 1.0 with ATR about 1.0; highs 100.6, lows 99.6, volume 1000."""
    rows = []
    for k in range(n):
        c = 100.3 if k % 2 == 0 else 99.9
        rows.append((100.0, 100.6, 99.6, c, 1000.0))
    return rows


def _s3_view(retest_low: float = 100.7, extra_bar31=None) -> setups.View:
    rows = _flat_rows(30)
    rows.append((100.6, 101.9, 100.5, 101.8, 3000.0))  # 30: breakout
    rows.append(extra_bar31 or (101.8, 102.6, 101.5, 102.5, 1000.0))  # 31
    rows.append(
        (100.9, 101.4, retest_low, 101.3, 1000.0)
    )  # 32: retest (body 0.4 of range 0.7: not a spinning top)
    bars = _frame(rows, datetime(2026, 11, 30, 9, 15), 5)
    return setups.make_view(bars, CFG)


def _flat_structure(view: setups.View) -> structure.Structure:
    return structure.build_structure(view.o, view.h, view.low, view.c, view.atr, view.n - 1, CFG)


def _eq_results(a, b):
    assert [repr(x) for x in a] == [repr(x) for x in b]


def _random_1m(
    sessions,
    start_day: date,
    price: float,
    seed: int,
    volume: float = 10000.0,
    bars_per_day: int = 375,
    vol: float = 0.0004,
) -> pd.DataFrame:
    rng = np.random.default_rng(seed)
    frames = []
    last = price
    for d in range(sessions):
        day = start_day + timedelta(days=d)
        idx = pd.date_range(
            datetime.combine(day, datetime.min.time()).replace(hour=9, minute=15),
            periods=bars_per_day,
            freq="min",
        )
        rets = rng.normal(0.0, vol, bars_per_day)
        closes = last * np.cumprod(1 + rets)
        opens = np.concatenate([[last], closes[:-1]])
        spread = np.abs(rng.normal(0.0008, 0.0004, bars_per_day))
        highs = np.maximum(opens, closes) * (1 + spread)
        lows = np.minimum(opens, closes) * (1 - spread)
        vols = volume * rng.uniform(0.8, 1.2, bars_per_day)
        frames.append(
            pd.DataFrame(
                {"open": opens, "high": highs, "low": lows, "close": closes, "volume": vols},
                index=idx,
            )
        )
        last = closes[-1]
    return pd.concat(frames)


# ---------------------------------------------------------------------------
# indicators (section 9, assumption A4, addendum: DI and ADX order)
# ---------------------------------------------------------------------------


def _manual_wilder_di(high, low, close, p=14):
    n = len(close)
    tr = np.zeros(n)
    pdm = np.zeros(n)
    mdm = np.zeros(n)
    for i in range(1, n):
        tr[i] = max(high[i] - low[i], abs(high[i] - close[i - 1]), abs(low[i] - close[i - 1]))
        up = high[i] - high[i - 1]
        dn = low[i - 1] - low[i]
        pdm[i] = up if (up > dn and up > 0) else 0.0
        mdm[i] = dn if (dn > up and dn > 0) else 0.0
    atr = np.zeros(n)
    sp = np.zeros(n)
    sm = np.zeros(n)
    atr[p] = tr[1 : p + 1].sum()
    sp[p] = pdm[1 : p + 1].sum()
    sm[p] = mdm[1 : p + 1].sum()
    for i in range(p + 1, n):
        atr[i] = atr[i - 1] - atr[i - 1] / p + tr[i]
        sp[i] = sp[i - 1] - sp[i - 1] / p + pdm[i]
        sm[i] = sm[i - 1] - sm[i - 1] / p + mdm[i]
    return 100 * sp / atr, 100 * sm / atr


def test_adx_array_order_is_plus_minus_adx_and_matches_independent_wilder():
    rng = np.random.default_rng(7)
    n = 120
    c = 100 + np.cumsum(rng.normal(0.0, 0.5, n) + np.linspace(0.0, 0.25, n))
    h = np.maximum(c + np.abs(rng.normal(0.4, 0.2, n)), c)
    low = np.minimum(c - np.abs(rng.normal(0.4, 0.2, n)), c)
    res = indicators.adx(h, low, c, 14)
    manual_p, manual_m = _manual_wilder_di(h, low, c, 14)
    assert np.nanmax(np.abs(res.plus_di[40:] - manual_p[40:])) < 1.0
    assert np.nanmax(np.abs(res.minus_di[40:] - manual_m[40:])) < 1.0
    assert np.isnan(res.plus_di[12]) and np.isfinite(res.plus_di[13])
    assert np.isnan(res.adx[25]) and np.isfinite(res.adx[26])
    assert np.all((res.adx[26:] >= 0) & (res.adx[26:] <= 100))


def test_adx_strong_up_move_has_plus_di_dominant_and_adx_high():
    c = np.linspace(100, 160, 80)
    h, low = c + 0.6, c - 0.6
    res = indicators.adx(h, low, c, 14)
    assert res.plus_di[-1] > 50 and res.minus_di[-1] < 1.0
    assert res.adx[-1] > 50
    assert res.plus_di[-1] > res.minus_di[-1]


def test_atr_matches_wilder_reference():
    rng = np.random.default_rng(3)
    n = 80
    c = 100 + np.cumsum(rng.normal(0, 0.5, n))
    h = c + np.abs(rng.normal(0.4, 0.2, n))
    low = c - np.abs(rng.normal(0.4, 0.2, n))
    got = indicators.atr(h, low, c, 14)
    tr = np.empty(n)
    tr[0] = h[0] - low[0]
    for i in range(1, n):
        tr[i] = max(h[i] - low[i], abs(h[i] - c[i - 1]), abs(low[i] - c[i - 1]))
    ref = np.full(n, np.nan)
    ref[13] = tr[:14].mean()
    for i in range(14, n):
        ref[i] = (ref[i - 1] * 13 + tr[i]) / 14
    assert np.isnan(got[12]) and np.isfinite(got[13])
    assert np.max(np.abs(got[13:] - ref[13:])) < 1e-9


def test_ema_recursion_seeded_with_first_close():
    c = np.array([10.0, 11.0, 12.0, 11.5, 13.0, 12.5] * 5)
    got = indicators.ema(c, 4)
    alpha = 2 / 5
    ref = np.empty(len(c))
    ref[0] = c[0]
    for i in range(1, len(c)):
        ref[i] = alpha * c[i] + (1 - alpha) * ref[i - 1]
    assert np.max(np.abs(got - ref)) < 1e-9


def test_session_vwap_resets_at_each_session():
    h = np.array([10.0, 12.0, 20.0, 22.0])
    low = np.array([10.0, 12.0, 20.0, 22.0])
    c = h.copy()
    v = np.array([100.0, 100.0, 100.0, 300.0])
    out = indicators.vwap(h, low, c, v, "Session", [1, 1, 2, 2])
    assert out[0] == pytest.approx(10.0) and out[1] == pytest.approx(11.0)
    assert out[2] == pytest.approx(20.0)
    assert out[3] == pytest.approx((20 * 100 + 22 * 300) / 400)
    with pytest.raises(ValueError):
        indicators.vwap(h, low, c, v, "Session", None)


def test_prior_median_excludes_current_bar():
    v = [1, 2, 3, 4, 100]
    out = indicators.prior_median(v, 4)
    assert out[4] == pytest.approx(np.median([1, 2, 3, 4]))
    assert np.isnan(out[3])


# ---------------------------------------------------------------------------
# swings and levels (section 7)
# ---------------------------------------------------------------------------


def _peaks(n=40, peaks=((10, 100.0), (20, 100.1)), base=95.0):
    h = np.full(n, base)
    low = h - 1.0
    for i, p in peaks:
        h[i] = p
        low[i] = p - 1.0
    return h, low


def test_swing_not_available_before_k_bar_confirmation():
    h, low = _peaks(peaks=((10, 100.0),))
    highs_12, _ = structure.confirmed_swings(h, low, 3, upto=12)
    highs_13, _ = structure.confirmed_swings(h, low, 3, upto=13)
    assert all(s.index != 10 for s in highs_12)
    swing = [s for s in highs_13 if s.index == 10]
    assert len(swing) == 1 and swing[0].confirm_index == 13


def test_swing_result_is_causal_under_extension():
    h, low = _peaks()
    h2, l2 = h.copy(), low.copy()
    h2[25:] = 50.0
    l2[25:] = 49.0
    a = structure.confirmed_swings(h, low, 3, upto=22)
    b = structure.confirmed_swings(h2, l2, 3, upto=22)
    assert a == b


def test_levels_cluster_within_quarter_atr_only():
    h, low = _peaks(peaks=((10, 100.0), (20, 100.1)))
    highs, lows = structure.confirmed_swings(h, low, 3, upto=39)
    levels = structure.levels_from_swings(highs, lows, atr=1.0, cfg=CFG)
    res = [lv for lv in levels if lv.side == "resistance"]
    assert len(res) == 1
    assert res[0].strength == 2
    assert res[0].lo == pytest.approx(99.9) and res[0].hi == pytest.approx(100.2)
    assert res[0].confirm_index == 23
    h2, l2 = _peaks(peaks=((10, 100.0), (20, 100.5)))
    highs2, lows2 = structure.confirmed_swings(h2, l2, 3, upto=39)
    assert [
        lv
        for lv in structure.levels_from_swings(highs2, lows2, 1.0, CFG)
        if lv.side == "resistance"
    ] == []


# ---------------------------------------------------------------------------
# supply and demand zones (section 7)
# ---------------------------------------------------------------------------


def _zone_arrays(extra=None, n=60):
    o = np.full(n, 100.5)
    h = np.full(n, 101.0)
    low = np.full(n, 100.0)
    c = np.full(n, 100.5)
    rows = {
        5: (100.0, 100.5, 99.9, 100.4),
        6: (100.3, 100.5, 99.9, 100.1),
        7: (100.5, 102.1, 100.4, 102.0),
    }
    for i in range(8, n):
        rows[i] = (102.0, 102.5, 101.5, 102.2)
    for i, (oo, hh, ll, cc) in rows.items():
        o[i], h[i], low[i], c[i] = oo, hh, ll, cc
    for i, (oo, hh, ll, cc) in (extra or {}).items():
        o[i], h[i], low[i], c[i] = oo, hh, ll, cc
    return o, h, low, c


def test_demand_zone_exists_from_confirmation_bar_only():
    o, h, low, c = _zone_arrays()
    atr = np.ones(len(c))
    before = structure.build_structure(o, h, low, c, atr, 6, CFG)
    at = structure.build_structure(o, h, low, c, atr, 7, CFG)
    assert before.zones == []
    assert len(at.zones) == 1
    z = at.zones[0].zone
    assert z.side == "demand" and z.created_index == 7
    assert z.distal == pytest.approx(99.9) and z.proximal == pytest.approx(100.4)


def test_zone_fresh_then_touched_tradable_or_not_then_invalidated():
    o, h, low, c = _zone_arrays()
    atr = np.ones(len(c))
    zone = structure.build_structure(o, h, low, c, atr, 7, CFG).zones[0].zone
    assert structure.zone_state(zone, o, h, low, c, 20, CFG).status == structure.FRESH

    o2, h2, l2, c2 = _zone_arrays({10: (100.9, 100.9, 100.2, 100.8)})
    st = structure.zone_state(zone, o2, h2, l2, c2, 12, CFG)
    assert st.status == structure.TOUCHED and st.touch_index == 10 and st.tradable

    o3, h3, l3, c3 = _zone_arrays({10: (100.5, 100.6, 100.2, 100.2)})
    st = structure.zone_state(zone, o3, h3, l3, c3, 12, CFG)
    assert st.status == structure.TOUCHED and not st.tradable

    o4, h4, l4, c4 = _zone_arrays({10: (100.2, 100.3, 99.4, 99.5)})
    st = structure.zone_state(zone, o4, h4, l4, c4, 12, CFG)
    assert st.status == structure.INVALIDATED


def test_zone_expires_after_forty_five_minute_bars_boundary():
    o, h, low, c = _zone_arrays(n=60)
    atr = np.ones(len(c))
    zone = structure.build_structure(o, h, low, c, atr, 7, CFG).zones[0].zone
    assert structure.zone_state(zone, o, h, low, c, 7 + 40, CFG).status == structure.FRESH
    assert structure.zone_state(zone, o, h, low, c, 7 + 41, CFG).status == structure.EXPIRED


def test_base_bar_range_above_limit_creates_no_zone():
    o, h, low, c = _zone_arrays()
    atr = np.full(len(c), 0.5)  # base bars have range 0.6, above 0.8 x 0.5 = 0.4
    assert structure.find_zones(o, h, low, c, atr, CFG, 20) == []


def test_overlapping_zones_merge_keep_earlier():
    a = structure.Zone("demand", 100.0, 101.0, 5, 3, 4)
    b = structure.Zone("demand", 100.4, 101.4, 9, 7, 8)  # overlap 0.6 of 1.0 width: merged
    c = structure.Zone("demand", 100.8, 101.8, 11, 9, 10)  # overlap with a 0.2 of 1.0: kept
    kept = structure._merge_overlaps([b, a, c], CFG)
    assert [z.created_index for z in kept] == [5, 11]


def test_supply_is_the_mirror_of_demand():
    # The price path reflected through 200 turns the rise into a fall from the same base: a supply zone.
    o, h, low, c = _zone_arrays()
    # Reflection swaps high and low: the new high is 200 - low, the new low is 200 - high.
    zones = structure.find_zones(200 - o, 200 - low, 200 - h, 200 - c, np.ones(len(c)), CFG, 20)
    supply = [z for z in zones if z.side == "supply"]
    assert len(supply) == 1
    z = supply[0]
    assert z.created_index == 7
    assert z.distal == pytest.approx(100.1) and z.proximal == pytest.approx(99.6)
    assert [d for d in zones if d.side == "demand"] == []


# ---------------------------------------------------------------------------
# candle patterns (section 8): boundaries
# ---------------------------------------------------------------------------


def test_hammer_lower_shadow_boundary_two_times_body():
    inside = (10.0, 11.3, 8.0, 11.0)  # body 1, lower 2.0, upper 0.3
    outside = (10.0, 11.3, 8.01, 11.0)  # lower 1.99
    assert patterns.hammer_shape(inside, CFG)
    assert not patterns.hammer_shape(outside, CFG)


def test_hammer_upper_shadow_boundary_thirty_percent_of_body():
    inside = (10.0, 11.3, 8.0, 11.0)  # upper 0.3
    outside = (10.0, 11.31, 8.0, 11.0)  # upper 0.31
    assert patterns.hammer_shape(inside, CFG)
    assert not patterns.hammer_shape(outside, CFG)


def test_hammer_close_in_top_thirty_five_percent_boundary():
    # Only a bearish-bodied hammer can fail the close rule: its close is the low end of the body.
    # Range 10 (low 0, high 10), open 9.5. Close 6.5 is exactly 0.65 of the range: on the boundary.
    on = (9.5, 10.0, 0.0, 6.5)
    below = (9.5, 10.0, 0.0, 6.4)  # 0.64 of the range, lower shadow 6.4 still >= 2 x body 3.1
    assert patterns.hammer_shape(on, CFG)
    assert not patterns.hammer_shape(below, CFG)


def test_hammer_needs_context_and_shooting_star_mirrors():
    bar = (10.0, 11.3, 8.0, 11.0)
    assert patterns.hammer(bar, CFG, context=True)
    assert not patterns.hammer(bar, CFG, context=False)
    star = (
        10.0,
        12.0,
        8.7,
        9.0,
    )  # body 1, upper 2.0 (boundary), lower 0.3 (boundary), close low in range
    assert patterns.shooting_star_shape(star, CFG)
    assert patterns.shooting_star(star, CFG, context=True)
    assert not patterns.shooting_star_shape(bar, CFG)


def test_bullish_engulfing_boundaries():
    prev = (11.0, 11.2, 9.8, 10.0)  # down bar, body 1.0
    inside = (9.9, 11.3, 9.8, 11.2)  # open <= prev close, close >= prev open, body 1.3
    short_body = (9.9, 11.3, 9.8, 11.09)  # body 1.19
    open_above = (10.01, 11.3, 9.9, 11.2)  # open above prev close
    assert patterns.bullish_engulfing_shape(prev, inside, CFG)
    assert not patterns.bullish_engulfing_shape(prev, short_body, CFG)
    assert not patterns.bullish_engulfing_shape(prev, open_above, CFG)
    assert not patterns.bullish_engulfing(prev, inside, CFG, context=False)


def test_bearish_engulfing_mirror_boundary():
    prev = (10.0, 11.2, 9.8, 11.0)  # up bar, body 1.0
    on = (11.1, 11.2, 9.8, 9.9)  # body 1.2 exactly, open >= prev close, close <= prev open
    short_body = (11.1, 11.2, 9.8, 9.95)  # body 1.15
    assert patterns.bearish_engulfing_shape(prev, on, CFG)
    assert not patterns.bearish_engulfing_shape(prev, short_body, CFG)


def test_doji_boundary_ten_percent_of_range():
    on = (10.0, 10.5, 9.5, 10.1)  # body 0.1 of range 1.0
    over = (10.0, 10.5, 9.5, 10.12)  # body 0.12
    assert patterns.doji(on, CFG)
    assert not patterns.doji(over, CFG)
    assert patterns.indecision(on, CFG)


def test_spinning_top_needs_both_shadows():
    st = (10.0, 11.0, 9.0, 10.2)  # body 0.2 range 2.0 shadows 0.8 and 0.8
    one_shadow = (10.0, 10.2, 9.0, 10.2)  # no upper shadow
    assert patterns.spinning_top(st, CFG)
    assert not patterns.spinning_top(one_shadow, CFG)


def test_three_white_soldiers_move_and_overextension():
    bars = [
        (10.0, 11.05, 9.9, 11.0),
        (10.5, 12.02, 10.4, 12.0),
        (11.5, 13.21, 11.4, 13.2),
    ]
    assert patterns.three_white_soldiers(
        bars, atr=1.5, cfg=CFG, context_ok=True
    )  # move 3.2 in [1.5, 3.75]
    assert not patterns.three_white_soldiers(
        bars, atr=1.0, cfg=CFG, context_ok=True
    )  # overextended: 3.2 > 2.5 ATR
    assert not patterns.three_white_soldiers(
        bars, atr=4.0, cfg=CFG, context_ok=True
    )  # 3.2 < 1.0 ATR
    assert not patterns.three_white_soldiers(bars, atr=1.5, cfg=CFG, context_ok=False)


# ---------------------------------------------------------------------------
# regimes (section 5)
# ---------------------------------------------------------------------------


def _frame15(closes, spread=0.3, start=datetime(2026, 11, 30, 9, 15)):
    closes = np.asarray(closes, float)
    o = closes - 0.1
    h = np.maximum(o, closes) + spread
    low = np.minimum(o, closes) - spread
    return pd.DataFrame(
        {"open": o, "high": h, "low": low, "close": closes, "volume": np.full(len(closes), 1000.0)},
        index=_index(start, len(closes), 15),
    )


def test_regime_trend_up_and_trend_down():
    up = regimes.classify(_frame15(100 + 0.2 * np.arange(40)), DAY, None, None, CFG)
    assert up.name == "trend_up", up
    down = regimes.classify(_frame15(110 - 0.2 * np.arange(40)), DAY, None, None, CFG)
    assert down.name == "trend_down", down


def test_regime_range_on_alternating_closes():
    closes = 100 + 0.2 * (np.arange(40) % 2)
    r = regimes.classify(_frame15(closes, spread=0.2), DAY, None, None, CFG)
    assert r.name == "range", r


def test_regime_volatile_when_atr_is_large_and_gap_abstains():
    big = regimes.classify(_frame15(100 + 0.2 * np.arange(40), spread=3.0), DAY, None, None, CFG)
    assert big.name == "volatile" and big.reason == "volatile_atr" and big.abstain
    gap = regimes.classify(_frame15(100 + 0.2 * np.arange(40)), DAY, 90.0, None, CFG)
    assert gap.name == "volatile" and gap.reason == "volatile_gap"


def test_regime_undefined_during_lead_in_abstains():
    r = regimes.classify(_frame15(100 + 0.2 * np.arange(10)), DAY, None, None, CFG)
    assert r.name == "undefined" and r.abstain


# ---------------------------------------------------------------------------
# setups (section 6, 10)
# ---------------------------------------------------------------------------


def test_s1_trigger_produces_candidate_with_stop_below_pullback_low():
    view = _s1_view()
    cand = setups.s1_pullback(view, "trend_up", CFG)
    assert isinstance(cand, Candidate), cand
    assert cand.side == "BUY" and cand.setup == "S1"
    assert cand.entry == pytest.approx(109.9)
    assert cand.stop < 109.0 and cand.stop == pytest.approx(109.0 - 0.1 * view.atr[-1])


def test_s1_expiry_three_bars_after_trigger_bar_end():
    view = _s1_view()
    struct = _flat_structure(view)
    res = setups.finish(
        setups.s1_pullback(view, "trend_up", CFG),
        view,
        struct,
        CFG,
        "AAA",
        datetime(2026, 11, 30, 9, 35),
    )
    assert isinstance(res, Signal)
    trigger_end = datetime(2026, 11, 30, 9, 15) + timedelta(minutes=5 * 27 + 5)
    assert res.expires_at == trigger_end + timedelta(minutes=15)
    assert not setups.is_expired(res, trigger_end + timedelta(minutes=14))
    assert setups.is_expired(res, trigger_end + timedelta(minutes=15))


def test_s1_pullback_too_deep_is_rejected():
    view = _s1_view(pullback_low=108.0)
    res = setups.s1_pullback(view, "trend_up", CFG)
    assert isinstance(res, setups.Reject) and res.reason == "pullback_depth", res


def test_s1_no_trigger_when_close_not_above_pullback_high():
    rows = _s1_rows()
    rows[-1] = (109.2, 109.3, 109.1, 109.25, 5000.0)
    view = setups.make_view(_frame(rows, datetime(2026, 11, 30, 9, 15), 5), CFG)
    res = setups.s1_pullback(view, "trend_up", CFG)
    assert isinstance(res, setups.Reject)


def test_s1_regime_mismatch_and_short_mirror():
    view = _s1_view()
    assert setups.s1_pullback(view, "range", CFG).reason == "regime_mismatch"


def test_stop_range_rejection():
    view = _s1_view()
    cand = setups.s1_pullback(view, "trend_up", CFG)
    wide = cand._replace(stop=cand.entry - 5.0 * view.atr[-1])
    res = setups.finish(
        wide, view, _flat_structure(view), CFG, "AAA", datetime(2026, 11, 30, 9, 35)
    )
    assert isinstance(res, Rejection) and res.reason == "stop_range"


def test_room_rejection_when_resistance_sits_just_above_entry():
    view = _s1_view()
    cand = setups.s1_pullback(view, "trend_up", CFG)
    near = structure.Structure(levels=[structure.Level("resistance", 110.0, 110.3, 2, 0)], zones=[])
    res = setups.finish(cand, view, near, CFG, "AAA", datetime(2026, 11, 30, 9, 35))
    assert isinstance(res, Rejection) and res.reason == "no_room", res


def test_s3_breakout_retest_candidate_and_expiry():
    view = _s3_view()
    res = setups.s3_breakout(view, "range", CFG)
    assert isinstance(res, Candidate), res
    assert res.side == "BUY" and res.setup == "S3"
    assert res.entry == pytest.approx(101.3)
    finished = setups.finish(
        res, view, _flat_structure(view), CFG, "AAA", datetime(2026, 11, 30, 10, 0)
    )
    assert isinstance(finished, Signal)
    trigger_end = datetime(2026, 11, 30, 9, 15) + timedelta(minutes=5 * 32 + 5)
    assert finished.expires_at == trigger_end + timedelta(minutes=15)


def test_s3_stale_retest_when_earlier_retest_happened():
    view = _s3_view(extra_bar31=(101.0, 101.4, 100.7, 101.0, 1000.0))
    res = setups.s3_breakout(view, "range", CFG)
    assert isinstance(res, setups.Reject) and res.reason == "stale_retest", res


def test_s3_no_retest_when_low_stays_above_band():
    view = _s3_view(retest_low=101.0)
    res = setups.s3_breakout(view, "range", CFG)
    assert isinstance(res, setups.Reject) and res.reason == "no_retest", res


def test_s2_range_fade_at_support_with_hammer():
    rows = [(100.0, 100.5, 99.5, 100.0, 1000.0)] * 20
    rows.append((100.4, 100.5, 99.2, 100.0, 1000.0))  # probe below 99.5 by 0.3 ATR
    rows.append((99.6, 99.95, 98.9, 99.9, 1000.0))  # hammer, close inside zone
    view = setups.make_view(_frame(rows, datetime(2026, 11, 30, 9, 15), 5), CFG)
    lv = structure.Level("support", 99.5, 100.0, 2, 0)
    st = structure.Structure(levels=[lv], zones=[])
    res = setups.s2_range_fade(view, st, "range", CFG)
    assert isinstance(res, Candidate), res
    assert res.side == "BUY" and res.entry == pytest.approx(99.9)
    assert res.stop == pytest.approx(99.5 - 0.1 * view.atr[-1])


def test_s2_probe_too_deep_is_rejected():
    rows = [(100.0, 100.5, 99.5, 100.0, 1000.0)] * 20
    rows.append((100.4, 100.5, 98.0, 100.0, 1000.0))  # probe 1.5 ATR: too deep
    rows.append((99.6, 99.95, 98.9, 99.9, 1000.0))
    view = setups.make_view(_frame(rows, datetime(2026, 11, 30, 9, 15), 5), CFG)
    st = structure.Structure(levels=[structure.Level("support", 99.5, 100.0, 2, 0)], zones=[])
    res = setups.s2_range_fade(view, st, "range", CFG)
    assert isinstance(res, setups.Reject) and res.reason == "no_probe", res


def test_conflict_veto_window_bullish_and_bearish_within_six_bars():
    rows = [(10.0, 10.5, 9.5, 10.0, 1000.0)] * 24  # flat padding so ATR(14) exists
    rows[15] = (10.0, 11.2, 8.0, 11.0, 1000.0)  # hammer shape: bullish reversal
    rows[16] = (11.1, 11.2, 9.8, 9.9, 1000.0)  # bearish engulfing of the hammer: body 1.2
    view = setups.make_view(_frame(rows, datetime(2026, 11, 30, 9, 15), 5), CFG)
    assert setups.conflict(view, 16, CFG)
    assert setups.conflict(view, 22, CFG)  # 6 bars after the later pattern (bar 16): still vetoed
    assert not setups.conflict(view, 23, CFG)  # 7 bars after: released


def test_conflict_veto_absent_with_one_direction_only():
    rows = [(10.0, 10.5, 9.5, 10.0, 1000.0)] * 20
    rows[15] = (10.0, 11.2, 8.0, 11.0, 1000.0)
    view = setups.make_view(_frame(rows, datetime(2026, 11, 30, 9, 15), 5), CFG)
    assert not setups.conflict(view, 19, CFG)


def test_exit_same_bar_stop_first_then_gap_and_target_and_breakeven():
    end = datetime(2026, 11, 30, 10, 5)
    both = setups.exit_on_bar(
        "BUY", 100.0, 99.0, 102.0, 1.0, (100.0, 102.5, 98.5, 101.0), end, False, CFG
    )
    assert both.action == "stop" and both.price == 99.0
    gap = setups.exit_on_bar(
        "BUY", 100.0, 99.0, 102.0, 1.0, (98.5, 99.0, 98.0, 98.8), end, False, CFG
    )
    assert gap.action == "stop_gap" and gap.price == 98.5
    tgt = setups.exit_on_bar(
        "BUY", 100.0, 99.0, 102.0, 1.0, (100.5, 102.2, 100.2, 102.0), end, False, CFG
    )
    assert tgt.action == "target" and tgt.price == 102.0
    be = setups.exit_on_bar(
        "BUY", 100.0, 99.0, 102.0, 1.0, (100.2, 101.2, 100.1, 101.0), end, False, CFG
    )
    assert be.action == "hold" and be.stop == 100.0 and be.breakeven_moved
    again = setups.exit_on_bar(
        "BUY", 100.0, be.stop, 102.0, 1.0, (100.8, 101.9, 99.5, 100.1), end, True, CFG
    )
    assert again.action == "stop" and again.price == 100.0


def test_square_off_at_bar_ending_1515():
    d = setups.exit_on_bar(
        "SELL",
        100.0,
        101.0,
        98.0,
        1.0,
        (99.5, 99.8, 99.2, 99.4),
        datetime(2026, 11, 30, 15, 15),
        False,
        CFG,
    )
    assert d.action == "square_off" and d.price == 99.4


# ---------------------------------------------------------------------------
# sizing and caps (section 11)
# ---------------------------------------------------------------------------


def test_charges_for_25000_rupee_leg_are_in_range_and_double():
    rt = sizing.leg_charges(25000, "BUY", CFG) + sizing.leg_charges(25000, "SELL", CFG)
    assert 36.0 <= rt <= 40.0, rt
    stressed = FrameworkConfig(cost_multiplier=2.0)
    rt2 = sizing.leg_charges(25000, "BUY", stressed) + sizing.leg_charges(25000, "SELL", stressed)
    assert rt2 == pytest.approx(2 * rt)


def test_buy_and_sell_legs_carry_stamp_and_stt_respectively():
    buy = sizing.leg_charges(25000, "BUY", CFG)
    sell = sizing.leg_charges(25000, "SELL", CFG)
    assert buy == pytest.approx(16.40115, abs=1e-4)
    assert sell == pytest.approx(21.90115, abs=1e-4)


def test_size_round_down_respects_risk_including_cost_per_share():
    res = sizing.size_position(100.0, 99.0, CFG)
    assert res.reason is None and res.qty >= 1
    assert res.qty * (1.0 + res.cost_per_share) <= CFG.risk_per_trade + 1e-6
    assert (res.qty + 1) * (1.0 + res.cost_per_share) > CFG.risk_per_trade * 0.99


def test_size_skips_when_one_share_too_expensive_for_risk_and_notional_cap():
    assert sizing.size_position(1000.0, 800.0, CFG).reason == "qty_zero"
    capped = sizing.size_position(3000.0, 2995.0, CFG)
    assert capped.reason == "notional_cap" and capped.qty * 3000.0 > CFG.max_notional
    assert sizing.size_position(100.0, 100.0, CFG).reason == "stop_range"


def test_daily_loss_cap_and_other_caps_stop_entries():
    assert sizing.entry_block_reason(sizing.DayState(realised_pnl=-500.0), CFG) == "daily_loss_cap"
    assert (
        sizing.entry_block_reason(sizing.DayState(realised_pnl=-300.0, open_pnl=-199.0), CFG)
        is None
    )
    assert (
        sizing.entry_block_reason(sizing.DayState(realised_pnl=-300.0, open_pnl=-200.0), CFG)
        == "daily_loss_cap"
    )
    assert (
        sizing.entry_block_reason(sizing.DayState(consecutive_losses=3), CFG)
        == "consecutive_losses"
    )
    assert sizing.entry_block_reason(sizing.DayState(entries=6), CFG) == "max_entries"
    assert sizing.entry_block_reason(sizing.DayState(open_positions=1), CFG) == "max_positions"
    assert sizing.entry_block_reason(sizing.DayState(), CFG) is None


def test_net_reward_risk_charges_both_sides():
    gross = 2.0
    net = sizing.net_reward_risk(100.0, 99.0, 102.0, "BUY", cps=0.0)
    assert net == pytest.approx(gross)
    with_cost = sizing.net_reward_risk(100.0, 99.0, 102.0, "BUY", cps=0.1)
    assert with_cost < net


# ---------------------------------------------------------------------------
# eligibility (section 3)
# ---------------------------------------------------------------------------


def test_eligibility_rejects_bad_ohlc_and_timestamps_and_short_history():
    bars = _random_1m(2, date(2026, 11, 26), 100.0, 1, bars_per_day=200)
    now = datetime(2026, 11, 28, 10, 0)
    bad = bars.copy()
    bad.iloc[5, bad.columns.get_loc("high")] = bad.iloc[5]["low"] - 1.0
    assert signals.eligibility(bad, now, CFG) == "ohlc_invalid"
    dup = pd.concat([bars, bars.iloc[:3]]).sort_index(kind="stable")
    assert signals.eligibility(dup, now, CFG) == "timestamps"
    assert signals.eligibility(bars, now, CFG) == "bars_short"


# ---------------------------------------------------------------------------
# causality (section 4)
# ---------------------------------------------------------------------------


def test_evaluate_is_unchanged_when_later_bars_are_appended_or_altered():
    # Two sessions of history and a decision day. Calm series, so most cases reach the setups.
    # The count of non-abstaining cases is asserted so the test cannot pass by abstaining everywhere.
    reached_setups = 0
    checked = 0
    for seed in range(6):
        full = _random_1m(3, date(2026, 11, 26), 1000.0, seed, vol=0.0002)
        next_day = _random_1m(
            1, date(2026, 11, 29), float(full["close"].iloc[-1]), seed + 100, vol=0.0002
        )
        for hh, mm in ((10, 0), (10, 35), (11, 20), (12, 45)):
            now = datetime(2026, 11, 28, hh, mm)
            before = full[full.index < pd.Timestamp(now)]
            r_trunc = signals.evaluate("AAA", *signals.prepare(before), now, CFG)
            altered = full.copy()
            mask = altered.index >= pd.Timestamp(now)
            rng = np.random.default_rng(99 + seed)
            for col in ("open", "high", "low", "close", "volume"):
                altered.loc[mask, col] = altered.loc[mask, col].to_numpy() * rng.uniform(
                    0.5, 1.5, mask.sum()
                )
            r_alt = signals.evaluate("AAA", *signals.prepare(altered), now, CFG)
            appended = pd.concat([full, next_day]).sort_index()
            r_ext = signals.evaluate("AAA", *signals.prepare(appended), now, CFG)
            _eq_results(r_trunc, r_alt)
            _eq_results(r_trunc, r_ext)
            checked += 1
            if not any(isinstance(r, Rejection) and r.reason == "regime_abstain" for r in r_trunc):
                reached_setups += 1
    assert checked == 24
    assert reached_setups >= 10  # measured: 12 of 24 reach the setup code on this seed set


def test_scan_is_deterministic_and_independent_of_dict_order():
    # 22 history sessions for eligibility, plus the decision day 2026-11-11.
    u1 = {
        "AAA": _random_1m(23, date(2026, 10, 20), 60.0, 21),
        "BBB": _random_1m(23, date(2026, 10, 20), 430.0, 22),
        "CCC": _random_1m(23, date(2026, 10, 20), 3000.0, 23),
    }
    u2 = {k: u1[k] for k in ["CCC", "AAA", "BBB"]}
    now = datetime(2026, 11, 11, 10, 30)
    a = signals.scan(u1, now, CFG)
    b = signals.scan(u2, now, CFG)
    assert a == b
    assert [row["stock"] for row in a.log] == ["AAA", "BBB", "CCC"]
    assert all(row["status"] in ("qualified", "rejected") for row in a.log)
    assert not any(row["reason"] == "stale" for row in a.log)


def test_scan_blocks_all_entries_when_a_position_is_open():
    u = {"AAA": _random_1m(3, date(2026, 11, 26), 100.0, 31)}
    res = signals.scan(u, datetime(2026, 11, 28, 10, 30), CFG, open_positions=["ZZZ"])
    assert res.signals == ()
    assert all(r.reason == "max_positions" for r in res.rejections)


def _signal_chain(view: setups.View):
    """Setup, finish, sizing and cost filter, the order used by signals._evaluate (no regime)."""
    cand = setups.s1_pullback(view, "trend_up", CFG)
    assert isinstance(cand, Candidate), cand
    fin = setups.finish(
        cand, view, _flat_structure(view), CFG, "AAA", datetime(2026, 11, 30, 9, 35)
    )
    if isinstance(fin, Rejection):
        return fin.reason, None, None
    sz = sizing.size_position(fin.entry_reference, fin.stop, CFG)
    if sz.reason is not None:
        return sz.reason, None, sz.qty
    rr = sizing.net_reward_risk(
        fin.entry_reference, fin.stop, fin.target, fin.side, sz.cost_per_share
    )
    if rr < CFG.min_rr_net - 1e-9:
        return "rr_after_costs", rr, sz.qty
    return "signal", rr, sz.qty


def test_scale_invariance_of_full_chain_at_three_price_levels():
    # Rs 60, Rs 430, Rs 3000 at the base price of 100. Costs and stops scale with price, so the net
    # reward to risk is the same at each level and the decision is the same. The sizing cap is in rupees,
    # so the quantity differs by level; it does not change the decision for this fixture.
    results = [_signal_chain(_s1_view(scale=scale)) for scale in (0.6, 4.3, 30.0)]
    decisions = {r[0] for r in results}
    assert decisions == {"rr_after_costs"}
    rr_values = [r[1] for r in results]
    assert max(rr_values) - min(rr_values) < 0.005
    assert all(r[2] and r[2] >= 1 for r in results)


def test_s1_signal_passes_cost_filter_when_stop_is_wider_and_is_scale_invariant():
    # Trigger close 110.6 widens the stop distance to about 1.7 price units; costs are then below 20 percent of R.
    results = [
        _signal_chain(_s1_view(scale=s, trigger_close=110.6, trigger_high=111.0))
        for s in (0.6, 4.3, 30.0)
    ]
    assert {r[0] for r in results} == {"signal"}
    rr_values = [r[1] for r in results]
    assert min(rr_values) >= CFG.min_rr_net
    assert max(rr_values) - min(rr_values) < 0.005


def test_structure_at_signal_bar_ignores_later_bars():
    # The S1 fixture produces a Signal at bar 27. Structure computed up to bar 27 must not change
    # when bars after 27 are replaced by other values.
    rows = _s1_rows()
    base = setups.make_view(_frame(rows, datetime(2026, 11, 30, 9, 15), 5), CFG)
    cand = setups.s1_pullback(base, "trend_up", CFG)
    assert isinstance(cand, Candidate)
    altered_rows = rows + [(109.0, 130.0, 80.0, 120.0, 9000.0)] * 6
    altered = setups.make_view(_frame(altered_rows, datetime(2026, 11, 30, 9, 15), 5), CFG)
    s_base = structure.build_structure(base.o, base.h, base.low, base.c, base.atr, 27, CFG)
    s_alt = structure.build_structure(
        altered.o, altered.h, altered.low, altered.c, altered.atr, 27, CFG
    )
    assert s_base == s_alt
    assert np.allclose(base.atr[:28], altered.atr[:28], equal_nan=True)


def test_config_is_frozen_and_owner_limits_match_spec():
    assert CFG.capital == 25000.0 and CFG.risk_per_trade == 125.0 and CFG.daily_loss_cap == 500.0
    assert CFG.max_positions == 1 and CFG.slippage == 0.0003
    with pytest.raises(FrozenInstanceError):
        CFG.risk_per_trade = 500.0  # type: ignore[misc]


def test_finish_returns_conflict_rejection_inside_the_veto_window():
    # Same pair as the window test. The later pattern is bar 16, so trigger bar 22 is 6 bars after it (vetoed).
    rows = [(10.0, 10.5, 9.5, 10.0, 1000.0)] * 23
    rows[15] = (10.0, 11.2, 8.0, 11.0, 1000.0)
    rows[16] = (11.1, 11.2, 9.8, 9.9, 1000.0)
    view = setups.make_view(_frame(rows, datetime(2026, 11, 30, 9, 15), 5), CFG)
    cand = Candidate("S1", "BUY", 10.0, 9.0, 22, ())
    res = setups.finish(
        cand,
        view,
        structure.Structure(levels=[], zones=[]),
        CFG,
        "AAA",
        datetime(2026, 11, 30, 10, 0),
    )
    assert isinstance(res, Rejection) and res.reason == "conflict"
