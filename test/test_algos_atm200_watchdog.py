"""The ATM 200 watchdog: a stopped or crashed check reaches a person and an AI agent, once a day."""

import json
from datetime import datetime, timedelta

import pytest

from scripts.algo_backtest import sandbox_bot_atm200 as script
from services.algos import atm200_watchdog as wd

TUE_1100 = datetime(2026, 12, 22, 11, 0)
OPEN = {"status": "open", "sold": "NIFTY29DEC2626000CE"}


def beat_at(when, result="ok"):
    return {"at": when.isoformat(timespec="seconds"), "command": "check", "result": result}


def test_a_held_trade_with_a_late_check_is_reported():
    why = wd.stale_reason(TUE_1100, OPEN, beat_at(TUE_1100 - timedelta(minutes=12)))
    assert why == "the trade is open and the last successful check was 12 minutes ago (10:48)"


def test_a_recent_check_is_quiet():
    assert wd.stale_reason(TUE_1100, OPEN, beat_at(TUE_1100 - timedelta(minutes=7))) is None


def test_no_recorded_check_is_reported_for_a_held_trade():
    assert "no successful check is recorded" in wd.stale_reason(TUE_1100, OPEN, None)


def test_checks_that_keep_being_refused_count_as_stopped():
    good = wd.heartbeat(TUE_1100 - timedelta(minutes=20), "check", "ok")
    refused = wd.heartbeat(TUE_1100 - timedelta(minutes=1), "check", "refused", previous=good)
    assert refused["last_ok"] == good["at"]
    assert wd.stale_reason(TUE_1100, OPEN, refused) == (
        "the trade is open and the last successful check was 20 minutes ago (10:40); "
        "the latest run at 10:59 was refused"
    )


@pytest.mark.parametrize(
    "now, state",
    [
        (TUE_1100, {"status": "closed"}),
        (TUE_1100, {"status": "skipped"}),
        (TUE_1100, {}),
        (datetime(2026, 12, 26, 11, 0), OPEN),  # Saturday
        (datetime(2026, 12, 22, 9, 10), OPEN),  # before the window
        (datetime(2026, 12, 22, 15, 45), OPEN),  # after the window
    ],
)
def test_nothing_held_or_outside_the_window_is_quiet(now, state):
    assert wd.stale_reason(now, state, None) is None


@pytest.mark.parametrize(
    "state",
    [
        {"status": "short_bought_back"},
        {"status": "orphan_hedge"},
        {"status": "entering"},
        {"status": "closed", "inflight": {"purpose": "sell_hedge"}},
        {"status": "open", "needs_attention": "legs differ"},
    ],
)
def test_every_held_or_unsettled_state_counts(state):
    assert wd.is_held(state)


def test_report_goes_to_telegram_and_an_ai_card_once_a_day(tmp_path):
    sent, inbox, said = tmp_path / "sent.json", tmp_path / "inbox", []
    beat = beat_at(TUE_1100 - timedelta(minutes=15))
    assert wd.report_once(
        TUE_1100, "check-stopped", "late", OPEN, beat, sent, inbox, said.append, "Sandbox:"
    )
    assert not wd.report_once(
        TUE_1100, "check-stopped", "late", OPEN, beat, sent, inbox, said.append, "Sandbox:"
    )
    assert len(said) == 1 and said[0].startswith("Sandbox: ATM 200 WATCHDOG: late.")
    cards = list(inbox.glob("*.md"))
    assert [c.name for c in cards] == ["2026-12-22-atm200-check-stopped-1100.md"]
    text = cards[0].read_text(encoding="utf-8")
    assert text.startswith("# Owner request")
    assert "not his own words" in text and "Never place, cancel or modify an order" in text
    assert (
        "Never edit db\\sandbox_bot_atm200\\state.json" in text and "Do not merge to main" in text
    )
    # A new day reports again.
    assert wd.report_once(
        TUE_1100 + timedelta(days=1),
        "check-stopped",
        "late",
        OPEN,
        beat,
        sent,
        inbox,
        said.append,
        "Sandbox:",
    )
    assert len(said) == 2


def test_a_broken_telegram_still_writes_the_card(tmp_path):
    def broken(_):
        raise RuntimeError("bot down")

    assert wd.report_once(
        TUE_1100,
        "check-crash",
        "crashed",
        OPEN,
        None,
        tmp_path / "s.json",
        tmp_path / "in",
        broken,
        "x",
    )
    assert len(list((tmp_path / "in").glob("*.md"))) == 1


def test_the_traceback_reaches_the_card_without_secrets(monkeypatch, tmp_path):
    monkeypatch.setenv("OPENALGO_API_KEY", "abcd1234secretkey")
    try:
        raise ValueError("bad reply for key abcd1234secretkey")
    except ValueError as err:
        beat = wd.heartbeat(TUE_1100, "check", "error", err)
    assert beat["result"] == "error" and beat["error"].startswith("ValueError")
    assert "abcd1234secretkey" not in beat["error"]
    assert "abcd1234secretkey" not in beat["traceback"]
    text = wd.card_text(TUE_1100, "check-crash", "crashed", OPEN, beat)
    assert "ValueError" in text and "abcd1234secretkey" not in text


def test_the_watchdog_command_places_nothing_and_reports_a_stopped_check(monkeypatch, tmp_path):
    state = tmp_path / "bot" / "state.json"
    state.parent.mkdir()
    state.write_text(json.dumps(OPEN), encoding="utf-8")
    (state.parent / "last_check.json").write_text(
        json.dumps(beat_at(TUE_1100 - timedelta(minutes=20)))
    )
    monkeypatch.setenv("ATM200_AI_INBOX", str(tmp_path / "inbox"))
    said = []
    assert script.run_watchdog(state, TUE_1100, said.append, "Sandbox:") == 0
    assert script.run_watchdog(state, TUE_1100, said.append, "Sandbox:") == 0
    assert len(said) == 1 and len(list((tmp_path / "inbox").glob("*.md"))) == 1
    assert json.loads(state.read_text()) == OPEN  # the state file is only read


def test_a_real_check_writes_its_heartbeat_and_a_dry_run_does_not(tmp_path):
    state = tmp_path / "state.json"
    assert script.record_run(state, "check", "ok", dry=True) is None
    assert not (tmp_path / "last_check.json").exists()
    beat = script.record_run(state, "check", "ok", dry=False)
    assert json.loads((tmp_path / "last_check.json").read_text()) == beat
    assert script.record_run(state, "flatten", "ok", dry=False) is None


def test_a_crashed_check_writes_the_ai_card_at_once(monkeypatch, tmp_path):
    state = tmp_path / "state.json"
    state.write_text(json.dumps(OPEN), encoding="utf-8")
    monkeypatch.setenv("ATM200_AI_INBOX", str(tmp_path / "inbox"))
    said = []
    monkeypatch.setattr(script.fa, "notify", said.append)
    try:
        raise KeyError("ltp")
    except KeyError as err:
        beat = script.record_run(state, "check", "error", False, err)
    assert script.report_crash(state, "check", beat, "Sandbox:")
    card = next((tmp_path / "inbox").glob("*-atm200-check-crash-*.md")).read_text(encoding="utf-8")
    assert "KeyError" in card and "the check run crashed" in card
    assert said and "WATCHDOG" in said[0]
