"""One-off: replace the pending 366-367 row of docs/algos/TRIAL_REGISTER.md with the result (idempotent)."""

from pathlib import Path

PATH = Path(__file__).resolve().parents[2] / "docs" / "algos" / "TRIAL_REGISTER.md"
ROW = (
    "| 366-367 | 30 Nov to 4 Dec 2026 | [lead-lag-minute-registration-2026-11.md](lead-lag-minute-registration-2026-11.md), "
    "lead-lag ridge study at 5 and 15 minutes (366 and 367), code frozen at 130606eb6; addenda 2 Dec (100 bootstrap draws) and "
    "4 Dec (faster trade simulation pinned equal by a test) | BOTH FAIL. Five-minute horizon: window B IC 0.0303 (95 percent "
    "range 0.0272 to 0.0338, same sign as window A 0.0465, so the signal holds) but 35,481 trades lost Rs 51.39 each after "
    "charges (net Rs -18.2 lakh, random-sign control about the same). Fifteen-minute horizon: window B IC 0.0109 (below the 0.02 "
    "line), 26,349 trades, Rs -52.15 each. Which leaders matter: the stock's own last 5-minute return (f5, window B IC -0.035) "
    "and its excess over Nifty (f6, -0.031), a short-term reversal; Nifty, Bank Nifty, Nifty IT and India VIX moves alone are "
    "near zero (-0.014 to +0.007). A reversal that small cannot pay Rs 50 of costs on a Rs 25,000 trade. Retired as tested; "
    "output saved to research/lead_lag_2026-12-04.txt in the data repo. Trial count about 367. |"
)


def main() -> int:
    lines = PATH.read_text(encoding="utf-8").split("\n")
    at = [k for k, line in enumerate(lines) if line.startswith("| 366-367 |")]
    if not at:
        return 1
    lines[at[0]] = ROW
    PATH.write_text("\n".join(lines), encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
