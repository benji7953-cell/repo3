"""Loaders and the property crosswalk. No network calls."""
from __future__ import annotations

import csv
import json
from dataclasses import dataclass
from datetime import date, datetime
from pathlib import Path

LIVE_STATUSES = {"confirmed", "active"}


@dataclass
class Reservation:
    reservation_id: int
    listing_id: int            # Besty listing id
    channel: str
    status: str
    arrival: date
    departure: date
    booked: date | None        # None when missing or unusable
    booked_raw_issue: str      # '', 'missing', 'after_arrival'
    guests: int | None
    revenue: float | None
    currency: str | None

    @property
    def nights(self) -> int:
        return (self.departure - self.arrival).days

    @property
    def live(self) -> bool:
        return self.status in LIVE_STATUSES


def _d(s: str) -> date | None:
    if not s:
        return None
    return date.fromisoformat(s[:10])


def load_reservations(path: str | Path) -> list[Reservation]:
    out = []
    with open(path, newline="") as f:
        for r in csv.DictReader(f):
            arr, dep = _d(r["arrival_date"]), _d(r["departure_date"])
            if not arr or not dep or dep <= arr:
                continue
            booked = _d(r["booking_at"])
            issue = ""
            if booked is None:
                issue = "missing"
            elif booked > arr:
                issue, booked = "after_arrival", None   # re-sync timestamp, not a booking date
            out.append(Reservation(
                int(r["reservation_id"]), int(r["listing_id"]), r["channel"] or "unknown",
                r["status_category"], arr, dep, booked, issue,
                int(r["num_guests"]) if r.get("num_guests") else None,
                float(r["revenue_amount"]) if r.get("revenue_amount") else None,
                r.get("currency") or None))
    return out


def load_json(path):
    raw = json.loads(Path(path).read_text())
    if isinstance(raw, dict) and "data" in raw:
        raw = raw["data"]
    if isinstance(raw, dict) and "listings" in raw:
        raw = raw["listings"]
    return raw


def building_code(name: str) -> str:
    """'LUX BAY 26 3-BR ...' -> 'BAY'; 'WFP 321 2-BR ...' -> 'WFP'; 'OAKS 1406 ...' -> 'OAKS'."""
    toks = name.replace("(", " ").split()
    if toks and toks[0] == "LUX" and len(toks) > 1:
        return toks[1]
    return toks[0] if toks else ""


def crosswalk(pricelabs: list[dict], besty: list[dict]) -> tuple[list[dict], list[dict]]:
    """Join PriceLabs (id = Hostaway id) to Besty by listing name.

    Returns (matched rows, mismatch issues). Name is the only shared key the
    connectors expose; Mother Tracker remains the identity source of truth.
    """
    by_name: dict[str, list[dict]] = {}
    for b in besty:
        by_name.setdefault(b["listing_name"].strip(), []).append(b)
    rows, issues = [], []
    for name, bs in by_name.items():
        if len(bs) > 1:
            issues.append({"type": "DUPLICATE_BESTY_NAME", "name": name,
                           "detail": f"{len(bs)} Besty listings share this name: "
                                     + ", ".join(str(b['listing_id']) for b in bs)})
    seen = set()
    for p in pricelabs:
        name = p["name"].split(" -- ")[0].strip()
        bs = by_name.get(name)
        if not bs:
            issues.append({"type": "PL_NOT_IN_BESTY", "name": name, "detail": f"PriceLabs {p['id']}"})
            continue
        b = bs[0]
        seen.add(b["listing_id"])
        if p.get("no_of_bedrooms") is not None and b.get("bedrooms") is not None \
                and int(p["no_of_bedrooms"]) != int(b["bedrooms"]):
            issues.append({"type": "BEDROOM_MISMATCH", "name": name,
                           "detail": f"PriceLabs {p['no_of_bedrooms']} vs Besty {b['bedrooms']}"})
        rows.append({"besty_id": b["listing_id"], "pricelabs_id": p["id"], "name": name,
                     "bedrooms": b.get("bedrooms"), "bathrooms": b.get("bathrooms"),
                     "max_guests": b.get("max_guests"), "lat": b.get("lat"), "lon": b.get("lon"),
                     "building": building_code(name)})
    for b in besty:
        if b["listing_id"] not in seen and b.get("is_besty_enabled"):
            issues.append({"type": "ENABLED_IN_BESTY_NOT_PRICED", "name": b["listing_name"],
                           "detail": f"Besty {b['listing_id']} is enabled but not syncing in PriceLabs"})
        lat = b.get("lat")
        if lat is not None and not (-13.5 < float(lat) < -11.5):
            issues.append({"type": "BAD_COORDINATES", "name": b["listing_name"],
                           "detail": f"lat {lat} is outside the Darwin region"})
    return rows, issues
