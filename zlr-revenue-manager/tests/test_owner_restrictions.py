from datetime import date

from gap_analysis import classify_gap
from validation import validate


def rec(**kw):
    r = {"rule_id": "ZRI-R001", "property": "21Cullen", "listing_id": "507167",
         "dates": "2027-01-03..2027-01-31", "current_situation": "floor-bound",
         "recommended_action": "review floor", "current_rate": 439, "proposed_rate": 349,
         "contribution_range": "0-2000", "assumptions": "x", "risks": "x", "evidence": "x",
         "confidence": "MEDIUM", "approval_required": "Benji", "owner": "Nikki",
         "expiry": "2026-12-19", "rate_controlled_by": "PriceLabs"}
    r.update(kw)
    return r


def test_clean_recommendation_passes():
    assert validate(rec(), owner_floor=300, today=date(2026, 12, 12), calendar_verified=True) == []


def test_owner_floor_breach_blocks():
    issues = validate(rec(proposed_rate=250), owner_floor=300, calendar_verified=True)
    assert any("breaches owner floor" in i for i in issues)


def test_unknown_owner_floor_blocks():
    assert any("floor unknown" in i for i in validate(rec(), owner_floor=None, calendar_verified=True))


def test_unverified_calendar_blocks():
    assert any("calendar" in i for i in validate(rec(), owner_floor=300))


def test_live_change_is_a_stop():
    assert any(i.startswith("STOP") for i in
               validate(rec(), owner_floor=300, calendar_verified=True, live_change_made=True))


def test_rate_change_needs_benji():
    assert any("Benji" in i for i in
               validate(rec(approval_required="Nikki"), owner_floor=300, calendar_verified=True))


def test_expired_and_missing_fields():
    issues = validate(rec(evidence="", confidence="SURE"), owner_floor=300,
                      today=date(2027, 1, 1), calendar_verified=True)
    assert "missing field: evidence" in issues
    assert any("expired" in i for i in issues)
    assert any("confidence" in i for i in issues)


def test_owner_blocks_are_not_vacancy():
    assert classify_gap(5, 2, True, blocked_nights=2) == "CONTAINS_BLOCK"
    assert classify_gap(5, 2, True, unsynced_nights=1) == "UNVERIFIED_CALENDAR"
