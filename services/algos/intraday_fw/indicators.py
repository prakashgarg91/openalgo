"""Indicator wrappers for the intraday framework (spec section 9, assumption A4).

Measured against openalgo 2.0.5 in test/test_intraday_framework.py:

- ema(data, period): ta.ema, seeded with the first value, alpha 2/(n+1).
  Matches an independent recursion exactly.
- atr(high, low, close, period): ta.atr, Wilder smoothing seeded with the mean
  of the first n true ranges. The first n-1 values are NaN. Matches an
  independent Wilder recursion exactly.
- adx(high, low, close, period): ta.adx returns three arrays, and the order is
  (+DI, -DI, ADX). Element 0 is +DI, element 1 is -DI, element 2 is ADX. The DI
  arrays are valid from index n-1 and ADX from index 2n-2. The order was
  established by comparing against an independent Wilder implementation on a
  strong up series, a strong down series and a random series; it is never
  assumed.
- vwap: ta.vwap ignores session boundaries. With a DatetimeIndex spanning two
  sessions its value at the first bar of the second session equals the
  cumulative VWAP over both days, so it cannot anchor per session. session_vwap
  below is a numpy implementation that resets at every change of session id
  (the 'Session' anchor) and uses the hlc3 source, the same price basis.

All functions are pure: they take arrays and return arrays. Values inside the
lead-in window are NaN. Causality holds because every value at index i uses
only bars 0..i.
"""

from collections.abc import Sequence
from typing import NamedTuple, Optional

import numpy as np
from openalgo import ta


class AdxResult(NamedTuple):
    """ADX output with the verified array order: plus_di, minus_di, adx."""

    plus_di: np.ndarray
    minus_di: np.ndarray
    adx: np.ndarray


def _arr(values: Sequence[float]) -> np.ndarray:
    return np.asarray(values, dtype=float)


def ema(data: Sequence[float], period: int) -> np.ndarray:
    """Exponential moving average (ta.ema), same length as the input.

    Returns all-NaN when there are fewer bars than the period, because the
    underlying library raises on that case and a live loop can start early.
    """
    x = _arr(data)
    if len(x) < period:
        return np.full(len(x), np.nan)
    return _arr(ta.ema(x, period))


def atr(
    high: Sequence[float], low: Sequence[float], close: Sequence[float], period: int = 14
) -> np.ndarray:
    """Wilder average true range (ta.atr). NaN for the first period-1 bars.

    All-NaN when there are fewer bars than the period (see ema).
    """
    h, low, c = _arr(high), _arr(low), _arr(close)
    if len(c) < period:
        return np.full(len(c), np.nan)
    return _arr(ta.atr(h, low, c, period))


def adx(
    high: Sequence[float], low: Sequence[float], close: Sequence[float], period: int = 14
) -> AdxResult:
    """ADX system returned as AdxResult(plus_di, minus_di, adx).

    The underlying call returns (+DI, -DI, ADX); see the module docstring for
    how that order was verified. All-NaN when there are fewer bars than the period.
    """
    h, low, c = _arr(high), _arr(low), _arr(close)
    if len(c) < period:
        nan = np.full(len(c), np.nan)
        return AdxResult(nan, nan.copy(), nan.copy())
    plus_di, minus_di, adx_values = ta.adx(h, low, c, period)
    return AdxResult(_arr(plus_di), _arr(minus_di), _arr(adx_values))


def session_vwap(
    high: Sequence[float],
    low: Sequence[float],
    close: Sequence[float],
    volume: Sequence[float],
    session_ids: Sequence[int],
) -> np.ndarray:
    """Session-anchored VWAP on the hlc3 price, reset at each session change.

    session_ids is any integer label per bar (for example the session date as
    a yyyymmdd integer). Bars with zero cumulative volume give NaN.
    """
    h, low, c, v = _arr(high), _arr(low), _arr(close), _arr(volume)
    sid = np.asarray(session_ids)
    if not (len(h) == len(low) == len(c) == len(v) == len(sid)):
        raise ValueError("session_vwap inputs must have equal length")
    typical = (h + low + c) / 3.0
    out = np.full(len(h), np.nan)
    cum_pv = 0.0
    cum_v = 0.0
    for i in range(len(h)):
        if i == 0 or sid[i] != sid[i - 1]:
            cum_pv = 0.0
            cum_v = 0.0
        cum_pv += typical[i] * v[i]
        cum_v += v[i]
        out[i] = cum_pv / cum_v if cum_v > 0 else np.nan
    return out


def vwap(
    high: Sequence[float],
    low: Sequence[float],
    close: Sequence[float],
    volume: Sequence[float],
    anchor: str = "Session",
    session_ids: Sequence[int] | None = None,
) -> np.ndarray:
    """VWAP anchored per session. Only anchor='Session' is supported.

    ta.vwap is not used because it does not reset at session boundaries on
    plain arrays or a DatetimeIndex (measured, see the module docstring). The
    session_ids argument is required; without it the anchor is undefined.
    """
    if anchor != "Session":
        raise ValueError("only anchor='Session' is implemented")
    if session_ids is None:
        raise ValueError("session_ids is required for a session anchor")
    return session_vwap(high, low, close, volume, session_ids)


def prior_median(values: Sequence[float], window: int) -> np.ndarray:
    """Median of the previous `window` values, excluding the current bar.

    Element i is the median of values[i-window:i]; NaN until window values exist.
    Used for the breakout volume test (section 9), which must not include the
    breakout bar itself.
    """
    v = _arr(values)
    out = np.full(len(v), np.nan)
    for i in range(window, len(v)):
        out[i] = float(np.median(v[i - window : i]))
    return out
