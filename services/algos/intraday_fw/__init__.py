"""Multi-instrument intraday framework, Stage 2 signal engine.

Signal-only and pure: no network, no broker calls, no orders. The contract is
docs/algos/intraday-framework-spec-2026-11.md. Modules map to spec sections:

- config: all thresholds and the owner's limits (sections 1, 3 to 11)
- indicators: openalgo.ta wrappers and a session VWAP (section 9)
- structure: swings, levels, supply and demand zones (section 7)
- patterns: candle patterns (section 8)
- regimes: trend, range, volatile and undefined (section 5)
- setups: S1, S2, S3, conflict veto, finish, exits (sections 6, 10)
- sizing: quantity, MIS charges, caps (section 11)
- signals: resampling, eligibility, evaluate and scan (sections 3, 4)
"""

from .config import FrameworkConfig

__all__ = ["FrameworkConfig"]
