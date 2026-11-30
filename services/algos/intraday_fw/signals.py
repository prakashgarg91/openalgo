"""Signal engine: one evaluation per stock per completed 5-minute bar, and a scan
over a universe (spec sections 3, 4 and 11; addendum: scan).

Inputs are 1-minute OHLCV DataFrames with a naive IST DatetimeIndex, labelled
by bar start. resample() makes 5-minute and 15-minute bars labelled by start;
such a bar is usable only when its end (start + length) is at or before the
decision time now. Everything downstream filters on that rule, so the result
for time now depends only on bars that ended by now (causality, section 4).

evaluate() is the single function used by the backtest and the live loop.
Rejection and qualification reasons are short codes:

Eligibility (section 3): no_bars, timestamps, ohlc_invalid, history_short,
bars_short, gap, illiquid.
Per evaluation: stale, outside_window, spread, no_bars, regime_abstain,
then the setup codes from setups.py, and conflict, stop_range, no_room,
target_wrong_side, qty_zero, notional_cap, rr_after_costs.
Scan: max_positions.
"""

from collections.abc import Iterable, Mapping, Sequence
from dataclasses import dataclass
from datetime import datetime, timedelta
from typing import Optional, Union

import pandas as pd

from . import regimes, setups
from .config import FrameworkConfig
from .setups import Rejection, Signal
from .sizing import net_reward_risk, size_position
from .structure import build_structure

OHLCV = ["open", "high", "low", "close", "volume"]
SETUP_PRIORITY = {"S1": 0, "S3": 1, "S2": 2}


@dataclass(frozen=True)
class ScanResult:
    signals: tuple[Signal, ...]
    rejections: tuple[Rejection, ...]
    log: tuple[dict[str, str], ...]


def resample(bars_1m: pd.DataFrame, minutes: int) -> pd.DataFrame:
    """Start-labelled bars of `minutes` length, aligned to the session open (09:15).

    Five and fifteen divide 09:15 exactly, so calendar alignment matches the
    session. Empty bins are dropped.
    """
    if len(bars_1m) == 0:
        return pd.DataFrame(columns=OHLCV, index=pd.DatetimeIndex([]))
    agg = {"open": "first", "high": "max", "low": "min", "close": "last", "volume": "sum"}
    out = bars_1m[OHLCV].resample(f"{minutes}min", label="left", closed="left").agg(agg)
    return out.dropna(subset=["open"])


def completed(bars: pd.DataFrame, minutes: int, now: datetime) -> pd.DataFrame:
    """Bars whose end (start + length) is at or before now."""
    if len(bars) == 0:
        return bars
    ends = bars.index + pd.Timedelta(minutes=minutes)
    return bars[ends <= pd.Timestamp(now)]


def eligibility(bars_1m: pd.DataFrame, now: datetime, cfg: FrameworkConfig) -> str | None:
    """Section 3 filters. Returns a reason code, or None when the stock is eligible."""
    bars = bars_1m[bars_1m.index < pd.Timestamp(now)]
    if len(bars) == 0:
        return "no_bars"
    idx = bars.index
    if not idx.is_monotonic_increasing or idx.has_duplicates:
        return "timestamps"
    o, h, low, c = bars["open"], bars["high"], bars["low"], bars["close"]
    if not (
        (h >= pd.concat([o, c], axis=1).max(axis=1)).all()
        and (low <= pd.concat([o, c], axis=1).min(axis=1)).all()
    ):
        return "ohlc_invalid"
    today = now.date()
    dates = pd.Series(idx.date, index=idx)
    sessions = sorted({d for d in dates.unique() if d < today})
    if not sessions:
        return "history_short"
    prev_day = bars[dates.values == sessions[-1]]
    if len(prev_day) < cfg.min_bars_prev_session:
        return "bars_short"
    for d in sessions[-cfg.gap_check_sessions :]:
        day = bars[dates.values == d].between_time("09:15", "15:29")
        if len(day) > 1:
            steps = day.index.to_series().diff().dropna()
            if (steps > pd.Timedelta(minutes=cfg.max_bar_gap_minutes)).any():
                return "gap"
    liq_sessions = sessions[-cfg.liquidity_sessions :]
    if len(liq_sessions) < cfg.liquidity_sessions:
        return "history_short"
    mask = [d in set(liq_sessions) for d in dates.values]
    five = resample(bars[mask], 5)
    if len(five) == 0:
        return "history_short"
    if five["volume"].median() < cfg.min_median_volume_5m:
        return "illiquid"
    if (five["close"] * five["volume"]).median() < cfg.min_median_value_5m:
        return "illiquid"
    return None


def _daily_ranges(bars15: pd.DataFrame, before: datetime) -> tuple[float | None, float | None]:
    prior = bars15[bars15.index.date < before.date()] if len(bars15) else bars15
    if len(prior) == 0:
        return None, None
    prev_close = float(prior["close"].iloc[-1])
    ranges = prior.groupby(prior.index.date).apply(
        lambda d: float(d["high"].max() - d["low"].min())
    )
    if len(ranges) < 1:
        return prev_close, None
    median = float(ranges.tail(20).median())
    return prev_close, median


def _evaluate(
    stock: str,
    bars_5m: pd.DataFrame,
    bars_15m: pd.DataFrame,
    now: datetime,
    cfg: FrameworkConfig,
    last_1m_start: datetime | None,
    quote: tuple[float, float] | None,
) -> tuple[str, list[Signal | Rejection]]:
    def reject(code: str, detail: str = "", setup: str | None = None) -> tuple[str, list]:
        return "n/a", [Rejection(stock, now, setup, code, detail)]

    if last_1m_start is not None:
        last_end = pd.Timestamp(last_1m_start) + pd.Timedelta(minutes=1)
        if (pd.Timestamp(now) - last_end).total_seconds() > cfg.max_stale_seconds:
            return reject("stale")
    if not (cfg.entry_start <= now.time() <= cfg.entry_end):
        return reject("outside_window")
    if quote is not None:
        bid, ask = quote
        mid = (bid + ask) / 2.0
        if mid <= 0 or (ask - bid) / mid > cfg.max_spread + 1e-12:
            return reject("spread")

    b5 = completed(bars_5m, 5, now)
    b15 = completed(bars_15m, 15, now)
    if len(b5) == 0 or len(b15) == 0:
        return reject("no_bars")

    prev_close, median_daily = _daily_ranges(b15, now)
    reading = regimes.classify(b15, now.date(), prev_close, median_daily, cfg)
    if reading.abstain:
        return reading.name, [
            Rejection(stock, now, None, "regime_abstain", f"{reading.name}:{reading.reason}")
        ]

    view = setups.make_view(b5, cfg)
    structure = build_structure(view.o, view.h, view.low, view.c, view.atr, view.n - 1, cfg)
    results = setups.setup_for_regime(view, structure, reading.name, cfg)

    out: list[Signal | Rejection] = []
    for name in ("S1", "S2", "S3"):
        if name not in results:
            continue
        res = results[name]
        if isinstance(res, setups.Reject):
            out.append(Rejection(stock, now, name, res.reason, res.detail))
            continue
        finished = setups.finish(res, view, structure, cfg, stock, now)
        if isinstance(finished, Rejection):
            out.append(finished)
            continue
        sz = size_position(finished.entry_reference, finished.stop, cfg)
        if sz.reason is not None:
            out.append(Rejection(stock, now, name, sz.reason, f"qty={sz.qty}"))
            continue
        rr_net = net_reward_risk(
            finished.entry_reference,
            finished.stop,
            finished.target,
            finished.side,
            sz.cost_per_share,
        )
        if rr_net < cfg.min_rr_net - 1e-9:
            out.append(Rejection(stock, now, name, "rr_after_costs", f"rr_net={rr_net:.2f}"))
            continue
        out.append(
            Signal(
                stock=finished.stock,
                time=finished.time,
                side=finished.side,
                setup=finished.setup,
                entry_reference=finished.entry_reference,
                stop=finished.stop,
                target=finished.target,
                rr_gross=finished.rr_gross,
                reasons=finished.reasons + (f"regime={reading.name}",),
                expires_at=finished.expires_at,
                rr_net=float(rr_net),
                qty=sz.qty,
                cost_per_share=float(sz.cost_per_share),
            )
        )
    if not out:
        out.append(Rejection(stock, now, None, "no_setup"))
    return reading.name, out


def evaluate(
    stock: str,
    bars_5m: pd.DataFrame,
    bars_15m: pd.DataFrame,
    now: datetime,
    cfg: FrameworkConfig,
    *,
    last_1m_start: datetime | None = None,
    quote: tuple[float, float] | None = None,
) -> list[Signal | Rejection]:
    """Signals and rejections for one stock at decision time now.

    bars_5m and bars_15m are start-labelled bars (see resample). Only bars that
    ended by now are used. last_1m_start is the start of the newest 1-minute bar
    seen by the caller, for the staleness rule; quote is (bid, ask) when a live
    or Sandbox quote is available, for the spread rule.
    """
    return _evaluate(stock, bars_5m, bars_15m, now, cfg, last_1m_start, quote)[1]


def prepare(bars_1m: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame]:
    """5-minute and 15-minute bars from a 1-minute frame."""
    return resample(bars_1m, 5), resample(bars_1m, 15)


def scan(
    universe: Mapping[str, pd.DataFrame],
    now: datetime,
    cfg: FrameworkConfig,
    open_positions: Sequence[str] = (),
) -> ScanResult:
    """Evaluate every stock with the same config and rank the signals.

    Stocks are visited in sorted order, so the result does not depend on dict
    order. When cfg.max_positions is reached, no stock is evaluated and each
    gets a max_positions rejection. Signals are ranked by net reward to risk
    after costs, then by setup priority (S1, S3, S2), then by symbol.
    """
    signals: list[Signal] = []
    rejections: list[Rejection] = []
    log: list[dict[str, str]] = []
    blocked = len(open_positions) >= cfg.max_positions
    for stock in sorted(universe):
        bars = universe[stock]
        if blocked:
            rejections.append(Rejection(stock, now, None, "max_positions"))
            log.append(
                {"stock": stock, "regime": "-", "status": "rejected", "reason": "max_positions"}
            )
            continue
        elig = eligibility(bars, now, cfg)
        if elig is not None:
            rejections.append(Rejection(stock, now, None, elig))
            log.append({"stock": stock, "regime": "-", "status": "rejected", "reason": elig})
            continue
        seen = bars[bars.index < pd.Timestamp(now)]
        last_start = seen.index[-1].to_pydatetime() if len(seen) else None
        b5, b15 = prepare(bars[bars.index < pd.Timestamp(now)])
        regime, results = _evaluate(stock, b5, b15, now, cfg, last_start, None)
        found = [r for r in results if isinstance(r, Signal)]
        if found:
            signals.extend(found)
            log.append(
                {"stock": stock, "regime": regime, "status": "qualified", "reason": found[0].setup}
            )
        else:
            first = results[0]
            rejections.extend(r for r in results if isinstance(r, Rejection))
            log.append(
                {"stock": stock, "regime": regime, "status": "rejected", "reason": first.reason}
            )

    ranked = sorted(
        signals,
        key=lambda s: (-(s.rr_net or 0.0), SETUP_PRIORITY.get(s.setup, 9), s.stock),
    )
    return ScanResult(tuple(ranked), tuple(rejections), tuple(log))


__all__ = ["ScanResult", "resample", "completed", "eligibility", "evaluate", "prepare", "scan"]
