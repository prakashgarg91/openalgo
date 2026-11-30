"""Market regime from completed 15-minute bars (spec section 5).

The regime at decision time t is computed from the last COMPLETED 15-minute bar
only; the caller passes completed bars (the signals module filters them). The
values used are:

- ATR14 (Wilder) and ADX14 with +DI and -DI, on the 15-minute bars;
- EMA20 of the closes;
- VWAP from the session open (09:15) on the current session's 15-minute bars,
  hlc3 weighted by volume (indicators.session_vwap);
- the day's realised range so far (highest high minus lowest low of the session);
- the median daily range of the previous sessions and the previous close, both
  supplied by the caller from history.

Classification order: volatile (abstain) is checked first, then trend up or
down, then range, then undefined (abstain). Trend and range cannot both hold
because range needs ADX below 18 and trend needs ADX at least 22.

The returned reason is a short code; values are returned for the decision log.
"""

from dataclasses import dataclass, field
from datetime import date
from typing import Optional

import numpy as np
import pandas as pd

from . import indicators
from .config import FrameworkConfig

TREND_UP = "trend_up"
TREND_DOWN = "trend_down"
RANGE = "range"
VOLATILE = "volatile"
UNDEFINED = "undefined"

ABSTAIN_REGIMES = (VOLATILE, UNDEFINED)


@dataclass(frozen=True)
class RegimeReading:
    name: str
    reason: str
    values: dict[str, float] = field(default_factory=dict)

    @property
    def abstain(self) -> bool:
        return self.name in ABSTAIN_REGIMES


def classify(
    bars15: pd.DataFrame,
    session: date,
    prev_close: float | None,
    median_daily_range: float | None,
    cfg: FrameworkConfig,
) -> RegimeReading:
    """Classify the regime at the last completed 15-minute bar in bars15.

    bars15 holds completed bars only, indexed by bar start time, with columns
    open, high, low, close and volume. It may include earlier sessions, which
    lead in ADX and EMA.
    """
    n_min = 2 * cfg.adx_period
    if len(bars15) == 0:
        return RegimeReading(UNDEFINED, "no_bars")
    h = bars15["high"].to_numpy(dtype=float)
    low = bars15["low"].to_numpy(dtype=float)
    c = bars15["close"].to_numpy(dtype=float)
    o = bars15["open"].to_numpy(dtype=float)
    v = bars15["volume"].to_numpy(dtype=float)
    dates = np.array([ts.date() for ts in bars15.index])
    in_session = dates == session
    if not in_session.any():
        return RegimeReading(UNDEFINED, "no_session_bars")
    if len(bars15) < n_min:
        return RegimeReading(UNDEFINED, "short_history")

    atr = indicators.atr(h, low, c, cfg.atr_period)
    adx_res = indicators.adx(h, low, c, cfg.adx_period)
    ema20 = indicators.ema(c, cfg.ema_period)
    session_ids = np.array([d.toordinal() for d in dates])
    vwap = indicators.vwap(h, low, c, v, "Session", session_ids)

    last = len(c) - 1
    atr_last = atr[last]
    adx_last = adx_res.adx[last]
    pdi = adx_res.plus_di[last]
    mdi = adx_res.minus_di[last]
    vwap_last = vwap[last]
    if not all(
        np.isfinite([atr_last, adx_last, pdi, mdi, vwap_last, ema20[last], ema20[last - 1]])
    ):
        return RegimeReading(UNDEFINED, "short_history")

    values = {
        "atr15": float(atr_last),
        "adx": float(adx_last),
        "plus_di": float(pdi),
        "minus_di": float(mdi),
        "vwap": float(vwap_last),
        "ema20": float(ema20[last]),
        "close": float(c[last]),
    }

    # Volatile or gap-driven days: abstain.
    if c[last] > 0 and atr_last / c[last] > cfg.volatile_atr_pct:
        return RegimeReading(VOLATILE, "volatile_atr", values)
    session_idx = np.where(in_session)[0]
    day_high = h[session_idx].max()
    day_low = low[session_idx].min()
    day_range = float(day_high - day_low)
    values["day_range"] = day_range
    if median_daily_range is not None and median_daily_range > 0:
        if day_range > cfg.volatile_day_range_mult * median_daily_range:
            return RegimeReading(VOLATILE, "volatile_day_range", values)
    if prev_close is not None and prev_close > 0:
        gap = o[session_idx[0]] / prev_close - 1.0
        values["gap_pct"] = float(gap)
        if abs(gap) > cfg.volatile_gap_pct:
            return RegimeReading(VOLATILE, "volatile_gap", values)

    if adx_last >= cfg.adx_trend_min and pdi > mdi:
        if c[last] > vwap_last and c[last] > ema20[last] and c[last - 1] > ema20[last - 1]:
            return RegimeReading(TREND_UP, "trend_up", values)
    if adx_last >= cfg.adx_trend_min and mdi > pdi:
        if c[last] < vwap_last and c[last] < ema20[last] and c[last - 1] < ema20[last - 1]:
            return RegimeReading(TREND_DOWN, "trend_down", values)

    if adx_last < cfg.adx_range_max:
        window = cfg.range_window_bars
        recent_range = float(
            h[last - window + 1 : last + 1].max() - low[last - window + 1 : last + 1].min()
        )
        values["range_window"] = recent_range
        if recent_range <= cfg.range_atr_max * atr_last:
            return RegimeReading(RANGE, "range", values)

    return RegimeReading(UNDEFINED, "no_regime", values)
