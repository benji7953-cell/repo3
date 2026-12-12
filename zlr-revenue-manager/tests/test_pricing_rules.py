import json
from decimal import Decimal
from pathlib import Path

from booking_pace import pace
from floor_audit import audit, floor_binding_share
from gap_analysis import classify_gap

SAMPLES = Path(__file__).resolve().parents[1] / "data" / "samples"


def listing(**kw):
    base = {"id": "1", "name": "TEST -- x", "min": 439, "base": 498, "recommended_base_price": 488,
            "occupancy_next_7": "0 %", "market_occupancy_next_7": "47 %",
            "occupancy_next_30": "23 %", "market_occupancy_next_30": "49 %", "group": None}
    base.update(kw)
    return base


def test_high_floor_and_trailing_market_is_high_priority():
    r = audit([listing()])[0]
    assert r["priority"] == "HIGH"
    assert "HIGH_FLOOR" in r["flags"] and "NO_GROUP" in r["flags"]


def test_low_floor_in_line_is_low():
    r = audit([listing(min=150, occupancy_next_30="50 %", group="G")])[0]
    assert r["priority"] == "LOW"


def test_unavailable_sentinel_does_not_crash():
    r = audit([listing(recommended_base_price="Unavailable")])[0]
    assert "BASE_ABOVE_RECOMMENDED" not in r["flags"]


def test_floor_binding_on_real_21cullen_calendar():
    d = json.loads((SAMPLES / "21cullen_prices_2026-12-12.json").read_text())
    res = floor_binding_share(d["rows"], d["floor"])
    assert res["open_nights"] == 83
    assert res["floor_bound_nights"] == 78
    assert res["floor_bound_share"] == Decimal("0.94")


def test_booked_nights_ignored_in_floor_binding():
    rows = [{"user_price": -1, "uncustomized_price": 100}, {"user_price": 439, "uncustomized_price": 300}]
    assert floor_binding_share(rows, 439)["open_nights"] == 1


def test_gap_classification():
    assert classify_gap(1, 3, True) == "ORPHAN_LOCKED"
    assert classify_gap(3, 3, True) == "SELLABLE_GAP"
    assert classify_gap(2, None, True) == "MIN_STAY_UNKNOWN"
    assert classify_gap(2, 3, False) == "OPEN_EDGE"


def test_pace_signals_and_sentinels():
    rows = pace({"7": 0, "30": 23, "60": -2}, {"7": 47, "30": 49, "60": 34})
    assert [r["signal"] for r in rows] == ["BEHIND", "BEHIND"]
    assert pace({"7": 80}, {"7": 50})[0]["signal"] == "AHEAD"
