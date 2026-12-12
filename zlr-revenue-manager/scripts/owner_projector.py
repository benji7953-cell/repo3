"""V1 engine 3: owner acquisition revenue projector.

For a prospective property, find comparable ZLR listings (same bedrooms,
within a radius, at least 11 months of trading) and project 12-month gross
booking revenue from their actual results. Then show what the owner keeps
under stated fee terms, against the long-let alternative (POL-001 inputs).

Comparables come from ZLR's own Besty reservations: no AirDNA, no guesses.
Gross = Besty revenue_amount (includes guest-paid fees such as cleaning).
Every fee input is a parameter; nothing is defaulted silently.
"""
from __future__ import annotations

import math
from collections import defaultdict
from dataclasses import dataclass
from datetime import date, timedelta
from decimal import Decimal

from zri_core import D, money

MIN_COMPS = 3


def property_type(name: str) -> str:
    """From ZLR naming: 'LUX ...' = luxury house; HOME/TH/house words = house; else apartment."""
    up = name.upper()
    if up.startswith("LUX "):
        return "luxury_house"
    if any(t in up.split() for t in ("HOME", "TH")) or any(w in up for w in ("HOUSE", "HOMESTEAD")):
        return "house"
    return "apartment"


def haversine_km(lat1, lon1, lat2, lon2) -> float:
    r = 6371.0
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dp, dl = p2 - p1, math.radians(lon2 - lon1)
    a = math.sin(dp / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
    return 2 * r * math.asin(math.sqrt(a))


def _quantile(sorted_vals, q):
    if not sorted_vals:
        return None
    k = (len(sorted_vals) - 1) * q
    f, c = math.floor(k), math.ceil(k)
    if f == c:
        return sorted_vals[int(k)]
    return sorted_vals[f] + (sorted_vals[c] - sorted_vals[f]) * D(k - f)


def comp_results(res, listings: list[dict], as_of: date) -> dict[int, dict]:
    """Trailing-12-month gross, nights and monthly revenue per listing (stay nights pro-rated)."""
    start = as_of - timedelta(days=365)
    first_stay = {}
    agg = defaultdict(lambda: {"gross": D(0), "nights": 0, "by_month": defaultdict(lambda: D(0))})
    for r in res:
        if not r.live or not r.revenue:
            continue            # $0 records are owner stays / holds, not trading
        first_stay[r.listing_id] = min(first_stay.get(r.listing_id, r.arrival), r.arrival)
        n_total = r.nights
        d = max(r.arrival, start)
        while d < min(r.departure, as_of):
            share = D(r.revenue) / n_total
            a = agg[r.listing_id]
            a["gross"] += share
            a["nights"] += 1
            a["by_month"][d.month] += share
            d += timedelta(days=1)
    out = {}
    for l in listings:
        lid = l["listing_id"]
        if lid in agg:
            out[lid] = {**agg[lid], "first_stay": first_stay.get(lid)}
    return out


@dataclass
class Prospect:
    bedrooms: int
    lat: float
    lon: float
    radius_km: float = 3.0
    long_let_weekly_rent: Decimal | None = None
    property_types: tuple[str, ...] | None = None   # e.g. ("luxury_house", "house")


def project(prospect: Prospect, res, listings: list[dict], as_of: date,
            channel_commission: Decimal, management_fee: Decimal,
            exclude_ids: set[int] = frozenset(), active_ids: set[int] | None = None) -> dict:
    """active_ids: listings trading now (e.g. syncing in PriceLabs). Offboarded
    listings would otherwise drag the projection down with part-year results."""
    mature_cutoff = as_of - timedelta(days=335)
    cands = [l for l in listings
             if l.get("bedrooms") is not None and int(l["bedrooms"]) == prospect.bedrooms
             and l.get("lat") is not None and l["listing_id"] not in exclude_ids
             and (active_ids is None or l["listing_id"] in active_ids)
             and (prospect.property_types is None or property_type(l["listing_name"]) in prospect.property_types)
             and -13.5 < float(l["lat"]) < -11.5
             and haversine_km(prospect.lat, prospect.lon, float(l["lat"]), float(l["lon"])) <= prospect.radius_km]
    results = comp_results(res, cands, as_of)
    comps = []
    for l in cands:
        r = results.get(l["listing_id"])
        if not r or not r["first_stay"] or r["first_stay"] > mature_cutoff:
            continue        # not trading for ~11 months: would understate a year
        comps.append({"listing_id": l["listing_id"], "name": l["listing_name"],
                      "km": round(haversine_km(prospect.lat, prospect.lon, float(l["lat"]), float(l["lon"])), 2),
                      "gross_12m": money(r["gross"]), "nights_12m": r["nights"],
                      "occupancy": (D(r["nights"]) / 365).quantize(Decimal("0.01")),
                      "by_month": {m: money(v) for m, v in sorted(r["by_month"].items())}})
    out = {"comps": comps, "n_comps": len(comps), "warnings": []}
    if len(comps) < MIN_COMPS:
        out["warnings"].append(f"only {len(comps)} mature comparables within {prospect.radius_km} km: "
                               "widen the radius or treat as LOW confidence")
    if not comps:
        return out
    gross = sorted(c["gross_12m"] for c in comps)
    keep = (1 - D(channel_commission)) * (1 - D(management_fee))
    scen = {}
    for label, q in (("conservative", 0.25), ("expected", 0.5), ("optimistic", 0.75)):
        g = money(_quantile(gross, q))
        owner = money(g * keep)
        row = {"gross_12m": g, "owner_net_12m": owner, "owner_net_weekly": money(owner / 52)}
        if prospect.long_let_weekly_rent:
            ll = money(D(prospect.long_let_weekly_rent) * 52)
            row["long_let_12m"] = ll
            row["uplift_vs_long_let"] = money(owner - ll)
        scen[label] = row
    tot = sum((c["gross_12m"] for c in comps), D(0))
    months = defaultdict(lambda: D(0))
    for c in comps:
        for m, v in c["by_month"].items():
            months[m] += v
    out["seasonality_share"] = {m: (v / tot).quantize(Decimal("0.001")) for m, v in sorted(months.items())} if tot else {}
    out["scenarios"] = scen
    out["fee_inputs"] = {"channel_commission": str(channel_commission), "management_fee": str(management_fee),
                         "status": "UNVERIFIED unless taken from the signed agreement"}
    out["note"] = ("Gross includes guest-paid fees (e.g. cleaning). Owner net here is before "
                   "cleaning costs, consumables, utilities and owner-paid outgoings.")
    return out
