"""V1 engine 2: weekly PriceLabs settings audit.

Read-only. Inputs are saved JSON from PriceLabs read tools plus the Besty
listing export. Never accepts a nudge or changes a setting: every finding is
a line for Nikki (operational) or Benji (price/floor).

Checks
  A1 Floor overriding the algorithm (high min/base, trailing market)
  A2 Base price far from PriceLabs' recommended base (+/- 15 %)
  A3 Listing with no group
  A4 Stale group names (season year in the past) and empty groups
  A5 Pending nudges (summarised; ZRI never accepts them)
  A6 Stale sync: not refreshed or pushed in 48 h
  A7 Identity mismatches between PriceLabs and Besty (source of truth: Mother Tracker / Hostaway)
"""
from __future__ import annotations

import re
from datetime import datetime, timedelta, timezone
from decimal import Decimal

from data_io import crosswalk
from floor_audit import audit as floor_audit
from zri_core import D, num_or_none

BASE_DRIFT = Decimal("0.15")
STALE_HOURS = 48


def _ts(s):
    if not s:
        return None
    return datetime.fromisoformat(str(s).replace("Z", "+00:00"))


def season_end_year(name: str) -> int | None:
    """'2-Night Min Stay 2024-25' -> 2025; 'Summer 2026' -> 2026; no year -> None."""
    ends = []
    for full, short in re.findall(r"(20\d\d)(?:\s*[-/]\s*(\d{2,4}))?", name):
        if short:
            ends.append(int(short) if len(short) == 4 else 2000 + int(short))
        else:
            ends.append(int(full))
    return max(ends) if ends else None


def stale_group_names(groups: list[dict], today) -> list[dict]:
    out = []
    for g in groups:
        end = season_end_year(g["name"])
        if end is not None and end < today.year:
            out.append({"check": "A4", "listing": f"[group] {g['name']}", "owner": "Nikki",
                        "detail": f"season ended {end}: confirm the rule is still intended"})
        if not g.get("has_listings"):
            out.append({"check": "A4", "listing": f"[group] {g['name']}", "owner": "Nikki",
                        "detail": "group has no listings: use it or remove it (manually, not via ZRI)"})
    return out


def run(pl_listings, groups, nudges, besty_listings, now: datetime) -> dict:
    findings = []
    for r in floor_audit(pl_listings):
        if r["priority"] in ("HIGH", "MEDIUM") and "HIGH_FLOOR" in r["flags"]:
            findings.append({"check": "A1", "listing": r["name"], "owner": "Benji",
                             "detail": f"min {r['min']} = {r['min_to_base']:.0%} of base; occ30 {r['occ_30']}% vs mkt {r['mkt_30']}%",
                             "priority": r["priority"]})
    for l in pl_listings:
        name = l["name"].split(" -- ")[0]
        base, rec = num_or_none(l.get("base")), num_or_none(l.get("recommended_base_price"))
        if base and rec:
            drift = (base - rec) / rec
            if abs(drift) > BASE_DRIFT:
                findings.append({"check": "A2", "listing": name, "owner": "Benji",
                                 "detail": f"base {base} vs recommended {rec} ({drift:+.0%})"})
        if not l.get("group"):
            findings.append({"check": "A3", "listing": name, "owner": "Nikki",
                             "detail": "no PriceLabs group: no portfolio orphan/min-stay rules"})
        for field in ("last_refreshed_at", "last_date_pushed"):
            t = _ts(l.get(field))
            if t and now - t > timedelta(hours=STALE_HOURS):
                findings.append({"check": "A6", "listing": name, "owner": "Nikki",
                                 "detail": f"{field} {t:%d %b %H:%M} UTC (> {STALE_HOURS} h)"})
        if not l.get("push_enabled"):
            findings.append({"check": "A6", "listing": name, "owner": "Nikki",
                             "detail": "push disabled: PriceLabs prices are not reaching Hostaway"})
    findings += stale_group_names(groups, now.date())
    names = {l["id"]: l["name"].split(" -- ")[0] for l in pl_listings}
    for n in nudges:
        findings.append({"check": "A5", "listing": names.get(n["listing_id"], n["listing_id"]),
                         "owner": "Benji",
                         "detail": f"{n['nudge_type']} {n['current_value']} -> {n['suggested_value']} "
                                   f"({n['direction']}), expires {n['expiration']}. Review, do not auto-accept."})
    _, issues = crosswalk(pl_listings, besty_listings)
    for i in issues:
        findings.append({"check": "A7", "listing": i["name"], "owner": "Nikki",
                         "detail": f"{i['type']}: {i['detail']}"})
    summary = {}
    for f in findings:
        summary[f["check"]] = summary.get(f["check"], 0) + 1
    return {"run_at": now.isoformat(), "summary": dict(sorted(summary.items())), "findings": findings}
