"""Position sizing, MIS charges and risk caps (spec section 11).

Charges (Indian equity, intraday MIS, per leg on turnover = price x quantity):
- brokerage: the lower of Rs 20 and 0.05 percent, per leg;
- exchange transaction charge: 0.00297 percent, per leg;
- SEBI fee: Rs 10 per crore, per leg;
- GST: 18 percent of (brokerage + exchange charge), per leg;
- STT: 0.025 percent on the sell leg only;
- stamp duty: 0.003 percent on the buy leg only.
The cost_multiplier in the config scales charges and slippage together (the
doubled-cost stress). Slippage is 0.03 percent of price per side.

qty = floor(risk_per_trade / (stop distance + cost per share)), where the cost
per share is round-trip charges plus slippage divided by the quantity, iterated
twice starting from floor(risk / stop distance). A quantity below 1 or a
notional above the cap is a skip. The caps (daily loss, consecutive losses,
entries, positions) are pure functions of a DayState supplied by the caller.

Not implemented here, by design: exchange freeze and lot rules and the margin
check. They need the symbol master and the Sandbox, which belong to Stage 4.
"""

from dataclasses import dataclass
from typing import Optional

from .config import FrameworkConfig


@dataclass(frozen=True)
class SizeResult:
    qty: int
    cost_per_share: float | None
    reason: str | None


@dataclass(frozen=True)
class DayState:
    """Running state for one stock on one day, supplied by the caller."""

    realised_pnl: float = 0.0
    open_pnl: float = 0.0
    entries: int = 0
    consecutive_losses: int = 0
    open_positions: int = 0


def leg_charges(turnover: float, side: str, cfg: FrameworkConfig) -> float:
    """Charges for one leg. side is BUY or SELL (STT on sell, stamp on buy)."""
    brokerage = min(cfg.brokerage_cap, cfg.brokerage_rate * turnover)
    exchange = cfg.exchange_rate * turnover
    sebi = cfg.sebi_rate * turnover
    gst = cfg.gst_rate * (brokerage + exchange)
    stt = cfg.stt_sell_rate * turnover if side == "SELL" else 0.0
    stamp = cfg.stamp_buy_rate * turnover if side == "BUY" else 0.0
    return cfg.cost_multiplier * (brokerage + exchange + sebi + gst + stt + stamp)


def round_trip_charges(
    buy_price: float, sell_price: float, qty: int, cfg: FrameworkConfig
) -> float:
    """Total MIS charges for buying qty at buy_price and selling it at sell_price."""
    return leg_charges(qty * buy_price, "BUY", cfg) + leg_charges(qty * sell_price, "SELL", cfg)


def cost_per_share(price: float, qty: int, cfg: FrameworkConfig) -> float:
    """Round-trip charges plus slippage per share, for a round trip at price."""
    if qty < 1:
        raise ValueError("qty must be at least 1")
    charges = round_trip_charges(price, price, qty, cfg)
    slippage = cfg.cost_multiplier * 2.0 * cfg.slippage * price * qty
    return (charges + slippage) / qty


def size_position(entry: float, stop: float, cfg: FrameworkConfig) -> SizeResult:
    """Quantity for a trade with the given reference entry and stop."""
    stop_distance = abs(entry - stop)
    if stop_distance <= 0 or entry <= 0:
        return SizeResult(0, None, "stop_range")
    risk = cfg.risk_per_trade
    q0 = max(1, int(risk // stop_distance))
    q1 = int(risk // (stop_distance + cost_per_share(entry, q0, cfg)))
    q2 = int(risk // (stop_distance + cost_per_share(entry, max(q1, 1), cfg)))
    if q2 < 1:
        return SizeResult(0, None, "qty_zero")
    cps = cost_per_share(entry, q2, cfg)
    if q2 * entry > cfg.max_notional + 1e-9:
        return SizeResult(q2, cps, "notional_cap")
    return SizeResult(q2, cps, None)


def net_reward_risk(entry: float, stop: float, target: float, side: str, cps: float) -> float:
    """Reward to risk after the per-share cost, both sides of the trade charged."""
    direction = 1.0 if side == "BUY" else -1.0
    reward = direction * (target - entry) - cps
    risk = direction * (entry - stop) + cps
    if risk <= 0:
        return 0.0
    return reward / risk


def entry_block_reason(state: DayState, cfg: FrameworkConfig) -> str | None:
    """Caps that stop new entries. None means an entry may be considered."""
    if state.realised_pnl + state.open_pnl <= -cfg.daily_loss_cap + 1e-9:
        return "daily_loss_cap"
    if state.consecutive_losses >= cfg.max_consecutive_losses:
        return "consecutive_losses"
    if state.entries >= cfg.max_entries_per_day:
        return "max_entries"
    if state.open_positions >= cfg.max_positions:
        return "max_positions"
    return None
