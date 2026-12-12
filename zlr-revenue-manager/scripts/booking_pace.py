"""Booking pace vs market (rule ZRI-R004).

Compares on-the-books occupancy against market occupancy at equal lead-time
windows, using PriceLabs performance-metrics output (days-from-today keys).
Positive pace_gap = ahead of market (possible underpricing);
negative = behind (possible overpricing or restriction problem).
"""
from __future__ import annotations

from decimal import Decimal

from zri_core import D

WINDOWS = ["7", "15", "30", "60", "90"]
AHEAD = Decimal("15")
BEHIND = Decimal("-15")


def pace(listing_occ: dict, market_occ: dict) -> list[dict]:
    rows = []
    for w in WINDOWS:
        if w not in listing_occ or w not in market_occ:
            continue
        lo, mo = D(listing_occ[w]), D(market_occ[w])
        if lo < 0 or mo < 0:      # PriceLabs uses negative sentinels for "no data"
            continue
        gap = lo - mo
        signal = "AHEAD" if gap >= AHEAD else "BEHIND" if gap <= BEHIND else "IN_LINE"
        rows.append({"window_days": int(w), "listing": lo, "market": mo,
                     "pace_gap": gap, "signal": signal})
    return rows
