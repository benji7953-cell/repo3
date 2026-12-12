from datetime import date
from decimal import Decimal

import pytest

from control_group import did, match, pre_trend_ok
from data_io import Reservation, building_code, crosswalk
from guard import blocked_reason, is_allowed
from leakage import check_channels, check_internal_competition, check_min_stay, check_orphans, check_overrides
from owner_projector import Prospect, haversine_km, project, property_type
from pace_engine import (like_for_like_listings, lead_time_profile, otb_nights, pace_table,
                         pickup, season)
from settings_audit import season_end_year, stale_group_names


def R(rid, lid, arr, dep, booked, status="confirmed", rev=1000.0, ch="airbnb", issue=""):
    return Reservation(rid, lid, ch, status, date.fromisoformat(arr), date.fromisoformat(dep),
                       date.fromisoformat(booked) if booked else None, issue, 2, rev, "AUD")


# ---- guard (Phase 2A) --------------------------------------------------------
@pytest.mark.parametrize("tool", [
    "mcp__Claude__update_listing_date_overrides", "mcp__Claude__update_customizations",
    "mcp__Claude__accept_nudge", "mcp__Claude__refresh_listing_pricing",
    "mcp__Claude__update_listing_data", "mcp__Claude__update_group_date_overrides",
    "mcp__Claude__delete_listing_date_overrides", "mcp__Claude__delete_group_date_overrides",
    "mcp__Claude__sync_now", "mcp__Claude__map_listings"])
def test_blocked_tools(tool):
    assert not is_allowed(tool)
    assert blocked_reason(tool)


@pytest.mark.parametrize("tool", ["mcp__Claude__get_listing_prices", "mcp__Claude__get_available_nudges",
                                  "mcp__Claude__get_report_builder_data", "mcp__Claude__market_research"])
def test_read_tools_allowed(tool):
    assert is_allowed(tool) and blocked_reason(tool) is None


def test_unknown_tool_not_allowed():
    assert not is_allowed("mcp__Claude__some_new_tool")


def test_settings_json_denies_policy_tools():
    import json
    from pathlib import Path
    cfg = json.loads((Path(__file__).resolve().parents[2] / ".claude" / "settings.json").read_text())
    deny = set(cfg["permissions"]["deny"])
    for t in ("update_listing_date_overrides", "update_customizations", "accept_nudge",
              "refresh_listing_pricing", "update_listing_data", "update_group_date_overrides",
              "delete_listing_date_overrides", "delete_group_date_overrides"):
        assert f"mcp__Claude__{t}" in deny


# ---- crosswalk / identity ----------------------------------------------------
def test_crosswalk_flags_mismatches():
    pl = [{"id": "1", "name": "WFP 1 2-BR APT -- x", "no_of_bedrooms": 3},
          {"id": "2", "name": "GHOST -- y", "no_of_bedrooms": 1}]
    b = [{"listing_id": 10, "listing_name": "WFP 1 2-BR APT", "bedrooms": 2, "lat": -12.46, "is_besty_enabled": True},
         {"listing_id": 11, "listing_name": "DUP", "lat": -12.4, "is_besty_enabled": False},
         {"listing_id": 12, "listing_name": "DUP", "lat": -25.27, "is_besty_enabled": True}]
    rows, issues = crosswalk(pl, b)
    types = {i["type"] for i in issues}
    assert rows[0]["besty_id"] == 10
    assert {"BEDROOM_MISMATCH", "PL_NOT_IN_BESTY", "DUPLICATE_BESTY_NAME",
            "ENABLED_IN_BESTY_NOT_PRICED", "BAD_COORDINATES"} <= types


def test_building_code():
    assert building_code("LUX BAY 26 3-BR") == "BAY"
    assert building_code("OAKS 1406 1-BR") == "OAKS"


# ---- pace engine -------------------------------------------------------------
AS_OF = date(2026, 12, 12)


def test_otb_respects_booking_date_and_window():
    res = [R(1, 1, "2026-12-20", "2026-12-25", "2026-12-01"),
           R(2, 1, "2026-12-20", "2026-12-22", "2026-12-15"),          # booked after as_of
           R(3, 1, "2026-12-18", "2026-12-30", None, issue="after_arrival")]
    assert otb_nights(res, AS_OF, date(2026, 12, 21), date(2026, 12, 24)) == 3


def test_cancelled_only_in_high_stly():
    res = [R(1, 1, "2025-12-17", "2025-12-21", "2025-12-01", status="canceled")]
    row = [r for r in pace_table(res, AS_OF) if r["window"] == "4-7"][0]
    assert row["stly_low"] == 0 and row["stly_high"] == 4


def test_pace_signal_behind():
    res = [R(1, 1, "2025-12-17", "2025-12-21", "2025-12-01"),      # STLY window 4-7 (shifted 364d)
           R(2, 1, "2026-12-19", "2026-12-20", "2026-12-01")]
    row = [r for r in pace_table(res, AS_OF) if r["window"] == "4-7"][0]
    assert row["otb_nights"] == 1 and row["signal"] == "BEHIND"


def test_like_for_like_excludes_offboarded():
    res = [R(1, 1, "2025-03-01", "2025-03-05", "2025-01-01"), R(2, 1, "2026-03-01", "2026-03-05", "2026-01-01"),
           R(3, 2, "2025-03-01", "2025-03-05", "2025-01-01"), R(4, 2, "2026-03-01", "2026-03-05", "2026-01-01")]
    assert like_for_like_listings(res, AS_OF) == {1, 2}
    assert like_for_like_listings(res, AS_OF, active_now={1}) == {1}


def test_pickup_and_lead_time():
    res = [R(1, 1, "2026-12-20", "2026-12-23", "2026-12-10"), R(2, 1, "2026-07-01", "2026-07-11", "2026-03-01")]
    assert pickup(res, AS_OF, 7)["pickup_nights"] == 3
    prof = lead_time_profile(res, date(2026, 1, 1), AS_OF)
    assert prof["dry"]["91-180"] == Decimal("1.0000")
    assert season(date(2026, 1, 5)) == "wet" and season(date(2026, 7, 5)) == "dry"


# ---- settings audit ----------------------------------------------------------
def test_season_end_year_and_stale_groups():
    assert season_end_year("2-Night Min Stay 2024-25 (no orphan)") == 2025
    assert season_end_year("MTR 14-DAY MIN") is None
    f = stale_group_names([{"name": "X 2024-25", "has_listings": True},
                           {"name": "Empty", "has_listings": False}], AS_OF)
    assert len(f) == 2


# ---- leakage -----------------------------------------------------------------
def test_check_1_orphans():
    gaps = [{"listing_id": 1, "gap_start": "2026-12-27", "nights": 1, "bounded_before": True, "bounded_after": True}]
    assert check_orphans(gaps, lambda l, d: 3)[0]["classification"] == "CONFIRMED"
    assert check_orphans(gaps, lambda l, d: 1) == []
    assert check_orphans(gaps, lambda l, d: None)[0]["classification"] == "PROBABLE"


def test_check_2_min_stay():
    assert check_min_stay(3, [1, 2, 2, 5, 7], "x", "wet")["share_shorter"] == Decimal("0.6000")
    assert check_min_stay(2, [3, 4, 5, 6], "x", "wet") is None


def test_check_7_overrides():
    ovs = [{"date": f"2027-02-{d:02d}", "price": 500, "price_type": "fixed"} for d in range(1, 16)]
    alg = {f"2027-02-{d:02d}": 300 for d in range(1, 16)}
    out = check_overrides(ovs, alg, AS_OF)
    assert any("blanket" in o["detail"] for o in out)
    assert any("from algorithm" in o["detail"] for o in out)
    assert check_overrides([{"date": "2027-09-01", "price": 300, "price_type": "fixed"}], {}, AS_OF)


def test_check_8_channels_proxy():
    res = [R(1, 1, "2026-03-01", "2026-03-03", "2026-01-01", rev=600, ch="airbnb"),
           R(2, 1, "2026-03-05", "2026-03-07", "2026-01-01", rev=600, ch="airbnb"),
           R(3, 1, "2026-03-10", "2026-03-12", "2026-01-01", rev=400, ch="bookingcom"),
           R(4, 1, "2026-03-15", "2026-03-17", "2026-01-01", rev=400, ch="bookingcom")]
    out = check_channels(res, date(2026, 1, 1), AS_OF)
    assert out and out[0]["classification"] == "PROXY"


def test_check_15_internal_competition():
    u = lambda n, o: {"name": n, "building": "WDS", "bedrooms": 3, "occ_30": o, "mkt_30": 49, "min": 250}
    assert check_internal_competition([u("a", 20), u("b", 25), u("c", 60)])[0]["trailing_market"] == 2
    assert check_internal_competition([u("a", 20), u("c", 60)]) == []


# ---- projector ---------------------------------------------------------------
def test_property_type():
    assert property_type("LUX BAY 26 3-BR") == "luxury_house"
    assert property_type("MUI 10 4-BR HOME OC") == "house"
    assert property_type("WDS 1219 3-BR APT IC") == "apartment"


def test_projector_needs_mature_active_comps():
    listings = [{"listing_id": i, "listing_name": f"WDS {i} 3-BR APT", "bedrooms": 3, "lat": -12.462, "lon": 130.844}
                for i in (1, 2, 3, 4)]
    res = []
    for i, rev in ((1, 36500.0), (2, 73000.0), (3, 109500.0)):
        res.append(R(i, i, "2025-12-12", "2026-12-12", "2025-11-01", rev=rev))
    res.append(R(9, 4, "2026-11-01", "2026-12-01", "2026-10-01", rev=9000.0))      # too new
    out = project(Prospect(3, -12.462, 130.844, 2.0, Decimal("1000")), res, listings, AS_OF,
                  Decimal("0.15"), Decimal("0.20"))
    assert out["n_comps"] == 3
    assert out["scenarios"]["expected"]["gross_12m"] == Decimal("73000.00")
    assert out["scenarios"]["expected"]["owner_net_12m"] == Decimal("49640.00")
    assert project(Prospect(3, -12.462, 130.844, 2.0), res, listings, AS_OF, Decimal("0"), Decimal("0"),
                   active_ids={1})["warnings"]


def test_haversine():
    assert abs(haversine_km(-12.46, 130.84, -12.46, 130.85) - 1.09) < 0.02


# ---- control group -----------------------------------------------------------
def test_match_same_bedrooms_without_replacement():
    f = {1: {"bedrooms": 3, "revpan": 300, "occupancy": .6, "lat": -12.46, "lon": 130.84},
         2: {"bedrooms": 3, "revpan": 310, "occupancy": .62, "lat": -12.46, "lon": 130.84},
         3: {"bedrooms": 3, "revpan": 100, "occupancy": .2, "lat": -12.40, "lon": 130.90},
         4: {"bedrooms": 2, "revpan": 300, "occupancy": .6, "lat": -12.46, "lon": 130.84},
         5: {"bedrooms": 3, "revpan": 305, "occupancy": .61, "lat": -12.46, "lon": 130.84}}
    m = match([1, 5], f)
    assert m[1][0]["listing_id"] == 2
    assert m[5][0]["listing_id"] == 3          # 2 already used, 4 wrong bedrooms


def test_did_and_pre_trend():
    assert did(100, 150, 100, 120) == Decimal("30.00")
    assert pre_trend_ok([100, 110], [105, 100])
    assert not pre_trend_ok([100, 100], [50, 50])


# ---- runner smoke test (read-only CLI) ----------------------------------------
def test_runner_pace_and_channels(tmp_path, capsys):
    import json
    import zri_v1
    csv_path = tmp_path / "res.csv"
    csv_path.write_text(
        "reservation_id,listing_id,channel,status_category,status_raw,arrival_date,departure_date,"
        "booking_at,num_guests,revenue_amount,currency\n"
        "1,7,airbnb,confirmed,new,2026-12-20,2026-12-23,2026-12-01 00:00:00+00:00,2,900,AUD\n")
    zri_v1.main(["pace", "--reservations", str(csv_path), "--as-of", "2026-12-12"])
    out = json.loads(capsys.readouterr().out)
    assert out["data_quality"]["total"] == 1 and len(out["pace"]) == 8
    zri_v1.main(["channels", "--reservations", str(csv_path), "--as-of", "2026-12-12"])
    assert json.loads(capsys.readouterr().out)["flagged"] == 0
