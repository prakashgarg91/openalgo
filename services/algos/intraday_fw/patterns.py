"""Candle patterns (spec section 8).

Every ratio is taken on the 5-minute bar being tested. A bar is a tuple
(open, high, low, close). range = high - low (a zero range never qualifies),
body = |close - open|, upper = high - max(open, close), lower = min(open,
close) - low. Comparisons use a 1e-9 tolerance so that a value exactly on a
boundary is inside it. Context (a demand zone, a support zone, a trend
pullback low) is an argument, because only the caller knows the structure.

Shape-only functions (hammer_shape, shooting_star_shape) ignore context; they
are used by the conflict veto in setups.py.
"""

from collections.abc import Sequence

from .config import FrameworkConfig

Bar = tuple[float, float, float, float]
EPS = 1e-9


def _ge(a: float, b: float) -> bool:
    return a >= b - EPS


def _le(a: float, b: float) -> bool:
    return a <= b + EPS


def _parts(bar: Bar):
    o, h, low, c = bar
    rng = h - low
    body = abs(c - o)
    upper = h - max(o, c)
    lower = min(o, c) - low
    return o, h, low, c, rng, body, upper, lower


def hammer_shape(bar: Bar, cfg: FrameworkConfig) -> bool:
    """Hammer geometry only: long lower shadow, small upper shadow, close high."""
    o, h, low, c, rng, body, upper, lower = _parts(bar)
    if rng <= 0 or body <= 0:
        return False
    if not _ge(lower, cfg.hammer_lower_body * body):
        return False
    if not _le(upper, cfg.hammer_upper_body * body):
        return False
    if not _ge(body, cfg.hammer_body_range * rng):
        return False
    # Close in the top 35 percent of the range: (close - low) / range >= 0.65.
    return _ge((c - low) / rng, 1.0 - cfg.hammer_close_share)


def shooting_star_shape(bar: Bar, cfg: FrameworkConfig) -> bool:
    """Mirror of the hammer: long upper shadow, close in the bottom 35 percent."""
    o, h, low, c, rng, body, upper, lower = _parts(bar)
    if rng <= 0 or body <= 0:
        return False
    if not _ge(upper, cfg.hammer_lower_body * body):
        return False
    if not _le(lower, cfg.hammer_upper_body * body):
        return False
    if not _ge(body, cfg.hammer_body_range * rng):
        return False
    return _le((c - low) / rng, cfg.hammer_close_share)


def hammer(bar: Bar, cfg: FrameworkConfig, context: bool) -> bool:
    """Bullish hammer. Valid only in context (demand zone, support, pullback low)."""
    return context and hammer_shape(bar, cfg)


def shooting_star(bar: Bar, cfg: FrameworkConfig, context: bool) -> bool:
    """Bearish shooting star. Valid only in context (supply zone, resistance, pullback high)."""
    return context and shooting_star_shape(bar, cfg)


def bullish_engulfing_shape(prev: Bar, cur: Bar, cfg: FrameworkConfig) -> bool:
    """Previous bar down, this bar up, and this body engulfs the previous body."""
    po, ph, pl, pc = prev
    o, h, low, c = cur
    if not (pc < po and c > o):
        return False
    if not _le(o, pc) or not _ge(c, po):
        return False
    prev_body = abs(pc - po)
    return _ge(abs(c - o), cfg.engulf_body_mult * prev_body)


def bearish_engulfing_shape(prev: Bar, cur: Bar, cfg: FrameworkConfig) -> bool:
    """Mirror of the bullish engulfing: previous bar up, this bar down."""
    po, ph, pl, pc = prev
    o, h, low, c = cur
    if not (pc > po and c < o):
        return False
    if not _ge(o, pc) or not _le(c, po):
        return False
    prev_body = abs(pc - po)
    return _ge(abs(c - o), cfg.engulf_body_mult * prev_body)


def bullish_engulfing(prev: Bar, cur: Bar, cfg: FrameworkConfig, context: bool) -> bool:
    return context and bullish_engulfing_shape(prev, cur, cfg)


def bearish_engulfing(prev: Bar, cur: Bar, cfg: FrameworkConfig, context: bool) -> bool:
    return context and bearish_engulfing_shape(prev, cur, cfg)


def inside_bar(prev: Bar, cur: Bar) -> bool:
    """Current bar inside the previous one. Used only as a consolidation element."""
    return _le(cur[1], prev[1]) and _ge(cur[2], prev[2])


def doji(bar: Bar, cfg: FrameworkConfig) -> bool:
    """Body at most 10 percent of the range. Used only as an indecision veto."""
    o, h, low, c, rng, body, upper, lower = _parts(bar)
    if rng <= 0:
        return False
    return _le(body, cfg.doji_body_range * rng)


def spinning_top(bar: Bar, cfg: FrameworkConfig) -> bool:
    """Body at most 30 percent of the range with both shadows at least 25 percent."""
    o, h, low, c, rng, body, upper, lower = _parts(bar)
    if rng <= 0:
        return False
    return (
        _le(body, cfg.spin_body_range * rng)
        and _ge(upper, cfg.spin_shadow_range * rng)
        and _ge(lower, cfg.spin_shadow_range * rng)
    )


def indecision(bar: Bar, cfg: FrameworkConfig) -> bool:
    """Doji or spinning top. Vetoes a breakout trigger on that bar; never an entry."""
    return doji(bar, cfg) or spinning_top(bar, cfg)


def three_white_soldiers(
    bars: Sequence[Bar], atr: float, cfg: FrameworkConfig, context_ok: bool
) -> bool:
    """Three rising bars with strong bodies and a total move of at least 1 ATR.

    context_ok is the caller's statement that the bars follow a base in a trend
    regime. The pattern is refused when the total move exceeds 2.5 ATR, which is
    the overextended case in section 8.
    """
    if not context_ok or len(bars) != 3 or not atr or atr <= 0:
        return False
    for i, bar in enumerate(bars):
        o, h, low, c, rng, body, upper, lower = _parts(bar)
        if not (c > o) or rng <= 0:
            return False
        if not _ge(body, cfg.soldier_body_range * rng):
            return False
        if not _le(upper, cfg.soldier_upper_body * body):
            return False
        if i > 0:
            po, ph, pl, pc = bars[i - 1]
            if not c > pc:
                return False
            if not (_ge(o, min(po, pc)) and _le(o, max(po, pc))):
                return False
    total = bars[-1][3] - bars[0][0]
    if not _ge(total, cfg.soldier_move_atr * atr):
        return False
    return not (total > cfg.soldier_overext_atr * atr + EPS)


def three_black_crows(
    bars: Sequence[Bar], atr: float, cfg: FrameworkConfig, context_ok: bool
) -> bool:
    """Mirror of three white soldiers: three falling bars, same rules."""
    if not context_ok or len(bars) != 3 or not atr or atr <= 0:
        return False
    for i, bar in enumerate(bars):
        o, h, low, c, rng, body, upper, lower = _parts(bar)
        if not (c < o) or rng <= 0:
            return False
        if not _ge(body, cfg.soldier_body_range * rng):
            return False
        if not _le(lower, cfg.soldier_upper_body * body):
            return False
        if i > 0:
            po, ph, pl, pc = bars[i - 1]
            if not c < pc:
                return False
            if not (_ge(o, min(po, pc)) and _le(o, max(po, pc))):
                return False
    total = bars[0][0] - bars[-1][3]
    if not _ge(total, cfg.soldier_move_atr * atr):
        return False
    return not (total > cfg.soldier_overext_atr * atr + EPS)
