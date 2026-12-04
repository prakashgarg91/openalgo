"""Registered minute lead-lag study. Reads historical files and never places orders.

Usage: python scripts/algo_backtest/lead_lag_study.py <openalgo-data-repo>
"""

from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.stats import spearmanr

STOCKS = (
    "RELIANCE",
    "HDFCBANK",
    "ICICIBANK",
    "INFY",
    "TCS",
    "SBIN",
    "AXISBANK",
    "ITC",
    "LT",
    "BHEL",
    "TATASTEEL",
)
LEADERS = ("NIFTY", "BANKNIFTY", "NIFTYIT", "INDIAVIX")
FEATURES = tuple(f"f{i}" for i in range(1, 9))
HORIZONS = (5, 15)
SEED = 20261130
CAPITAL = 25_000.0
BUCKETS = (
    ("09:30-11:00", "09:30", "11:00"),
    ("11:00-13:30", "11:00", "13:30"),
    ("13:30-15:00", "13:30", "15:01"),
)


def build_features(
    bars: pd.DataFrame, sp_daily: pd.DataFrame, vix_daily: pd.DataFrame
) -> pd.DataFrame:
    """Build causal f1..f8 on already timestamp-aligned stock/leader bars.

    Required columns: timestamp, stock, close, NIFTY, BANKNIFTY, NIFTYIT,
    INDIAVIX. Values are returns divided by each stock's prior-only scale.
    """
    required = {"timestamp", "stock", "close", *LEADERS}
    missing = required - set(bars.columns)
    if missing:
        raise ValueError(f"bars missing columns: {sorted(missing)}")
    out = bars.copy()
    out["timestamp"] = pd.to_datetime(out["timestamp"])
    out["day"] = out["timestamp"].dt.normalize()
    out = out.sort_values(["stock", "timestamp"]).reset_index(drop=True)
    raw_names = ["f1", "f2", "f3", "f4", "f5", "f6"]
    sources = ["NIFTY", "BANKNIFTY", "NIFTYIT", "INDIAVIX", "close"]
    for name, source in zip(raw_names[:5], sources, strict=True):
        prev = out.groupby(["stock", "day"], sort=False)[source].shift(5)
        out[name] = out[source].div(prev).sub(1.0)
    out["f6"] = out["f5"] - out["f1"]

    # Prior 20 sessions only; the scale pools five-minute returns over those sessions.
    sigmas: dict[tuple[str, pd.Timestamp], float] = {}
    for stock, sf in out.groupby("stock", sort=False):
        days = list(pd.unique(sf["day"]))
        daily_returns: dict[pd.Timestamp, np.ndarray] = {}
        for day, df in sf.groupby("day", sort=False):
            closes = df["close"].astype(float)
            daily_returns[day] = (closes.div(closes.shift(5)).sub(1.0).dropna()).to_numpy()
        for i, day in enumerate(days):
            history = [daily_returns[d] for d in days[max(0, i - 20) : i]]
            vals = np.concatenate(history) if history else np.array([], dtype=float)
            sigmas[(stock, day)] = float(np.std(vals, ddof=1)) if len(vals) > 1 else np.nan
    out["vol_scale"] = [sigmas.get((s, d), np.nan) for s, d in zip(out.stock, out.day, strict=True)]
    for name in raw_names:
        out[name] = out[name] / out["vol_scale"]

    sp = _daily_changes(sp_daily, "timestamp_utc")
    sp_dates = list(sp.index)
    sp_values = sp.to_dict()
    f7_by_day = {}
    for day in pd.unique(out.day):
        prior = [d for d in sp_dates if d < day]
        f7_by_day[day] = sp_values[prior[-1]] if prior else np.nan
    out["f7"] = out["day"].map(f7_by_day) / out["vol_scale"]

    vix = _daily_close_series(vix_daily, "timestamp_utc")
    vix_dates = list(vix.index)
    f8_by_day = {}
    for day in pd.unique(out.day):
        prior = [d for d in vix_dates if d < day]
        if not prior:
            f8_by_day[day] = np.nan
            continue
        j = vix_dates.index(prior[-1])
        trailing = vix.iloc[max(0, j - 60) : j]
        f8_by_day[day] = float(vix.iloc[j] > trailing.median()) if len(trailing) else np.nan
    out["f8"] = out["day"].map(f8_by_day)
    return out


def _daily_close_series(frame: pd.DataFrame, date_col: str) -> pd.Series:
    raw = frame.copy()
    if date_col not in raw:
        date_col = "timestamp"
    stamps = pd.to_datetime(raw[date_col], utc=True, errors="coerce")
    # Daily source dates are compared by their UTC calendar date to the naive India session date.
    raw["_day"] = stamps.dt.tz_convert("UTC").dt.tz_localize(None).dt.normalize()
    return (
        raw.dropna(subset=["_day", "close"])
        .groupby("_day")["close"]
        .last()
        .astype(float)
        .sort_index()
    )


def _daily_changes(frame: pd.DataFrame, date_col: str) -> pd.Series:
    close = _daily_close_series(frame, date_col)
    return close.pct_change()


def build_targets(bars: pd.DataFrame, horizons: tuple[int, ...] = HORIZONS) -> pd.DataFrame:
    """Build same-day forward returns divided by the attached prior-only vol_scale."""
    out = bars.copy().sort_values(["stock", "timestamp"]).reset_index(drop=True)
    grouped = out.groupby(["stock", "day"], sort=False)["close"]
    for h in horizons:
        future = grouped.shift(-h)
        out[f"y{h}"] = (future / out["close"] - 1.0) / out["vol_scale"]
    return out


def standardize_features(
    train: pd.DataFrame, test: pd.DataFrame
) -> tuple[pd.DataFrame, pd.DataFrame, pd.Series, pd.Series]:
    mean = train.loc[:, FEATURES].mean()
    std = train.loc[:, FEATURES].std(ddof=0).replace(0.0, 1.0)
    return (train.loc[:, FEATURES] - mean) / std, (test.loc[:, FEATURES] - mean) / std, mean, std


def ridge_fit(x: np.ndarray, y: np.ndarray, alpha: float = 1.0) -> np.ndarray:
    """No-intercept ridge regression with fixed L2 penalty."""
    x, y = np.asarray(x, dtype=float), np.asarray(y, dtype=float)
    return np.linalg.solve(x.T @ x + alpha * np.eye(x.shape[1]), x.T @ y)


def information_coefficient(prediction: np.ndarray, target: np.ndarray) -> float:
    p, y = np.asarray(prediction, dtype=float), np.asarray(target, dtype=float)
    ok = np.isfinite(p) & np.isfinite(y)
    if ok.sum() < 2 or np.ptp(p[ok]) == 0 or np.ptp(y[ok]) == 0:
        return float("nan")
    return float(spearmanr(p[ok], y[ok]).statistic)


def bootstrap_ic(
    prediction: np.ndarray,
    target: np.ndarray,
    days: np.ndarray,
    draws: int = 100,
    seed: int = SEED,
) -> tuple[float, float]:
    """Percentile CI from resampling whole day clusters, keeping within-day rows together."""
    p, y, d = np.asarray(prediction), np.asarray(target), np.asarray(days)
    unique = np.unique(d)
    if len(unique) < 2:
        return float("nan"), float("nan")
    groups = {day: np.flatnonzero(d == day) for day in unique}
    rng = np.random.default_rng(seed)
    values = []
    for _ in range(draws):
        chosen = rng.choice(unique, len(unique), replace=True)
        idx = np.concatenate([groups[day] for day in chosen])
        values.append(information_coefficient(p[idx], y[idx]))
    vals = np.asarray(values)
    vals = vals[np.isfinite(vals)]
    return tuple(np.quantile(vals, [0.025, 0.975])) if len(vals) else (float("nan"), float("nan"))


def leg_charges(turnover: float, side: str, multiplier: float = 1.0) -> float:
    """MIS charges on one leg; side is 'buy' or 'sell'."""
    brokerage = min(20.0, turnover * 0.0005)
    exchange = turnover * 0.0000297
    sebi = turnover * 0.000001
    stt = turnover * 0.00025 if side == "sell" else 0.0
    stamp = turnover * 0.00003 if side == "buy" else 0.0
    gst = 0.18 * (brokerage + exchange)
    return multiplier * (brokerage + exchange + sebi + stt + stamp + gst)


def round_trip_charges(turn_value: float, multiplier: float = 1.0) -> float:
    return leg_charges(turn_value, "buy", multiplier) + leg_charges(turn_value, "sell", multiplier)


def trade_simulation_reference(
    frame: pd.DataFrame,
    prediction: np.ndarray,
    horizon: int,
    threshold: float,
    charge_multiplier: float = 1.0,
    random_signs: np.ndarray | None = None,
) -> pd.DataFrame:
    """One stock position at a time; fills at bar close with adverse 0.03% slippage/side."""
    data = frame.reset_index(drop=True).copy()
    data["_pred"] = np.asarray(prediction)
    if random_signs is not None:
        data["_side"] = np.asarray(random_signs, dtype=int)
    else:
        data["_side"] = np.sign(data["_pred"]).astype(int)
    trades = []
    for stock, sf in data.groupby("stock", sort=False):
        sf = sf.sort_values("timestamp").reset_index(drop=True)
        i = 0
        while i < len(sf):
            row = sf.iloc[i]
            ts = pd.Timestamp(row.timestamp)
            if (
                ts.time() < pd.Timestamp("09:30").time()
                or ts.time() > pd.Timestamp("15:00").time()
                or abs(float(row["_pred"])) <= threshold
            ):
                i += 1
                continue
            side = int(row._side)
            if side == 0:
                i += 1
                continue
            day = pd.Timestamp(row.day)
            desired = ts + pd.Timedelta(minutes=horizon)
            latest = day + pd.Timedelta(hours=15, minutes=15)
            exit_ts = min(desired, latest)
            exits = sf.index[(sf.index > i) & (sf.timestamp <= exit_ts)]
            if len(exits) == 0:
                i += 1
                continue
            j = (
                int(exits[-1])
                if pd.Timestamp(sf.loc[exits[-1], "timestamp"]) < desired
                else int(exits[0])
            )
            # Use the bar exactly at target time when available; otherwise last bar before 15:15.
            exact = sf.index[(sf.index > i) & (sf.timestamp == exit_ts)]
            if len(exact):
                j = int(exact[0])
            exit_row = sf.iloc[j]
            entry = float(row.close)
            exit_price = float(exit_row.close)
            qty = max(1, int(CAPITAL // entry))
            fill_in = entry * (1.0 + 0.0003 * side)
            fill_out = exit_price * (1.0 - 0.0003 * side)
            gross = (fill_out - fill_in) * qty * side
            entry_side, exit_side = ("buy", "sell") if side > 0 else ("sell", "buy")
            charge = leg_charges(qty * fill_in, entry_side, charge_multiplier) + leg_charges(
                qty * fill_out, exit_side, charge_multiplier
            )
            trades.append(
                {
                    "stock": stock,
                    "day": day,
                    "entry_time": ts,
                    "exit_time": pd.Timestamp(exit_row.timestamp),
                    "side": side,
                    "quantity": qty,
                    "gross": gross,
                    "charges": charge,
                    "net": gross - charge,
                }
            )
            i = j + 1
    return pd.DataFrame(
        trades,
        columns=[
            "stock",
            "day",
            "entry_time",
            "exit_time",
            "side",
            "quantity",
            "gross",
            "charges",
            "net",
        ],
    )


def trade_simulation(
    frame: pd.DataFrame,
    prediction: np.ndarray,
    horizon: int,
    threshold: float,
    charge_multiplier: float = 1.0,
    random_signs: np.ndarray | None = None,
) -> pd.DataFrame:
    """Same trades as trade_simulation_reference (pinned equal by a test), on numpy arrays.

    One stock position at a time; fills at bar close with adverse 0.03 percent slippage a side.
    Added 4 Dec 2026 only to make the run finish: the reference rescans the frame for every row.
    """
    data = frame.reset_index(drop=True).copy()
    data["_pred"] = np.asarray(prediction)
    if random_signs is not None:
        data["_side"] = np.asarray(random_signs, dtype=int)
    else:
        data["_side"] = np.sign(data["_pred"]).astype(int)
    lo = pd.Timestamp("2000-01-01 09:30").value % 86_400_000_000_000
    hi = pd.Timestamp("2000-01-01 15:00").value % 86_400_000_000_000
    day_ns = 86_400_000_000_000
    horizon_ns = int(horizon) * 60_000_000_000
    latest_off = (15 * 60 + 15) * 60_000_000_000
    trades = []
    for stock, sf in data.groupby("stock", sort=False):
        sf = sf.sort_values("timestamp").reset_index(drop=True)
        ts = sf["timestamp"].to_numpy("datetime64[ns]").astype(np.int64)
        dy = pd.to_datetime(sf["day"]).to_numpy("datetime64[ns]").astype(np.int64)
        close = sf["close"].to_numpy(float)
        pred = sf["_pred"].to_numpy(float)
        side_arr = sf["_side"].to_numpy(int)
        tod = ts % day_ns
        ok = (tod >= lo) & (tod <= hi) & (np.abs(pred) > threshold) & (side_arr != 0)
        cand = np.flatnonzero(ok)
        n = len(sf)
        k = 0
        while k < len(cand):
            i = int(cand[k])
            desired = ts[i] + horizon_ns
            exit_ts = min(desired, dy[i] + latest_off)
            last = int(np.searchsorted(ts, exit_ts, side="right")) - 1
            if last <= i:
                k += 1
                continue
            pos = int(np.searchsorted(ts, exit_ts, side="left"))
            j = pos if (pos > i and pos < n and ts[pos] == exit_ts) else last
            side = int(side_arr[i])
            entry = float(close[i])
            exit_price = float(close[j])
            qty = max(1, int(CAPITAL // entry))
            fill_in = entry * (1.0 + 0.0003 * side)
            fill_out = exit_price * (1.0 - 0.0003 * side)
            gross = (fill_out - fill_in) * qty * side
            entry_side, exit_side = ("buy", "sell") if side > 0 else ("sell", "buy")
            charge = leg_charges(qty * fill_in, entry_side, charge_multiplier) + leg_charges(
                qty * fill_out, exit_side, charge_multiplier
            )
            trades.append(
                {
                    "stock": stock,
                    "day": pd.Timestamp(dy[i]),
                    "entry_time": pd.Timestamp(ts[i]),
                    "exit_time": pd.Timestamp(ts[j]),
                    "side": side,
                    "quantity": qty,
                    "gross": gross,
                    "charges": charge,
                    "net": gross - charge,
                }
            )
            k = int(np.searchsorted(cand, j + 1, side="left"))
    return pd.DataFrame(
        trades,
        columns=[
            "stock",
            "day",
            "entry_time",
            "exit_time",
            "side",
            "quantity",
            "gross",
            "charges",
            "net",
        ],
    )


def day_t_stat(trades: pd.DataFrame, days: pd.Index | None = None) -> float:
    daily = trades.groupby("day")["net"].sum() if len(trades) else pd.Series(dtype=float)
    if days is not None:
        daily = daily.reindex(days, fill_value=0.0)
    if len(daily) < 2 or daily.std(ddof=1) == 0:
        return float("nan")
    return float(daily.mean() / daily.std(ddof=1) * np.sqrt(len(daily)))


def deepest_fall(trades: pd.DataFrame, days: pd.Index | None = None) -> float:
    daily = trades.groupby("day")["net"].sum() if len(trades) else pd.Series(dtype=float)
    if days is not None:
        daily = daily.reindex(days, fill_value=0.0)
    curve = np.r_[0.0, daily.cumsum().to_numpy()]
    return float(np.max(np.maximum.accumulate(curve) - curve)) if len(curve) else 0.0


def _load_bars(repo: Path) -> pd.DataFrame:
    frames = {}
    for symbol in LEADERS:
        path = repo / "index_1m" / f"{symbol}.csv.gz"
        if symbol == "NIFTY" and not path.exists():
            old = repo / "index" / "nifty_1m.csv"
            if old.exists():
                path = old
        if not path.exists():
            raise FileNotFoundError(path)
        f = pd.read_csv(path, parse_dates=["timestamp"])
        frames[symbol] = f[["timestamp", "close"]].rename(columns={"close": symbol})
    leaders = frames[LEADERS[0]]
    for symbol in LEADERS[1:]:
        leaders = leaders.merge(frames[symbol], on="timestamp", how="inner")
    stocks = []
    for symbol in STOCKS:
        path = repo / "equity_1m" / f"{symbol}.csv.gz"
        f = pd.read_csv(path, parse_dates=["timestamp"])
        f = f.merge(leaders, on="timestamp", how="inner")
        f["stock"] = symbol
        stocks.append(f)
    out = pd.concat(stocks, ignore_index=True)
    times = out.timestamp.dt.time
    out = out[
        (out.timestamp.dt.dayofweek < 5)
        & (times >= pd.Timestamp("09:15").time())
        & (times <= pd.Timestamp("15:29").time())
    ]
    out["day"] = out.timestamp.dt.normalize()
    counts = out.groupby(["stock", "day"]).size()
    keep = counts[counts >= 300].index
    keep_set = set(keep)
    out = out.loc[[(stock, day) in keep_set for stock, day in zip(out.stock, out.day, strict=True)]]
    return out.sort_values(["stock", "timestamp"]).reset_index(drop=True)


def _evaluate(
    window: pd.DataFrame, pred: np.ndarray, target: str, horizon: int, threshold: float
) -> tuple[dict, pd.DataFrame]:
    trades = trade_simulation(window, pred, horizon, threshold)
    doubled = trade_simulation(window, pred, horizon, threshold, charge_multiplier=2.0)
    days = pd.Index(pd.unique(window.day))
    result = {
        "trades": len(trades),
        "net": float(trades.net.sum()),
        "net_doubled": float(doubled.net.sum()),
        "mean_net": float(trades.net.mean()) if len(trades) else float("nan"),
        "day_t": day_t_stat(trades, days),
        "deepest_fall": deepest_fall(trades, days),
    }
    return result, trades


def run(repo: Path) -> None:
    bars = _load_bars(repo)
    sp = pd.read_csv(repo / "context" / "daily" / "_GSPC.csv")
    vix = pd.read_csv(repo / "context" / "daily" / "_INDIAVIX.csv")
    features = build_features(bars, sp, vix)
    data = build_targets(features)
    times = data.timestamp.dt.time
    eligible = (times >= pd.Timestamp("09:30").time()) & (times <= pd.Timestamp("15:00").time())
    data = data.loc[eligible].dropna(subset=[*FEATURES, "y5", "y15"]).reset_index(drop=True)
    in_a = (data.day >= pd.Timestamp("2022-01-03")) & (data.day <= pd.Timestamp("2024-12-31"))
    in_b = (data.day >= pd.Timestamp("2025-01-02")) & (data.day <= pd.Timestamp("2026-11-27"))
    a, b = data.loc[in_a].copy(), data.loc[in_b].copy()
    za, zb, _, _ = standardize_features(a, b)
    for h in HORIZONS:
        target = f"y{h}"
        coef = ridge_fit(za.to_numpy(), a[target].to_numpy(), 1.0)
        pa, pb = za.to_numpy() @ coef, zb.to_numpy() @ coef
        threshold = float(np.quantile(np.abs(pa), 0.95))
        print(f"\nHORIZON {h}m | threshold(A abs prediction)={threshold:.6g}")
        print(
            "Ridge weights: "
            + ", ".join(f"{n}={v:.8g}" for n, v in zip(FEATURES, coef, strict=True))
        )
        for name, window, pred in (("A", a, pa), ("B", b, pb)):
            ci = bootstrap_ic(pred, window[target].to_numpy(), window.day.to_numpy())
            print(
                f"{name}: IC={information_coefficient(pred, window[target].to_numpy()):.5f} CI=[{ci[0]:.5f},{ci[1]:.5f}]"
            )
            for label, start, end in BUCKETS:
                mask = (window.timestamp.dt.strftime("%H:%M") >= start) & (
                    window.timestamp.dt.strftime("%H:%M") < end
                )
                sub = window.loc[mask]
                print(
                    f"  {label}: IC={information_coefficient(pred[mask.to_numpy()], sub[target].to_numpy()):.5f} CI={bootstrap_ic(pred[mask.to_numpy()], sub[target].to_numpy(), sub.day.to_numpy())}"
                )
            metrics, trades = _evaluate(window, pred, target, h, threshold)
            rngs = []
            entry_mask = (
                (window.timestamp.dt.strftime("%H:%M") >= "09:30")
                & (window.timestamp.dt.strftime("%H:%M") <= "15:00")
                & (np.abs(pred) > threshold)
            )
            for seed in range(1, 201):
                signs = np.sign(pred).astype(int).copy()
                gen = np.random.default_rng(seed)
                signs[entry_mask.to_numpy()] = gen.choice(np.array([-1, 1]), int(entry_mask.sum()))
                rnd = trade_simulation(window, pred, h, threshold, random_signs=signs)
                rngs.append(float(rnd.net.sum()))
            p95 = float(np.quantile(rngs, 0.95))
            metrics["random_p95"] = p95
            print(
                f"  {name} trades={metrics['trades']} net={metrics['net']:.2f} doubled={metrics['net_doubled']:.2f} mean/trade={metrics['mean_net']:.2f} day_t={metrics['day_t']:.3f} deepest_fall={metrics['deepest_fall']:.2f} random_p95={p95:.2f}"
            )
        # Single-feature leader IC table on A and B, including stock-relative feature f6.
        for name, window in (("A", a), ("B", b)):
            print(
                f"Leader-alone IC {name}: "
                + ", ".join(
                    f"{f} y5={information_coefficient(window[f].to_numpy(), window.y5.to_numpy()):.5f}/y15={information_coefficient(window[f].to_numpy(), window.y15.to_numpy()):.5f}"
                    for f in FEATURES
                )
            )
        m_a, _ = _evaluate(a, pa, target, h, threshold)
        m_b, _ = _evaluate(b, pb, target, h, threshold)
        ic_a, ic_b = (
            information_coefficient(pa, a[target].to_numpy()),
            information_coefficient(pb, b[target].to_numpy()),
        )
        ci_b = bootstrap_ic(pb, b[target].to_numpy(), b.day.to_numpy())
        failures = []
        for condition, label in (
            (m_b["trades"] >= 300, "B trades >= 300"),
            (m_b["net"] > 0, "B realistic net > 0"),
            (m_b["net_doubled"] > 0, "B doubled net > 0"),
            (m_b["mean_net"] >= 25, "B mean net/trade >= Rs 25"),
            (m_b["day_t"] >= 2.0, "B day-level t >= 2.0"),
            (
                ic_b > 0 and np.sign(ic_b) == np.sign(ic_a) and ic_b >= 0.02,
                "B IC positive, same sign as A, >= 0.02",
            ),
            (ci_b[0] > 0, "B IC confidence interval above zero"),
            (m_a["net"] > 0, "A realistic net > 0"),
            (m_b["deepest_fall"] < 2500, "B deepest fall < Rs 2,500"),
            (m_b["net"] > p95, "B net beats random-sign 95th percentile"),
        ):
            if not condition:
                failures.append(label)
        print(f"PASS (h{h})" if not failures else f"FAIL (h{h}): " + "; ".join(failures))


def main() -> int:
    if len(sys.argv) != 2:
        print("Usage: lead_lag_study.py <openalgo-data-repo>", file=sys.stderr)
        return 2
    run(Path(sys.argv[1]))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
