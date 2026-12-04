"""One board of every forward (shadow or Sandbox) ledger we run, each judged on its own Rs 1,00,000 (read only).

Reads the ledgers already written by the daily jobs; places no order and changes no ledger:
- ETF ledgers, db/etf_ledger/*_base.csv (own NAV from Rs 1,00,000);
- option shadow ledgers, db/forward_shadow/trades_*.csv and db/forward_s3n/trades_*.csv (net per trade);
- the Zen follow ledger, db/zen_follow/trades_calls.csv, unseen rows only;
- the counted Sandbox bot, db/sandbox_bot_atm200/trades.csv (gross, charges not in that file).

    uv run python -m scripts.algo_backtest.ledger_board [--write]
"""

import sys
from pathlib import Path

import numpy as np
import pandas as pd

REPO = Path(__file__).resolve().parents[2]
CAPITAL = 100000.0


def _fall(daily_net: np.ndarray) -> float:
    curve = np.r_[0.0, np.cumsum(daily_net)]
    return float(np.max(np.maximum.accumulate(curve) - curve))


def etf_rows(folder: Path) -> list[dict]:
    rows = []
    for path in sorted(folder.glob("*_base.csv")):
        if path.name.startswith("hold_"):
            continue
        frame = pd.read_csv(path)
        if frame.empty:
            continue
        nav = frame["nav"].to_numpy(float)
        rows.append(
            {
                "ledger": path.stem.replace("_base", ""),
                "kind": "ETF",
                "since": str(frame["session"].iloc[0]),
                "n": len(frame),
                "net": float(nav[-1] - CAPITAL),
                "fall": _fall(np.diff(np.r_[CAPITAL, nav])),
                "win": float((np.diff(np.r_[CAPITAL, nav]) > 0).mean()),
            }
        )
    return rows


def trade_rows(path: Path, name: str, kind: str, net_col: str, time_col: str, where=None) -> list[dict]:
    if not path.exists():
        return []
    frame = pd.read_csv(path)
    if where is not None:
        frame = frame[where(frame)]
    if frame.empty or net_col not in frame:
        return []
    net = frame[net_col].to_numpy(float)
    return [
        {
            "ledger": name,
            "kind": kind,
            "since": str(frame[time_col].iloc[0])[:10],
            "n": len(frame),
            "net": float(net.sum()),
            "fall": _fall(net),
            "win": float((net > 0).mean()),
        }
    ]


def build(root: Path = REPO) -> pd.DataFrame:
    db = root / "db"
    rows = etf_rows(db / "etf_ledger")
    for p in sorted((db / "forward_shadow").glob("trades_*.csv")):
        rows += trade_rows(p, f"shadow_{p.stem.split('_')[1]}", "Option shadow", "net", "entry")
    for p in sorted((db / "forward_s3n").glob("trades_*.csv")):
        rows += trade_rows(p, f"s3n_{p.stem.split('_')[1]}", "Option shadow", "net", "entry")
    rows += trade_rows(
        db / "zen_follow" / "trades_calls.csv",
        "zen_follow_calls_unseen",
        "Option shadow",
        "net",
        "entry_time",
        where=lambda f: f["unseen"].astype(str).str.lower() == "true",
    )
    rows += trade_rows(
        db / "sandbox_bot_atm200" / "trades.csv",
        "atm200_sandbox_bot",
        "Sandbox",
        "gross_rupees",
        "entry_date",
    )
    board = pd.DataFrame(rows, columns=["ledger", "kind", "since", "n", "net", "fall", "win"])
    if board.empty:
        return board
    board["return_pct"] = board["net"] / CAPITAL * 100.0
    return board.sort_values("net", ascending=False).reset_index(drop=True)


def render(board: pd.DataFrame) -> str:
    if board.empty:
        return "No ledger has a session yet."
    lines = [
        "| Ledger | Kind | Since | Sessions or trades | Net Rs | Return on Rs 1 lakh | Deepest fall Rs | Up share |",
        "| --- | --- | --- | --- | --- | --- | --- | --- |",
    ]
    for r in board.itertuples():
        lines.append(
            f"| {r.ledger} | {r.kind} | {r.since} | {r.n} | {r.net:,.0f} | {r.return_pct:+.2f}% | "
            f"{r.fall:,.0f} | {r.win:.0%} |"
        )
    return "\n".join(lines)


def main(argv: list | None = None) -> int:
    args = sys.argv[1:] if argv is None else argv
    board = build()
    text = render(board)
    print(text)
    if "--write" in args:
        out = REPO / "docs" / "algos" / "ledger-board.md"
        out.write_text(
            "# Ledger board (generated, own Rs 1,00,000 each)\n\n"
            "Forward or Sandbox ledgers only. A short history says little: judge a ledger after "
            "its registered number of trades, never from this table. Option ledgers show net per trade; the "
            "Sandbox bot row is gross (charges are in the recorder).\n\n" + text + "\n",
            encoding="utf-8",
        )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
