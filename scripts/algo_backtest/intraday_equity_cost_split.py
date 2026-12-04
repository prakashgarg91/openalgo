"""Descriptive split of the intraday equity results into gross move, charges and slippage (read only; no new trial).

Reuses the frozen engine on window B only and tallies, per rule, how much of the loss is charges and slippage versus the
rule's own gross result at zero slippage. It tunes nothing and reports nothing that could promote a rule.

    uv run python -m scripts.algo_backtest.intraday_equity_cost_split
"""

import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from scripts.algo_backtest import intraday_equity_study as st  # noqa: E402
from scripts.algo_backtest.intraday_framework_backtest import DATA_DIR, UNIVERSE, load_frame  # noqa: E402


def main() -> int:
    cols = ["rule", "gross", "charges", "net", "qty"]
    base, no_slip = [], []
    original = st.SLIP
    for sym in UNIVERSE:
        frame, _ = load_frame(DATA_DIR / f"{sym}.csv.gz")
        st.SLIP = original
        base += [
            {k: t[k] for k in cols}
            for t in st.trades_for_stock(frame, sym, *st.WINDOW_B)
        ]
        st.SLIP = 0.0
        no_slip += [
            {k: t[k] for k in cols}
            for t in st.trades_for_stock(frame, sym, *st.WINDOW_B)
        ]
    st.SLIP = original
    a, b = pd.DataFrame(base), pd.DataFrame(no_slip)
    for rule in st.RULES:
        ra, rb = a[a["rule"] == rule], b[b["rule"] == rule]
        n = len(ra)
        print(
            f"{rule} window B, {n} trades: gross with slippage {ra['gross'].mean():.1f} a trade; "
            f"gross with zero slippage {rb['gross'].mean():.1f}; charges {ra['charges'].mean():.1f}; "
            f"net {ra['net'].mean():.1f}; net with zero slippage and zero charges would be {rb['gross'].mean():.1f}"
        )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
