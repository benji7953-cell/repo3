"""Matched control group for the pilot (Phase 9).

Each pilot listing gets the nearest comparable non-pilot listing(s):
same bedrooms, then the smallest standardised distance on trailing-12m
revenue per available night, occupancy and location. Results are measured as
difference-in-differences on revenue per available night (RevPAN):

  effect = (pilot_post - pilot_pre) - (control_post - control_pre)

Controls are never touched during the pilot. A pre-period gap check flags
pairs whose pre-trends already diverge.
"""
from __future__ import annotations

import math
from decimal import Decimal
from statistics import mean, pstdev

from zri_core import D, money


def _z(vals):
    m, s = mean(vals), pstdev(vals) or 1.0
    return lambda v: (v - m) / s


def match(pilot_ids: list[int], features: dict[int, dict], k: int = 1, exclude: set[int] = frozenset()):
    """features: listing_id -> {bedrooms, revpan, occupancy, lat, lon}. Without replacement."""
    pool = [i for i in features if i not in pilot_ids and i not in exclude]
    zr = _z([float(features[i]["revpan"]) for i in features])
    zo = _z([float(features[i]["occupancy"]) for i in features])
    used, out = set(), {}
    for p in pilot_ids:
        fp = features[p]
        cands = [c for c in pool if c not in used and features[c]["bedrooms"] == fp["bedrooms"]]
        def dist(c):
            fc = features[c]
            geo = math.hypot(float(fc["lat"]) - float(fp["lat"]), float(fc["lon"]) - float(fp["lon"])) * 111 / 5
            return math.sqrt((zr(float(fc["revpan"])) - zr(float(fp["revpan"]))) ** 2
                             + (zo(float(fc["occupancy"])) - zo(float(fp["occupancy"]))) ** 2 + geo ** 2)
        chosen = sorted(cands, key=dist)[:k]
        used.update(chosen)
        out[p] = [{"listing_id": c, "distance": round(dist(c), 2)} for c in chosen]
        if not chosen:
            out[p] = [{"listing_id": None, "distance": None, "warning": "no same-bedroom control"}]
    return out


def did(pilot_pre, pilot_post, ctrl_pre, ctrl_post) -> Decimal:
    return money((D(pilot_post) - D(pilot_pre)) - (D(ctrl_post) - D(ctrl_pre)))


def pre_trend_ok(pilot_pre_series, ctrl_pre_series, tolerance=Decimal("0.20")) -> bool:
    """Pre-period RevPAN of pilot and control within 20 % of each other on average."""
    p, c = mean(map(float, pilot_pre_series)), mean(map(float, ctrl_pre_series))
    if max(p, c) == 0:
        return True
    return abs(p - c) / max(p, c) <= float(tolerance)
