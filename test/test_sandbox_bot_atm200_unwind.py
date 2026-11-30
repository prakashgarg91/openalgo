"""The automatic unwind of a lone hedge when the sold call does not fill (the auto_unwind flag)."""

import pytest
import test_algos_sandbox_bot_atm200 as atm_test

from services.algos import sandbox_bot as sb
from services.algos import sandbox_bot_atm200 as atm


@pytest.fixture(autouse=True)
def india_clock(monkeypatch):
    """Every test runs on an India clock, like the base suite."""
    monkeypatch.setattr(atm, "machine_utc_offset", lambda: atm.INDIA_OFFSET, raising=False)


def unwind_bot(root, api, notes):
    """The base test's bot with the automatic unwind switched on."""
    return atm.ATM200Bot(
        api,
        root / "db" / "state.json",
        root / "db" / "trades.csv",
        notify=notes.append,
        wait=10,
        auto_unwind=True,
    )


def placed_pairs(api):
    return [(o["action"], o["symbol"]) for o in atm_test.placed(api)]


def test_the_unwound_state_is_final():
    assert atm.UNWOUND == "unwound_automatically"
    assert atm.UNWOUND not in atm.ACTIVE_ATM  # a later day may enter again
    assert atm.UNWOUND not in atm.FLATTEN_STATES  # a flatten afterwards finds nothing to close


def test_with_the_flag_the_lone_hedge_is_sold_at_market_once_and_booked_nowhere(tmp_path):
    api, notes = atm_test.FakeApi(no_fill=[(atm_test.SOLD, "SELL")]), []
    api.ltp[atm_test.LONG] = 5.0  # the market sale fills a point under the 6.0 entry fill
    b = unwind_bot(tmp_path, api, notes)
    state = b.enter_spread(atm_test.EXPIRY, atm_test.NOW, set(), atm_test.FRESH_VIX)
    hedge_sales = [
        o for o in atm_test.placed(api) if o["action"] == "SELL" and o["symbol"] == atm_test.LONG
    ]
    assert state["status"] == atm.UNWOUND and b.state()["status"] == atm.UNWOUND
    assert [(o["pricetype"], o["quantity"]) for o in hedge_sales] == [("MARKET", atm_test.QTY)]
    assert api.net.get(atm_test.LONG) == 0  # nothing is held after the unwind
    assert not (tmp_path / "db" / "trades.csv").exists()  # the result is not booked
    assert any("did not fill" in n for n in notes)  # the attention alert is kept
    assert sum("points on the hedge" in n for n in notes) == 1  # exactly one unwind alert
    assert "Lost 1.00 points on the hedge" in notes[-1] and "trades.csv" in notes[-1]


def test_without_the_flag_nothing_is_sold_and_the_hedge_is_left_as_today(tmp_path):
    api, notes = atm_test.FakeApi(no_fill=[(atm_test.SOLD, "SELL")]), []
    b = atm_test.bot(tmp_path, api, notes)  # the default: auto_unwind stays off
    state = b.enter_spread(atm_test.EXPIRY, atm_test.NOW, set(), atm_test.FRESH_VIX)
    assert state["status"] == "orphan_hedge" and b.state()["status"] == "orphan_hedge"
    assert b.state()["needs_attention"]
    assert placed_pairs(api) == [("BUY", atm_test.LONG), ("SELL", atm_test.SOLD)]
    assert api.net.get(atm_test.LONG) == atm_test.QTY  # the hedge is still held


class LateFillApi(atm_test.FakeApi):
    """The short's fill races the cancel: the settle reads cancelled, the order book then shows
    the fill and the position, the way a late fill lands after the status endpoint said cancelled."""

    def __init__(self):
        super().__init__(no_fill=[(atm_test.SOLD, "SELL")])
        self.late = False

    def post(self, path, **p):
        if path == "/api/v1/orderbook":
            self.late = True  # the fill reaches the book before the reconcile reads it
        return super().post(path, **p)

    def _status(self, oid):
        order = self.orders[oid]
        racing = (
            self.late
            and (order["symbol"], order["action"]) == (atm_test.SOLD, "SELL")
            and oid in self.cancelled
        )
        if not racing:
            return super()._status(oid)
        qty = order["quantity"]
        if oid not in self.counted:
            self.counted.add(oid)
            self.net[order["symbol"]] = self.net.get(order["symbol"], 0) - qty
        return {
            "order_status": "complete",
            "average_price": order["price"],
            "quantity": qty,
            "filled_quantity": qty,
        }


def test_a_short_that_filled_late_is_seen_and_nothing_is_sold(tmp_path):
    api, notes = LateFillApi(), []
    b = unwind_bot(tmp_path, api, notes)
    state = b.enter_spread(atm_test.EXPIRY, atm_test.NOW, set(), atm_test.FRESH_VIX)
    assert state["status"] == "open" and b.state()["status"] == "open"
    assert state["short_fill"]["price"] == pytest.approx(19.5)  # the limit it was sent at
    assert state["credit_points"] == pytest.approx(13.5)
    assert placed_pairs(api) == [("BUY", atm_test.LONG), ("SELL", atm_test.SOLD)]
    assert api.net.get(atm_test.LONG) == atm_test.QTY  # the hedge is not sold: the spread stands
    assert api.net.get(atm_test.SOLD) == -atm_test.QTY


class SilentBookApi(atm_test.FakeApi):
    """The order book does not answer during the unwind, so the short cannot be settled."""

    def post(self, path, **p):
        if path == "/api/v1/orderbook":
            return {"status": "error", "message": "the order book is down"}
        return super().post(path, **p)


def test_an_order_that_cannot_be_settled_sells_nothing_and_needs_a_person(tmp_path):
    api, notes = SilentBookApi(no_fill=[(atm_test.SOLD, "SELL")]), []
    b = unwind_bot(tmp_path, api, notes)
    out = b.enter_spread(atm_test.EXPIRY, atm_test.NOW, set(), atm_test.FRESH_VIX)
    assert out["status"] == "needs_attention"
    assert b.state()["status"] == "orphan_hedge"
    assert "Could not settle" in b.state()["needs_attention"]
    assert b.state()["inflight"]["orderid"] == "id2"  # the short is settled by the next run
    assert placed_pairs(api) == [("BUY", atm_test.LONG), ("SELL", atm_test.SOLD)]
    assert api.net.get(atm_test.LONG) == atm_test.QTY  # nothing was sold


def test_after_an_unwind_nothing_is_placed_again_the_same_day(tmp_path):
    api = atm_test.FakeApi(no_fill=[(atm_test.SOLD, "SELL")])
    b = unwind_bot(tmp_path, api, [])
    b.enter_spread(atm_test.EXPIRY, atm_test.NOW, set(), atm_test.FRESH_VIX)
    sent = len(atm_test.placed(api))
    with pytest.raises(sb.Refused):
        b.enter_spread(atm_test.EXPIRY, atm_test.NOW, set(), atm_test.FRESH_VIX)
    assert b.check_spread(atm_test.FOLLOW_UP, set()) == {"status": atm.UNWOUND}
    assert len(atm_test.placed(api)) == sent


def test_limit_prices_are_widened_to_the_last_price_when_it_lies_outside_the_touch():
    # Friday 27 Nov: last price below the bid, so a sell at the bid never filled. Monday 30 Nov: last price above the ask.
    sell, buy = atm.marketable_prices(
        {"bid": 163.55, "ask": 164.0, "ltp": 163.1}, {"bid": 44.0, "ask": 44.65, "ltp": 44.9}
    )
    assert sell == 163.1 and buy == 44.9


def test_limit_prices_keep_the_touch_when_the_last_price_is_inside_it():
    sell, buy = atm.marketable_prices(
        {"bid": 163.55, "ask": 164.0, "ltp": 163.8}, {"bid": 44.0, "ask": 44.65, "ltp": 44.3}
    )
    assert sell == 163.55 and buy == 44.65


def test_widened_prices_that_leave_no_credit_are_refused():
    import pytest

    with pytest.raises(sb.Refused):
        atm.marketable_prices(
            {"bid": 50.0, "ask": 51.0, "ltp": 40.0}, {"bid": 44.0, "ask": 45.0, "ltp": 46.0}
        )
