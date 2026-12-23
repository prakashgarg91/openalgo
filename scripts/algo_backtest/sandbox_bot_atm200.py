"""Run the sandbox-mode executor of the ATM 200-point call credit spread against a running OpenAlgo.

It only works while OpenAlgo is in analyzer (sandbox) mode and places no live order. The rule is
services/algos/atm200_rule.py (frozen); the order logic is services/algos/sandbox_bot_atm200.py.
Set OPENALGO_API_KEY (or the Windows user variable of that name) first, and OPENALGO_HOST if OpenAlgo
is not on http://127.0.0.1:5000. The previous India VIX close is read from ATM200_VIX_CSV, which
defaults to D:/Github/openalgo-data/context/daily/_INDIAVIX.csv.

Usage:
    uv run python scripts/algo_backtest/sandbox_bot_atm200.py entry [--dry-run]   # about 10:15 on a trading day
    uv run python scripts/algo_backtest/sandbox_bot_atm200.py check [--dry-run]   # every 5 minutes, 10:20 to 15:00
    uv run python scripts/algo_backtest/sandbox_bot_atm200.py status              # the recorded trade
    uv run python scripts/algo_backtest/sandbox_bot_atm200.py flatten --yes       # by hand, after a stuck trade
    uv run python scripts/algo_backtest/sandbox_bot_atm200.py entry --auto-unwind  # also close a lone hedge at once
    uv run python scripts/algo_backtest/sandbox_bot_atm200.py watchdog             # every 5 minutes, 2 minutes after check

flatten reads the account, buys back the call if it is held short and sells the hedge if it is held
long, at market, in analyzer mode only. It books nothing to trades.csv.

entry --auto-unwind closes a lone hedge without waiting for a person: when the sold call does not
fill after its cancel, the bot settles that cancelled order against the order book first (a fill
that raced the cancel is seen and the trade stands open), then sells what the account holds at
market and books nothing to trades.csv. Without the flag the hedge is left for a person, as before.
The flag works together with --drill.

watchdog places nothing. When a trade is held and no check has succeeded for more than 10 minutes, it
sends a Telegram alert and writes an AI request card to ATM200_AI_INBOX (default the Relay inbox
D:/Github/Relay/duet-inbox/openalgo), once a day. A check or entry that crashes does the same at once.
See services/algos/atm200_watchdog.py.
"""

import json
import os
import sys
import time
from datetime import date, datetime
from datetime import time as clock
from pathlib import Path

import httpx

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(Path(__file__).resolve().parent))
import atm200_signal_log as signal_log  # noqa: E402
import sandbox_bot as s3n  # noqa: E402  (Api, holidays and nearest_expiry, shared with the S3n runner)

from services.algos import atm200_watchdog as watchdog  # noqa: E402
from services.algos import forward_alerts as fa  # noqa: E402
from services.algos import sandbox_bot as sb  # noqa: E402
from services.algos import sandbox_bot_atm200 as bot_mod  # noqa: E402

STATE = ROOT / "db" / "sandbox_bot_atm200" / "state.json"
TRADES = ROOT / "db" / "sandbox_bot_atm200" / "trades.csv"
DRILL_DIR = ROOT / "db" / "sandbox_bot_atm200_drill"
DRILL_STATE = DRILL_DIR / "state.json"
DRILL_TRADES = DRILL_DIR / "trades.csv"
DEFAULT_VIX = Path("D:/Github/openalgo-data/context/daily/_INDIAVIX.csv")


class _Api(s3n.Api):
    """The S3n runner's client, except that a lost reply is ReplyLost and not a refusal.

    The shared client turns a transport failure into Refused, which reads as "nothing was accepted".
    After a lost reply an order may have reached OpenAlgo, so this bot must not treat it that way.
    """

    def post(self, path: str, **payload) -> dict:
        try:
            reply = self.http.post(self.host + path, json={"apikey": self.key, **payload})
            return reply.json()
        except (httpx.HTTPError, ValueError) as err:
            raise bot_mod.ReplyLost(f"OpenAlgo did not answer {path}") from err


def api_key() -> str | None:
    """The key from the environment, or on Windows from the user's environment variables."""
    key = os.getenv("OPENALGO_API_KEY")
    if key or sys.platform != "win32":
        return key
    try:
        import winreg

        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, "Environment") as env:
            value, _ = winreg.QueryValueEx(env, "OPENALGO_API_KEY")
    except OSError:
        return None
    return str(value) or None


#: Exit code for a failure that is not a refusal (a lost reply, a crash). The alert names the command.
TRANSPORT_EXIT = 3


def failure_alert(command: str, why: BaseException, prefix: str = "Sandbox") -> str:
    """The Telegram text for an unexpected failure. It names the command and says what to look at."""
    return (
        f"{prefix}: ATM 200 ERROR during {command} ({type(why).__name__}). The run stopped there. "
        r"Look at the positions and log\errors.jsonl before running again."
    )


def record_run(
    state_path: Path, command: str, result: str, dry: bool, error: BaseException | None = None
) -> dict | None:
    """Write last_check.json beside the state after a real check or entry, for the watchdog to read."""
    if dry or command not in ("check", "entry"):
        return None
    path = state_path.parent / "last_check.json"
    beat = watchdog.heartbeat(datetime.now(), command, result, error, watchdog.read_json(path))
    try:
        watchdog.write_json(path, beat)
    except OSError:
        pass
    return beat


def report_crash(state_path: Path, command: str, beat: dict, prefix: str) -> bool:
    """A crashed check or entry is a code issue: alert once a day and write the AI request card."""
    state = watchdog.read_json(state_path) or {}
    return watchdog.report_once(
        datetime.now(),
        f"{command}-crash",
        f"the {command} run crashed ({beat.get('error', 'unknown error')})",
        state,
        beat,
        state_path.parent / "watchdog_sent.json",
        watchdog.inbox_dir(),
        fa.notify,
        prefix,
    )


def run_watchdog(state_path: Path, now: datetime, notify, prefix: str) -> int:
    """Report a held trade whose check has stopped. Places nothing; exit code 0 either way."""
    state = watchdog.read_json(state_path) or {}
    beat = watchdog.read_json(state_path.parent / "last_check.json")
    why = watchdog.stale_reason(now, state, beat)
    if why is None:
        print("watchdog: nothing to report")
        return 0
    sent = watchdog.report_once(
        now,
        "check-stopped",
        why,
        state,
        beat,
        state_path.parent / "watchdog_sent.json",
        watchdog.inbox_dir(),
        notify,
        prefix,
    )
    print(f"watchdog: {why}" + ("" if sent else " (already reported today)"))
    return 0


def latest_vix(today: date) -> tuple[date, float] | None:
    """The previous session's India VIX close as (its date, close), or None if the file is missing."""
    path = Path(os.getenv("ATM200_VIX_CSV") or DEFAULT_VIX)
    if not path.is_file():
        return None
    closes = signal_log.parse_vix_closes(path.read_text(encoding="utf-8"))
    return signal_log.previous_vix(closes, today)


def main() -> int:
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    command = args[0] if args else ""
    drill = "--drill" in sys.argv
    state_path = DRILL_STATE if drill else STATE
    trades_path = DRILL_TRADES if drill else TRADES
    strategy = "ATM200-drill" if drill else bot_mod.STRATEGY
    alert_prefix = "Sandbox DRILL:" if drill else bot_mod.PREFIX
    strike_offset = 300 if drill else 0
    if command == "status":
        if drill:
            DRILL_DIR.mkdir(parents=True, exist_ok=True)
        recorded = json.loads(state_path.read_text(encoding="utf-8")) if state_path.exists() else {}
        print(json.dumps(recorded, indent=2, default=str))
        return 0
    if command == "watchdog":
        return run_watchdog(state_path, datetime.now(), fa.notify, alert_prefix)
    if command not in ("entry", "check", "flatten"):
        print(__doc__)
        return 1
    if drill:
        DRILL_DIR.mkdir(parents=True, exist_ok=True)
    key = api_key()
    if not key:
        print("Set OPENALGO_API_KEY to your OpenAlgo API key first.")
        return 1
    dry = "--dry-run" in sys.argv
    auto_unwind = "--auto-unwind" in sys.argv
    now = datetime.now()
    if command == "entry" and not dry and "--force" not in sys.argv and not drill:
        if not (clock(10, 10) <= now.time() <= clock(10, 45)):
            print(
                "The entry runs only between 10:10 and 10:45. Use --force to override on purpose."
            )
            return 2
    with httpx.Client(timeout=15.0) as http:
        api = _Api(http, os.getenv("OPENALGO_HOST", "http://127.0.0.1:5000"), key)
        bot = bot_mod.ATM200Bot(
            api,
            state_path,
            trades_path,
            notify=fa.notify,
            sleep=time.sleep,
            strategy=strategy,
            alert_prefix=alert_prefix,
            strike_offset=strike_offset,
            auto_unwind=auto_unwind,
        )
        try:
            if command == "flatten":
                result = bot.flatten(yes="--yes" in sys.argv)
            elif command == "entry":
                holidays = s3n.holidays(api, now.year)
                expiry = s3n.nearest_expiry(api, now.date())
                result = bot.enter_spread(expiry, now, holidays, latest_vix(now.date()), dry)
            else:
                holidays = s3n.holidays(api, now.year)
                result = bot.check_spread(now, holidays, dry)
        except sb.Refused as why:
            record_run(state_path, command, "refused", dry)
            print(str(why))
            return 2
        except Exception as why:  # noqa: BLE001 - a network or other failure must alert, never end silently
            bot_mod.safe_send(
                fa.notify,
                failure_alert(command, why, "Sandbox DRILL" if drill else "Sandbox"),
                alert_prefix,
            )
            beat = record_run(state_path, command, "error", dry, why)
            if beat is not None:
                try:
                    report_crash(state_path, command, beat, alert_prefix)
                except Exception:  # noqa: BLE001 - the Telegram failure alert above has already gone
                    pass
            print(f"{type(why).__name__}: {why}")
            return TRANSPORT_EXIT
    record_run(state_path, command, "ok", dry)
    print(json.dumps(result, indent=2, default=str))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
