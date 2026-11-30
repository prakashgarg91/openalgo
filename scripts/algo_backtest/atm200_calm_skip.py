"""The ATM 200 stress replay with an extra calm-day skip, against the frozen gated rule (read only).

The frozen gated rule (services/algos/atm200_rule.py, width 200, VIX gate at 20, credit floor 5,
target 31 percent, stop 250 percent, 15:00 next-session exit, lot by expiry) is replayed for its
six timing variants by atm200_timing_stress.run. This study adds the one pre-registered skip of
docs/algos/calm-skip-registration-DRAFT-2026-11.md: a day is skipped when the previous session's
India VIX close is below the median of the 60 India VIX closes on the sessions strictly before
that previous session, and nothing is skipped when fewer than 30 closes are available. A skipped
day removes its own trade only; trades in this replay do not depend on each other.

run_calm_skip calls the stress module unchanged, so its "gated" frames are the frozen replay
itself, and splits each variant's trades into the kept (calm-skipped) and removed day sets. For
each variant the report prints the frozen gated summary, the gated-plus-calm-skip summary, and
the trades the skip removes on their own, then the pre-registered stop sign on the combined
e_all run: MET when the calm skip is no better than the frozen rule on both net rupees and net
per trade (the idea is then retired; fewer trades with the same or lower profit is not an
improvement). main() refuses to report unless the gated base reproduces the stress module's
BASE_EXPECTED first.

A counted trial: this script is run once, after review, on the frozen data repo.
"""

import sys
from pathlib import Path

sys.dont_write_bytecode = True

REPO_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO_ROOT))

import pandas as pd  # noqa: E402

from scripts.algo_backtest import atm200_timing_stress as stress  # noqa: E402

DATA_REPO = stress.DATA_REPO
VARIANTS = stress.VARIANTS
WINDOW = 60  # VIX sessions behind the median, fixed by the registration; not searched
MIN_CLOSES = 30  # below this many prior closes the calm rule cannot judge and skips nothing


def trailing_median(vix: pd.Series, session: pd.Timestamp) -> float | None:
    """Median of the closes on the WINDOW VIX sessions strictly before `session`, most recent
    last. Fewer than MIN_CLOSES closes before the session returns None: skip nothing."""
    prior = vix[vix.index < session].sort_index()
    window = prior.iloc[-WINDOW:]
    if len(window) < MIN_CLOSES:
        return None
    return float(window.median())


def calm_days(vix: pd.Series, sessions: list[pd.Timestamp]) -> set[pd.Timestamp]:
    """The sessions the calm rule skips: their previous session's VIX close is below that
    session's trailing median.

    A day whose previous session has no VIX close is never calm: the rule judges a day by that
    close, and the frozen rule's VIX gate already lets a missing VIX through."""
    calm: set[pd.Timestamp] = set()
    for day, prev in zip(sessions[1:], sessions, strict=False):
        vix_prev = vix.get(prev)
        if vix_prev is None or pd.isna(vix_prev):
            continue
        median = trailing_median(vix, prev)
        if median is not None and float(vix_prev) < median:
            calm.add(day)
    return calm


def load_sessions(repo: Path) -> list[pd.Timestamp]:
    """The trading sessions of the stored index data, the same list the stress run walks."""
    idx = (
        pd.read_csv(repo / "index" / "nifty_1m.csv", parse_dates=["timestamp"])
        .set_index("timestamp")
        .sort_index()["close"]
    )
    return sorted(set(idx.index.normalize()))


def split_calm(frame: pd.DataFrame, calm: set[pd.Timestamp]) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Split one variant's trades into (kept, removed): a calm day removes its own trade only."""
    on_calm = frame["date"].isin(calm)
    return frame[~on_calm], frame[on_calm]


def summarize_or_zero(frame: pd.DataFrame) -> dict:
    """stress.summarize, but an empty day set reports zeros instead of raising on missing columns."""
    if frame.empty:
        return {
            "trades": 0,
            "realistic": 0,
            "doubled": 0,
            "mean": float("nan"),
            "t": float("nan"),
            "worst": 0,
            "dd": 0,
        }
    return stress.summarize(frame)


def run_calm_skip(repo: Path) -> dict[str, dict[str, pd.DataFrame]]:
    """The frozen gated stress replay plus the calm skip.

    Returns, per stress variant, the gated frame unchanged ("gated"), the gated frame with the
    calm days removed ("calm_skip") and exactly those removed trades ("calm_skipped")."""
    gated = stress.run(repo)
    vix = stress.zsr.daily(repo, "_INDIAVIX.csv")
    calm = calm_days(vix, load_sessions(repo))
    output: dict[str, dict[str, pd.DataFrame]] = {}
    for name, frame in gated.items():
        kept, removed = split_calm(frame, calm)
        output[name] = {"gated": frame, "calm_skip": kept, "calm_skipped": removed}
    return output


def main() -> int:
    frames = run_calm_skip(DATA_REPO)
    base = stress.summarize(frames["base"]["gated"])
    if (base["trades"], base["realistic"], base["doubled"]) != stress.BASE_EXPECTED:
        print(f"BASE MISMATCH: {base}; expected trades/net/net2x={stress.BASE_EXPECTED}")
        return 1
    summaries: dict[str, dict[str, dict]] = {}
    for name in VARIANTS:
        summaries[name] = {}
        for label in ("gated", "calm_skip"):
            frame = frames[name][label]
            if frame.empty:
                print(f"EMPTY FRAME ({name} {label}): the replay produced no trades")
                return 1
            result = stress.summarize(frame)
            summaries[name][label] = result
            print(
                f"{name} {label}: trades={result['trades']} net_realistic={result['realistic']} "
                f"net_doubled={result['doubled']} mean={result['mean']:.2f} t={result['t']:.3f} "
                f"worst={result['worst']} deepest_fall={result['dd']}"
            )
        removed = summarize_or_zero(frames[name]["calm_skipped"])
        print(
            f"{name} calm_skipped: trades={removed['trades']} net={removed['realistic']} "
            f"mean={removed['mean']:.2f}"
        )
    frozen, calm = summaries["e_all"]["gated"], summaries["e_all"]["calm_skip"]
    met = calm["realistic"] <= frozen["realistic"] and calm["mean"] <= frozen["mean"]
    print(
        f"STOP SIGN: e_all with calm skip net {calm['realistic']} vs frozen rule net "
        f"{frozen['realistic']} (per trade {calm['mean']:.2f} vs {frozen['mean']:.2f}): "
        f"{'MET' if met else 'NOT MET'}"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
