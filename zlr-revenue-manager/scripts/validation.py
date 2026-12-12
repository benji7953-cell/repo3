"""Recommendation gate (Phase 8).

Every recommendation is a dict; validate() returns a list of blocking issues.
An empty list means the recommendation may go to the approval register.
It never approves anything itself.
"""
from __future__ import annotations

from datetime import date

from zri_core import num_or_none

REQUIRED_FIELDS = [
    "rule_id", "property", "listing_id", "dates", "current_situation",
    "recommended_action", "current_rate", "proposed_rate", "contribution_range",
    "assumptions", "risks", "evidence", "confidence", "approval_required",
    "owner", "expiry", "rate_controlled_by",
]
CONFIDENCE = {"LOW", "MEDIUM", "HIGH"}
COMMERCIAL_APPROVER = "Benji"


def validate(rec: dict, *, owner_floor=None, today: date | None = None,
             calendar_verified: bool = False, live_change_made: bool = False) -> list[str]:
    issues = [f"missing field: {f}" for f in REQUIRED_FIELDS if rec.get(f) in (None, "", [])]
    if rec.get("confidence") and rec["confidence"] not in CONFIDENCE:
        issues.append("confidence must be LOW, MEDIUM or HIGH")
    proposed = num_or_none(rec.get("proposed_rate"))
    if owner_floor is None:
        issues.append("owner-approved floor unknown: cannot clear a rate change")
    elif proposed is not None and proposed < num_or_none(owner_floor):
        issues.append(f"proposed rate {proposed} breaches owner floor {owner_floor}")
    if not calendar_verified:
        issues.append("calendar availability not verified from live source")
    if live_change_made:
        issues.append("STOP: a live change was made without approval")
    if rec.get("rate_controlled_by") not in {"PriceLabs", "Hostaway", "Channel"}:
        issues.append("state which system controls the rate (PriceLabs/Hostaway/Channel)")
    cur = num_or_none(rec.get("current_rate"))
    if proposed is not None and cur is not None and proposed != cur \
            and rec.get("approval_required") != COMMERCIAL_APPROVER:
        issues.append("rate changes need commercial approval from Benji")
    exp = rec.get("expiry")
    if exp and today and date.fromisoformat(exp) < today:
        issues.append("recommendation expired")
    return issues
