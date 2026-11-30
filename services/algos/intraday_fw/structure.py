"""Market structure: swings, support and resistance levels, supply and demand zones
(spec section 7).

Everything here is computed from bars 0..upto only. build_structure slices its
inputs to upto before doing any work, so a result cannot depend on later bars.

Swings. A swing high at bar i is confirmed at bar i+k (k = 3 by default) when
high[i] is strictly greater than the highs of the k bars on each side. A swing
is returned only once its confirmation index is <= upto. Nothing is back-dated.

Levels. Confirmed swings of the same side that sit within 0.25 ATR of each
other (chained, sorted by price) form a cluster; a cluster of at least two is a
level. Zone = [min, max] of the cluster widened by 0.1 ATR on each side;
strength = number of swings. A level exists from the confirmation of its last
member.

Zones. Demand: a base of 1 to 4 bars whose ranges are each at most 0.8 ATR,
followed within 3 bars by a departure: the close has moved at least 1.5 ATR above
the zone's proximal edge and a bar in the window has a bullish body of at least
0.7 ATR. Distal edge = lowest low of the base; proximal edge = higher of the
first base bar's open and close. The width must be at most 1.2 ATR. The zone
exists from the confirmation bar (the bar that completes the departure) and
not before. Supply is computed by mirroring the prices.

Zone lifecycle, evaluated over bars after confirmation and up to 40 bars old:
- invalidated: any close beyond the distal edge (before a touch);
- touched: the first later bar whose low (demand) lies within [distal, proximal].
  The touch is tradable only if that bar closes back above the proximal edge.
  Any later touch is ignored because the zone is used up at its first touch;
- expired: 40 five-minute bars after confirmation with no touch or invalidation;
- fresh: otherwise.

Overlap. Two zones of the same side that overlap by more than 50 percent of the
narrower zone's width are merged; the earlier zone is kept.
"""

from collections.abc import Sequence
from typing import NamedTuple, Optional

import numpy as np

from . import indicators
from .config import FrameworkConfig

FRESH = "fresh"
TOUCHED = "touched"
INVALIDATED = "invalidated"
EXPIRED = "expired"


class Swing(NamedTuple):
    side: str  # "high" or "low"
    index: int
    price: float
    confirm_index: int


class Level(NamedTuple):
    side: str  # "resistance" or "support"
    lo: float
    hi: float
    strength: int
    confirm_index: int


class Zone(NamedTuple):
    side: str  # "demand" or "supply"
    distal: float
    proximal: float
    created_index: int
    base_start: int
    base_end: int

    @property
    def lo(self) -> float:
        return min(self.distal, self.proximal)

    @property
    def hi(self) -> float:
        return max(self.distal, self.proximal)

    @property
    def width(self) -> float:
        return self.hi - self.lo


class ZoneState(NamedTuple):
    status: str
    touch_index: int | None
    tradable: bool


class ZoneRecord(NamedTuple):
    zone: Zone
    state: ZoneState


class Structure(NamedTuple):
    levels: list[Level]
    zones: list[ZoneRecord]


def confirmed_swings(
    high: Sequence[float], low: Sequence[float], k: int, upto: int
) -> tuple[list[Swing], list[Swing]]:
    """Swing highs and lows whose confirmation index is <= upto."""
    h = np.asarray(high, dtype=float)[: upto + 1]
    low = np.asarray(low, dtype=float)[: upto + 1]
    highs: list[Swing] = []
    lows: list[Swing] = []
    for i in range(k, upto - k + 1):
        window_h = [h[j] for j in range(i - k, i + k + 1) if j != i]
        window_l = [low[j] for j in range(i - k, i + k + 1) if j != i]
        if all(h[i] > x for x in window_h):
            highs.append(Swing("high", i, float(h[i]), i + k))
        if all(low[i] < x for x in window_l):
            lows.append(Swing("low", i, float(low[i]), i + k))
    return highs, lows


def _cluster(swings: Sequence[Swing], tolerance: float, widen: float, side: str) -> list[Level]:
    if not swings:
        return []
    ordered = sorted(swings, key=lambda s: (s.price, s.index))
    groups: list[list[Swing]] = [[ordered[0]]]
    for s in ordered[1:]:
        if s.price - groups[-1][-1].price <= tolerance:
            groups[-1].append(s)
        else:
            groups.append([s])
    levels = []
    for g in groups:
        if len(g) < 2:
            continue
        lo = min(s.price for s in g) - widen
        hi = max(s.price for s in g) + widen
        kind = "resistance" if side == "high" else "support"
        levels.append(Level(kind, lo, hi, len(g), max(s.confirm_index for s in g)))
    return levels


def levels_from_swings(
    highs: Sequence[Swing], lows: Sequence[Swing], atr: float, cfg: FrameworkConfig
) -> list[Level]:
    """Support and resistance levels from confirmed swings, at the given ATR."""
    if not atr or not np.isfinite(atr) or atr <= 0:
        return []
    tolerance = cfg.level_cluster_atr * atr
    widen = cfg.level_widen_atr * atr
    out = _cluster(highs, tolerance, widen, "high") + _cluster(lows, tolerance, widen, "low")
    return [lv for lv in out if lv.strength >= cfg.level_min_swings]


def _mirror(o, h, low, c):
    return (
        -np.asarray(o, float),
        -np.asarray(low, float),
        -np.asarray(h, float),
        -np.asarray(c, float),
    )


def _demand_candidates(o, h, low, c, atr, cfg: FrameworkConfig, upto: int):
    """Demand zones on prices in demand orientation: (distal, proximal, created, base_start, base_end)."""
    out = []
    for b in range(0, upto + 1):
        for length in range(cfg.zone_base_max_bars, cfg.zone_base_min_bars - 1, -1):
            s = b - length + 1
            if s < 0:
                continue
            for d in range(b + 1, min(b + cfg.zone_departure_window, upto) + 1):
                a = atr[d]
                if not np.isfinite(a) or a <= 0:
                    continue
                if any((h[i] - low[i]) > cfg.zone_base_range_atr * a for i in range(s, b + 1)):
                    continue
                distal = float(min(low[s : b + 1]))
                proximal = float(max(o[s], c[s]))
                width = proximal - distal
                if width <= 0 or width > cfg.zone_max_width_atr * a:
                    continue
                if not (c[d] - proximal >= cfg.zone_departure_move_atr * a):
                    continue
                bullish_strong = any(
                    c[j] > o[j] and (c[j] - o[j]) >= cfg.zone_departure_body_atr * a
                    for j in range(b + 1, d + 1)
                )
                if not bullish_strong:
                    continue
                out.append((distal, proximal, d, s, b))
                break  # earliest confirmation for this base
    return out


def _merge_overlaps(zones: list[Zone], cfg: FrameworkConfig) -> list[Zone]:
    kept: list[Zone] = []
    for z in sorted(zones, key=lambda z: (z.created_index, z.base_start)):
        dup = False
        for k in kept:
            if k.side != z.side:
                continue
            overlap = min(k.hi, z.hi) - max(k.lo, z.lo)
            narrower = min(k.width, z.width)
            if overlap > 0 and narrower > 0 and overlap > cfg.zone_overlap_merge * narrower:
                dup = True
                break
        if not dup:
            kept.append(z)
    return kept


def find_zones(o, h, low, c, atr, cfg: FrameworkConfig, upto: int) -> list[Zone]:
    """Confirmed supply and demand zones whose confirmation index is <= upto."""
    o = np.asarray(o, float)[: upto + 1]
    h = np.asarray(h, float)[: upto + 1]
    low = np.asarray(low, float)[: upto + 1]
    c = np.asarray(c, float)[: upto + 1]
    atr = np.asarray(atr, float)[: upto + 1]
    zones: list[Zone] = []
    for distal, proximal, d, s, b in _demand_candidates(o, h, low, c, atr, cfg, upto):
        zones.append(Zone("demand", distal, proximal, d, s, b))
    mo, mh, ml, mc = _mirror(o, h, low, c)
    for distal_m, proximal_m, d, s, b in _demand_candidates(mo, mh, ml, mc, atr, cfg, upto):
        zones.append(Zone("supply", -distal_m, -proximal_m, d, s, b))
    demand = [z for z in zones if z.side == "demand"]
    supply = [z for z in zones if z.side == "supply"]
    return _merge_overlaps(demand, cfg) + _merge_overlaps(supply, cfg)


def zone_state(zone: Zone, o, h, low, c, upto: int, cfg: FrameworkConfig) -> ZoneState:
    """Lifecycle of one zone as of bar upto (see the module docstring)."""
    last_valid = min(upto, zone.created_index + cfg.zone_expiry_bars)
    for j in range(zone.created_index + 1, last_valid + 1):
        if zone.side == "demand":
            if c[j] < zone.distal:
                return ZoneState(INVALIDATED, None, False)
            if zone.distal <= low[j] <= zone.proximal:
                return ZoneState(TOUCHED, j, bool(c[j] > zone.proximal))
        else:
            if c[j] > zone.distal:
                return ZoneState(INVALIDATED, None, False)
            if zone.proximal <= h[j] <= zone.distal:
                return ZoneState(TOUCHED, j, bool(c[j] < zone.proximal))
    if upto > zone.created_index + cfg.zone_expiry_bars:
        return ZoneState(EXPIRED, None, False)
    return ZoneState(FRESH, None, False)


def build_structure(o, h, low, c, atr, upto: int, cfg: FrameworkConfig) -> Structure:
    """Levels and zones (with lifecycle) using bars 0..upto only."""
    o = np.asarray(o, float)[: upto + 1]
    h = np.asarray(h, float)[: upto + 1]
    low = np.asarray(low, float)[: upto + 1]
    c = np.asarray(c, float)[: upto + 1]
    atr = np.asarray(atr, float)[: upto + 1]
    highs, lows = confirmed_swings(h, low, cfg.swing_k, upto)
    levels = levels_from_swings(highs, lows, float(atr[upto]), cfg)
    zones = find_zones(o, h, low, c, atr, cfg, upto)
    records = [ZoneRecord(z, zone_state(z, o, h, low, c, upto, cfg)) for z in zones]
    return Structure(levels, records)


def nearest_opposing_edge(direction: int, entry: float, structure: Structure) -> float | None:
    """Nearest opposing edge to the entry, in the trade direction.

    direction +1 (long): the lowest edge above entry among fresh supply zones
    (their proximal edge is the lower edge) and resistance levels (their lower
    edge). direction -1 (short): the highest edge below entry among fresh demand
    zones (proximal = upper edge) and support levels (upper edge).
    """
    edges: list[float] = []
    if direction > 0:
        for rec in structure.zones:
            if rec.zone.side == "supply" and rec.state.status == FRESH and rec.zone.lo > entry:
                edges.append(rec.zone.lo)
        for lv in structure.levels:
            if lv.side == "resistance" and lv.lo > entry:
                edges.append(lv.lo)
        return min(edges) if edges else None
    for rec in structure.zones:
        if rec.zone.side == "demand" and rec.state.status == FRESH and rec.zone.hi < entry:
            edges.append(rec.zone.hi)
    for lv in structure.levels:
        if lv.side == "support" and lv.hi < entry:
            edges.append(lv.hi)
    return max(edges) if edges else None
