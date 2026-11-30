"""Frozen configuration for the intraday framework.

Implements the parameter set of docs/algos/intraday-framework-spec-2026-11.md
(sections 1, 3 to 11). Every threshold is a named field whose default is the
value written in the spec. The owner's money limits (capital, risk per trade,
daily loss cap, one position) are fields too.

Nothing here reads the environment. Changing a value is a change to this file,
made in writing, and the validation reports sensitivity instead of tuning
(section 13). Reason codes returned by the modules are short snake_case words;
they are listed next to the code that produces them.
"""

from dataclasses import dataclass
from datetime import time


@dataclass(frozen=True)
class FrameworkConfig:
    # Section 1 and 11: owner limits.
    capital: float = 25000.0
    risk_per_trade: float = 125.0
    daily_loss_cap: float = 500.0
    max_positions: int = 1
    max_notional: float = 25000.0
    max_entries_per_day: int = 6
    max_consecutive_losses: int = 3

    # Section 1: session times (IST, naive datetimes in this package).
    session_open: time = time(9, 15)
    entry_start: time = time(9, 45)
    entry_end: time = time(13, 30)
    square_off: time = time(15, 15)

    # Section 1 and 10: costs. cost_multiplier 2.0 is the doubled-cost stress.
    slippage: float = 0.0003
    cost_multiplier: float = 1.0
    brokerage_rate: float = 0.0005
    brokerage_cap: float = 20.0
    stt_sell_rate: float = 0.00025
    exchange_rate: float = 0.0000297
    sebi_rate: float = 0.000001  # Rs 10 per crore of turnover
    stamp_buy_rate: float = 0.00003
    gst_rate: float = 0.18

    # Section 3: data quality and liquidity.
    min_bars_prev_session: int = 300
    max_bar_gap_minutes: int = 5
    gap_check_sessions: int = 5
    liquidity_sessions: int = 20
    min_median_volume_5m: float = 10000.0
    min_median_value_5m: float = 2500000.0
    max_spread: float = 0.001
    max_stale_seconds: int = 120

    # Section 5: regimes (15-minute bars).
    atr_period: int = 14
    ema_period: int = 20
    adx_period: int = 14
    adx_trend_min: float = 22.0
    adx_range_max: float = 18.0
    range_window_bars: int = 8
    range_atr_max: float = 3.0
    volatile_atr_pct: float = 0.009
    volatile_day_range_mult: float = 2.5
    volatile_gap_pct: float = 0.015
    median_day_range_sessions: int = 20

    # Section 6: setups (5-minute bars).
    s1_min_pullback: int = 2
    s1_max_pullback: int = 8
    s1_depth_min_atr: float = 0.3
    s1_depth_max_atr: float = 1.5
    s2_probe_atr: float = 0.5
    s2_probe_window_bars: int = 3
    s3_min_consolidation: int = 6
    s3_max_consolidation: int = 20
    s3_consolidation_range_atr: float = 1.2
    s3_breakout_atr: float = 0.2
    s3_retest_atr: float = 0.15
    s3_retest_window: int = 6
    setup_expiry_bars: int = 3
    breakout_volume_mult: float = 1.2
    volume_median_bars: int = 20

    # Section 7: structure.
    swing_k: int = 3
    level_cluster_atr: float = 0.25
    level_widen_atr: float = 0.1
    level_min_swings: int = 2
    zone_base_min_bars: int = 1
    zone_base_max_bars: int = 4
    zone_base_range_atr: float = 0.8
    zone_departure_window: int = 3
    zone_departure_move_atr: float = 1.5
    zone_departure_body_atr: float = 0.7
    zone_max_width_atr: float = 1.2
    zone_expiry_bars: int = 40
    zone_overlap_merge: float = 0.5
    room_mult: float = 1.5

    # Section 8: candle patterns.
    hammer_lower_body: float = 2.0
    hammer_upper_body: float = 0.3
    hammer_body_range: float = 0.1
    hammer_close_share: float = 0.35
    engulf_body_mult: float = 1.2
    doji_body_range: float = 0.1
    spin_body_range: float = 0.3
    spin_shadow_range: float = 0.25
    soldier_body_range: float = 0.5
    soldier_upper_body: float = 0.25
    soldier_move_atr: float = 1.0
    soldier_overext_atr: float = 2.5
    conflict_window_bars: int = 6

    # Section 10: stops and targets.
    stop_buffer_atr: float = 0.1
    target_buffer_atr: float = 0.1
    stop_min_atr: float = 0.3
    stop_max_atr: float = 2.0
    target_r: float = 2.0
    min_rr_net: float = 1.5
    breakeven_r: float = 1.0
