"""Orphan / gap-night analysis (rule ZRI-R003).

Input: a list of open gaps (from Besty compute_calendar_gaps rows) plus each
listing's min-stay on the gap's first night (from PriceLabs get_listing_prices).
A bounded gap shorter than min-stay is unsellable as configured: it is either
recovered by a gap-night min-stay rule or lost.

Usage: python gap_analysis.py gaps.json [--min-stay min_stay.json]
  min_stay.json maps "<listing_id>|<YYYY-MM-DD>" -> int
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path


def classify_gap(nights: int, min_stay: int | None, bounded: bool,
                 unsynced_nights: int = 0, blocked_nights: int = 0) -> str:
    if unsynced_nights > 0:
        return "UNVERIFIED_CALENDAR"      # do not count as available (Phase 8 check 2)
    if blocked_nights > 0:
        return "CONTAINS_BLOCK"           # may be an owner block, not vacancy
    if not bounded:
        return "OPEN_EDGE"
    if min_stay is None:
        return "MIN_STAY_UNKNOWN"
    if nights < min_stay:
        return "ORPHAN_LOCKED"            # cannot be booked under current rules
    return "SELLABLE_GAP"


def analyse(gaps: list[dict], min_stay: dict[str, int]) -> list[dict]:
    out = []
    for g in gaps:
        key = f'{g["listing_id"]}|{g["gap_start"]}'
        ms = min_stay.get(key)
        cls = classify_gap(g["nights"], ms, g.get("bounded_before") and g.get("bounded_after"),
                           g.get("unsynced_nights", 0), g.get("cache_blocked_nights", 0))
        out.append({**g, "min_stay": ms, "classification": cls})
    return out


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("gaps")
    ap.add_argument("--min-stay")
    a = ap.parse_args(argv)
    gaps = json.loads(Path(a.gaps).read_text())
    ms = json.loads(Path(a.min_stay).read_text()) if a.min_stay else {}
    for r in analyse(gaps, ms):
        print(f'{r["classification"]:20} {r["listing_name"][:38]:38} {r["gap_start"]} '
              f'{r["nights"]}n min_stay={r["min_stay"]}')


if __name__ == "__main__":
    main()
