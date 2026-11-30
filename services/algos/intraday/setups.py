"""Setups S1, S2, S3 on completed 5-minute bars (spec sections 6 and 10), the
conflict veto (addendum to section 8), the common finish (stop range, room,
target, gross reward/risk) and the exit rules of section 10.

Every setup is evaluated at the last completed 5-minute bar (index n-1 of the
view). A trigger is the condition appearing on that bar. The entry itself is
placed on the next bar's open (section 4); the signal carries the trigger
close as its reference price.

Mirror. Short setups are the long logic applied to sign-flipped prices
(View mirror), so each rule exists once. Structure for S2 is mirrored by
branch, not by flipping, because levels carry lo and hi.

Reason codes raised here: short_history, no_setup, pullback_length, pullback_depth,
breakout_volume, indecision, no_probe, no_confirm, no_breakout, no_retest,
stale_retest, conflict, stop_range, no_room, target_wrong_side.
"""

from dataclasses import dataclass
from datetime import datetime, timedelta
from typing import NamedTuple, Optional, Union

import numpy as np
import pandas as pd

from . import indicators, patterns
from .config import FrameworkConfig
from .structure import Structure, nearest_opposing_edge

BUY = "BUY"
SELL = "SELL"
BAR = timedelta(minutes=5)


@dataclass(frozen=True)
class Signal:
    stock: str
    time: datetime
    side: str
    setup: str
    entry_reference: float
    stop: float
    target: float
    rr_gross: float
    reasons: tuple[str, ...]
    expires_at: datetime
    rr_net: float | None = None
    qty: int | None = None
    cost_per_share: float | None = None


@dataclass(frozen=True)
class Rejection:
    stock: str
    time: datetime
    setup: str | None
    reason: str
    detail: str = ""


class Reject(NamedTuple):
    reason: str
    detail: str = ""


class Candidate(NamedTuple):
    setup: str
    side: str
    entry: float
    stop: float
    trigger_index: int
    reasons: tuple[str, ...]


class View(NamedTuple):
    """Numpy view of the completed 5-minute bars, plus the ATR and prior volume median."""

    times: pd.DatetimeIndex
    o: np.ndarray
    h: np.ndarray
    low: np.ndarray
    c: np.ndarray
    v: np.ndarray
    atr: np.ndarray
    vmed: np.ndarray

    @property
    def n(self) -> int:
        return len(self.c)

    def bar(self, i: int) -> patterns.Bar:
        return (float(self.o[i]), float(self.h[i]), float(self.low[i]), float(self.c[i]))


def make_view(bars5: pd.DataFrame, cfg: FrameworkConfig) -> View:
    """Build the view from completed 5-minute bars (start-labelled DataFrame)."""
    h = bars5["high"].to_numpy(float)
    low = bars5["low"].to_numpy(float)
    c = bars5["close"].to_numpy(float)
    o = bars5["open"].to_numpy(float)
    v = bars5["volume"].to_numpy(float)
    atr = indicators.atr(h, low, c, cfg.atr_period)
    vmed = indicators.prior_median(v, cfg.volume_median_bars)
    return View(bars5.index, o, h, low, c, v, atr, vmed)


def mirror(view: View) -> View:
    """Sign-flipped view: a short on the original is a long on the mirror."""
    return View(view.times, -view.o, -view.low, -view.h, -view.c, view.v, view.atr, view.vmed)


def _finite(*values: float) -> bool:
    return all(np.isfinite(x) for x in values)


def breakout_volume_ok(view: View, i: int, cfg: FrameworkConfig) -> bool:
    return _finite(view.vmed[i]) and view.v[i] >= cfg.breakout_volume_mult * view.vmed[i] - 1e-9


# ---------------------------------------------------------------------------
# S1: trend pullback and break (long logic; short by mirror)
# ---------------------------------------------------------------------------


def _s1_long(view: View, cfg: FrameworkConfig) -> Candidate | Reject:
    i = view.n - 1
    atr = view.atr[i]
    if not _finite(atr) or atr <= 0 or not _finite(view.vmed[i]):
        return Reject("short_history")
    h, low, c = view.h, view.low, view.c
    last_reject: Reject | None = None
    for b in (i - 1, i - 2, i - 3):
        if b < 1:
            continue
        if any(c[j] > h[b] for j in range(b + 1, i)):
            continue  # an earlier close already broke the pullback high
        s = b
        while s - 1 >= 0 and h[s - 1] > h[s]:
            s -= 1
        length = b - s
        if length < cfg.s1_min_pullback or length > cfg.s1_max_pullback:
            last_reject = last_reject or Reject("pullback_length", f"bars={length}")
            continue
        pb_low = float(low[s + 1 : b + 1].min())
        depth = float(h[s] - pb_low)
        if not (cfg.s1_depth_min_atr * atr - 1e-9 <= depth <= cfg.s1_depth_max_atr * atr + 1e-9):
            last_reject = last_reject or Reject("pullback_depth", f"depth_atr={depth / atr:.3f}")
            continue
        if not c[i] > h[b]:
            last_reject = last_reject or Reject("no_setup", "no_break")
            continue
        if not breakout_volume_ok(view, i, cfg):
            return Reject("breakout_volume")
        if patterns.indecision(view.bar(i), cfg):
            return Reject("indecision")
        stop = pb_low - cfg.stop_buffer_atr * atr
        return Candidate(
            "S1",
            BUY,
            float(c[i]),
            float(stop),
            i,
            (f"pullback_bars={length}", "break_pullback_high"),
        )
    return last_reject or Reject("no_setup")


def s1_pullback(view: View, regime: str, cfg: FrameworkConfig) -> Candidate | Reject:
    if regime == "trend_up":
        return _s1_long(view, cfg)
    if regime == "trend_down":
        cand = _s1_long(mirror(view), cfg)
        if isinstance(cand, Reject):
            return cand
        return Candidate("S1", SELL, -cand.entry, -cand.stop, cand.trigger_index, cand.reasons)
    return Reject("regime_mismatch")


# ---------------------------------------------------------------------------
# S2: range fade at a confirmed level
# ---------------------------------------------------------------------------


def s2_range_fade(
    view: View, structure: Structure, regime: str, cfg: FrameworkConfig
) -> Candidate | Reject:
    if regime != "range":
        return Reject("regime_mismatch")
    i = view.n - 1
    atr = view.atr[i]
    if not _finite(atr) or atr <= 0:
        return Reject("short_history")
    probe_lo = i - cfg.s2_probe_window_bars + 1
    levels = sorted(structure.levels, key=lambda lv: (-lv.strength, lv.lo))
    probed = False
    for lv in levels:
        if lv.side == "support":
            probe = any(
                view.low[p] < lv.lo and (lv.lo - view.low[p]) <= cfg.s2_probe_atr * atr + 1e-9
                for p in range(max(probe_lo, 0), i + 1)
            )
            if not probe or not (lv.lo <= view.c[i] <= lv.hi):
                continue
            probed = True
            prev = view.bar(i - 1) if i >= 1 else None
            confirmed = patterns.hammer(view.bar(i), cfg, context=True) or (
                prev is not None
                and patterns.bullish_engulfing(prev, view.bar(i), cfg, context=True)
            )
            if not confirmed:
                return Reject("no_confirm", "support")
            stop = lv.lo - cfg.stop_buffer_atr * atr
            return Candidate(
                "S2",
                BUY,
                float(view.c[i]),
                float(stop),
                i,
                ("range_fade_support", f"strength={lv.strength}"),
            )
        if lv.side == "resistance":
            probe = any(
                view.h[p] > lv.hi and (view.h[p] - lv.hi) <= cfg.s2_probe_atr * atr + 1e-9
                for p in range(max(probe_lo, 0), i + 1)
            )
            if not probe or not (lv.lo <= view.c[i] <= lv.hi):
                continue
            probed = True
            prev = view.bar(i - 1) if i >= 1 else None
            confirmed = patterns.shooting_star(view.bar(i), cfg, context=True) or (
                prev is not None
                and patterns.bearish_engulfing(prev, view.bar(i), cfg, context=True)
            )
            if not confirmed:
                return Reject("no_confirm", "resistance")
            stop = lv.hi + cfg.stop_buffer_atr * atr
            return Candidate(
                "S2",
                SELL,
                float(view.c[i]),
                float(stop),
                i,
                ("range_fade_resistance", f"strength={lv.strength}"),
            )
    return Reject("no_probe" if not probed else "no_setup")


# ---------------------------------------------------------------------------
# S3: consolidation breakout and retest (long logic; short by mirror)
# ---------------------------------------------------------------------------


def _s3_long(view: View, cfg: FrameworkConfig) -> Candidate | Reject:
    i = view.n - 1
    atr_i = view.atr[i]
    if not _finite(atr_i) or atr_i <= 0:
        return Reject("short_history")
    h, low, c = view.h, view.low, view.c
    for b_break in range(i - 1, i - cfg.s3_retest_window - 1, -1):
        if b_break < cfg.s3_min_consolidation:
            continue
        window = None
        for length in range(cfg.s3_max_consolidation, cfg.s3_min_consolidation - 1, -1):
            s = b_break - length
            if s < 0 or not _finite(view.atr[b_break - 1]):
                continue
            upper = float(h[s:b_break].max())
            lower = float(low[s:b_break].min())
            if upper - lower <= cfg.s3_consolidation_range_atr * view.atr[b_break - 1] + 1e-9:
                window = (upper, lower, length)
                break
        if window is None:
            continue
        upper, lower, length = window
        atr_b = view.atr[b_break]
        if not _finite(atr_b) or atr_b <= 0:
            continue
        if not c[b_break] >= upper + cfg.s3_breakout_atr * atr_b - 1e-9:
            continue
        if not breakout_volume_ok(view, b_break, cfg):
            continue
        # The retest is the first bar after the breakout that returns to the boundary and closes beyond it.
        earlier = [
            j
            for j in range(b_break + 1, i)
            if abs(low[j] - upper) <= cfg.s3_retest_atr * atr_b + 1e-9 and c[j] > upper
        ]
        if earlier:
            return Reject("stale_retest", f"bar={earlier[0]}")
        if not (abs(low[i] - upper) <= cfg.s3_retest_atr * atr_i + 1e-9 and c[i] > upper):
            return Reject("no_retest")
        if patterns.indecision(view.bar(i), cfg):
            return Reject("indecision")
        stop = low[i] - cfg.stop_buffer_atr * atr_i
        return Candidate(
            "S3",
            BUY,
            float(c[i]),
            float(stop),
            i,
            (f"consolidation_bars={length}", "breakout_retest"),
        )
    return Reject("no_breakout")


def s3_breakout(view: View, regime: str, cfg: FrameworkConfig) -> Candidate | Reject:
    """S3 is allowed in trend (either direction) and in range."""
    if regime not in ("trend_up", "trend_down", "range"):
        return Reject("regime_mismatch")
    long_result = _s3_long(view, cfg)
    if isinstance(long_result, Candidate):
        return long_result
    short_result = _s3_long(mirror(view), cfg)
    if isinstance(short_result, Candidate):
        return Candidate(
            "S3",
            SELL,
            -short_result.entry,
            -short_result.stop,
            short_result.trigger_index,
            short_result.reasons,
        )
    for result in (long_result, short_result):
        if result.reason != "no_breakout":
            return result
    return Reject("no_breakout")


# ---------------------------------------------------------------------------
# Conflict veto (addendum to section 8)
# ---------------------------------------------------------------------------


def conflict(view: View, i: int, cfg: FrameworkConfig) -> bool:
    """True when a bullish and a bearish reversal shape complete within the window.

    Shape only: hammer or shooting star geometry, or an engulfing pair, ignoring
    context. Two such patterns whose bars lie within conflict_window_bars bars
    of each other veto every trigger until conflict_window_bars bars after the
    later one.
    """
    window = cfg.conflict_window_bars
    first = max(1, i - 2 * window)
    bulls: list[int] = []
    bears: list[int] = []
    for j in range(first, i + 1):
        bar = view.bar(j)
        prev = view.bar(j - 1)
        if patterns.hammer_shape(bar, cfg) or patterns.bullish_engulfing_shape(prev, bar, cfg):
            bulls.append(j)
        if patterns.shooting_star_shape(bar, cfg) or patterns.bearish_engulfing_shape(
            prev, bar, cfg
        ):
            bears.append(j)
    for p in bulls:
        for q in bears:
            if abs(p - q) <= window - 1 and i - max(p, q) <= window:
                return True
    return False


# ---------------------------------------------------------------------------
# Common finish: conflict, stop range, room, target, gross reward/risk
# ---------------------------------------------------------------------------


def finish(
    cand: Candidate,
    view: View,
    structure: Structure,
    cfg: FrameworkConfig,
    stock: str,
    now: datetime,
) -> Signal | Rejection:
    """Turn a candidate into a Signal or a Rejection with a reason code."""
    i = view.n - 1
    atr = float(view.atr[i])
    if conflict(view, i, cfg):
        return Rejection(stock, now, cand.setup, "conflict")
    direction = 1 if cand.side == BUY else -1
    entry = cand.entry
    stop = cand.stop
    risk = direction * (entry - stop)
    if risk <= 0 or not (cfg.stop_min_atr * atr - 1e-9 <= risk <= cfg.stop_max_atr * atr + 1e-9):
        return Rejection(
            stock, now, cand.setup, "stop_range", f"stop_atr={risk / atr:.3f}" if atr > 0 else ""
        )
    edge = nearest_opposing_edge(direction, entry, structure)
    target = entry + direction * cfg.target_r * risk
    if edge is not None:
        room = direction * (edge - entry)
        if room < cfg.room_mult * risk - 1e-9:
            return Rejection(stock, now, cand.setup, "no_room", f"room_r={room / risk:.2f}")
        capped = edge - direction * cfg.target_buffer_atr * atr
        target = min(target, capped) if direction > 0 else max(target, capped)
    if direction * (target - entry) <= 0:
        return Rejection(stock, now, cand.setup, "target_wrong_side")
    reward = direction * (target - entry)
    trigger_end = (view.times[cand.trigger_index] + BAR).to_pydatetime()
    return Signal(
        stock=stock,
        time=now,
        side=cand.side,
        setup=cand.setup,
        entry_reference=float(entry),
        stop=float(stop),
        target=float(target),
        rr_gross=float(reward / risk),
        reasons=tuple(cand.reasons),
        expires_at=trigger_end + BAR * cfg.setup_expiry_bars,
    )


def is_expired(signal: Signal, now: datetime) -> bool:
    """A signal not entered by its expiry (3 bars after the trigger) is cancelled."""
    return now >= signal.expires_at


# ---------------------------------------------------------------------------
# Exits (section 10): stop, target, breakeven, square-off, same-bar and gap rules
# ---------------------------------------------------------------------------


@dataclass(frozen=True)
class ExitDecision:
    action: str  # hold, stop, stop_gap, target, square_off
    price: float | None
    stop: float
    breakeven_moved: bool
    reason: str


def exit_on_bar(
    side: str,
    entry: float,
    stop: float,
    target: float,
    initial_risk: float,
    bar: tuple[float, float, float, float],
    bar_end: datetime,
    breakeven_moved: bool,
    cfg: FrameworkConfig,
) -> ExitDecision:
    """Decide the exit for one completed bar.

    initial_risk is the distance from entry to the original stop (the R unit).
    The stop is assumed hit first when the bar's range contains both stop and
    target (same-bar rule). A bar opening through the stop fills at the open
    (gap rule). The breakeven move happens once, after the stop and target
    checks for the bar, and never widens the stop.
    """
    o, h, low, c = bar
    sign = 1 if side == BUY else -1
    r_unit = initial_risk
    if bar_end.time() >= cfg.square_off:
        return ExitDecision("square_off", float(c), stop, breakeven_moved, "square_off_bar_close")
    stop_hit = low <= stop if sign > 0 else h >= stop
    if stop_hit:
        gapped = o <= stop if sign > 0 else o >= stop
        if gapped:
            return ExitDecision("stop_gap", float(o), stop, breakeven_moved, "gap_through_stop")
        return ExitDecision("stop", float(stop), stop, breakeven_moved, "stop_hit")
    target_hit = h >= target if sign > 0 else low <= target
    if target_hit:
        better = o >= target if sign > 0 else o <= target
        return ExitDecision(
            "target", float(o if better else target), stop, breakeven_moved, "target_hit"
        )
    new_stop = stop
    moved = breakeven_moved
    if not breakeven_moved and r_unit > 0:
        favourable = (h - entry) if sign > 0 else (entry - low)
        if favourable >= cfg.breakeven_r * r_unit - 1e-9:
            new_stop = max(stop, entry) if sign > 0 else min(stop, entry)
            moved = True
    return ExitDecision(
        "hold",
        None,
        float(new_stop),
        moved,
        "breakeven_moved" if moved and not breakeven_moved else "hold",
    )


def setup_for_regime(
    view: View, structure: Structure, regime: str, cfg: FrameworkConfig
) -> dict[str, Candidate | Reject]:
    """Evaluate every setup allowed in the regime. Trend: S1, S3. Range: S2, S3."""
    out: dict[str, Candidate | Reject] = {}
    if regime in ("trend_up", "trend_down"):
        out["S1"] = s1_pullback(view, regime, cfg)
    if regime == "range":
        out["S2"] = s2_range_fade(view, structure, regime, cfg)
    out["S3"] = s3_breakout(view, regime, cfg)
    return out


__all__ = [
    "Signal",
    "Rejection",
    "Candidate",
    "Reject",
    "View",
    "ExitDecision",
    "make_view",
    "mirror",
    "s1_pullback",
    "s2_range_fade",
    "s3_breakout",
    "conflict",
    "finish",
    "is_expired",
    "exit_on_bar",
    "setup_for_regime",
    "BUY",
    "SELL",
]
