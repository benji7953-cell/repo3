"""V1 leakage checks 1, 2, 7, 8, 15 (Phase 5 numbering).

1  Orphan nights          - bounded gaps shorter than min-stay
2  Unnecessary min-stay   - min-stay that cuts off a large share of historical demand
7  Forgotten overrides    - date overrides far from the algorithm, far out, or flat
8  Channel inconsistency  - same listing, same month, very different revenue/night by channel (PROXY)
15 Internal competition   - same building + bedrooms, several units trailing market at once

Every check returns findings with a classification:
CONFIRMED (seen directly), PROBABLE (strong signal, one input missing), PROXY (indirect).
"""
from __future__ import annotations

from collections import defaultdict
from datetime import date
from decimal import Decimal
from statistics import median

from gap_analysis import classify_gap
from zri_core import D, num_or_none, pct


# ---- 1. Orphan nights --------------------------------------------------------
def check_orphans(gaps: list[dict], min_stay_lookup) -> list[dict]:
    """gaps: Besty compute_calendar_gaps rows. min_stay_lookup(listing_id, date_str) -> int|None."""
    out = []
    for g in gaps:
        ms = min_stay_lookup(g["listing_id"], g["gap_start"])
        cls = classify_gap(g["nights"], ms, bool(g.get("bounded_before") and g.get("bounded_after")),
                           g.get("unsynced_nights", 0), g.get("cache_blocked_nights", 0))
        if cls in ("ORPHAN_LOCKED", "MIN_STAY_UNKNOWN"):
            out.append({"check": 1, "listing_id": g["listing_id"], "dates": g["gap_start"],
                        "nights": g["nights"], "min_stay": ms,
                        "classification": "CONFIRMED" if cls == "ORPHAN_LOCKED" else "PROBABLE",
                        "detail": cls})
    return out


# ---- 2. Unnecessary min-stay -------------------------------------------------
CUT_OFF_SHARE = Decimal("0.30")


def check_min_stay(min_stay: int, historical_los: list[int], listing_id=None, season=None) -> dict | None:
    """Flag when >= 30 % of the listing's past bookings (same season) were shorter than min-stay."""
    if not historical_los or min_stay <= 1:
        return None
    short = sum(1 for n in historical_los if n < min_stay)
    share = pct(short, len(historical_los))
    if share is not None and share >= CUT_OFF_SHARE:
        return {"check": 2, "listing_id": listing_id, "season": season, "min_stay": min_stay,
                "bookings": len(historical_los), "share_shorter": share,
                "median_los": median(historical_los), "classification": "CONFIRMED",
                "detail": f"{share:.0%} of past {season or ''} bookings were shorter than {min_stay} nights"}
    return None


# ---- 7. Forgotten overrides --------------------------------------------------
def check_overrides(overrides: list[dict], algorithm_price: dict, today: date,
                    far_days: int = 180, divergence=Decimal("0.25")) -> list[dict]:
    """overrides: PriceLabs DSO rows {date, price, price_type, min_stay?}.
    algorithm_price: date -> uncustomized price (where known)."""
    out, flat = [], defaultdict(list)
    for o in overrides:
        d = date.fromisoformat(str(o["date"])[:10])
        price = num_or_none(o.get("price"))
        reasons = []
        if (d - today).days > far_days:
            reasons.append(f"set {(d - today).days} days out")
        alg = num_or_none(algorithm_price.get(d.isoformat()))
        if price is not None and alg and str(o.get("price_type", "fixed")).lower().startswith("fix"):
            gap = abs(price - alg) / alg
            if gap > divergence:
                reasons.append(f"fixed price {price} is {gap:.0%} from algorithm {alg}")
            flat[price].append(d)
        if reasons:
            out.append({"check": 7, "date": d.isoformat(), "price": price,
                        "classification": "PROBABLE", "detail": "; ".join(reasons)})
    for price, ds in flat.items():
        if len(ds) >= 14:
            out.append({"check": 7, "date": f"{min(ds)}..{max(ds)}", "price": price,
                        "classification": "PROBABLE",
                        "detail": f"same fixed price on {len(ds)} dates: looks like a blanket override"})
    return out


# ---- 8. Channel inconsistency (PROXY) ----------------------------------------
SPREAD = Decimal("0.20")


def check_channels(res, start: date, end_excl: date, min_bookings: int = 2) -> list[dict]:
    """Revenue per night by channel for the same listing and arrival month.

    PROXY only: Besty revenue_amount includes fees differently by channel, and
    Hostaway channel markups are not visible to ZRI. A flag means 'look at the
    markup settings', not 'markup is wrong'.
    """
    agg = defaultdict(lambda: [D(0), 0, 0])     # (listing, month, channel) -> rev, nights, n
    for r in res:
        if not r.live or r.revenue is None or not (start <= r.arrival < end_excl) or r.nights > 27:
            continue
        k = (r.listing_id, r.arrival.strftime("%Y-%m"), r.channel)
        agg[k][0] += D(r.revenue); agg[k][1] += r.nights; agg[k][2] += 1
    by_lm = defaultdict(dict)
    for (l, m, ch), (rev, n, cnt) in agg.items():
        if cnt >= min_bookings and n:
            by_lm[(l, m)][ch] = rev / n
    out = []
    for (l, m), chans in by_lm.items():
        if len(chans) < 2:
            continue
        hi_ch, hi = max(chans.items(), key=lambda kv: kv[1])
        lo_ch, lo = min(chans.items(), key=lambda kv: kv[1])
        spread = (hi - lo) / hi
        if spread >= SPREAD:
            out.append({"check": 8, "listing_id": l, "month": m, "classification": "PROXY",
                        "detail": f"{lo_ch} ${lo:.0f}/night vs {hi_ch} ${hi:.0f}/night ({spread:.0%} lower)"})
    return out


# ---- 15. Internal competition ------------------------------------------------
def check_internal_competition(units: list[dict], occ_gap_min=Decimal("10")) -> list[dict]:
    """units: rows with building, bedrooms, occ_30, mkt_30, min, base, name.
    Flags a building/bedroom cluster when 2+ units trail market at the same time."""
    clusters = defaultdict(list)
    for u in units:
        if u.get("building") and u.get("bedrooms") is not None:
            clusters[(u["building"], int(u["bedrooms"]))].append(u)
    out = []
    for (bld, beds), us in clusters.items():
        if len(us) < 2:
            continue
        trailing = [u for u in us if u.get("occ_30") is not None and u.get("mkt_30") is not None
                    and D(u["mkt_30"]) - D(u["occ_30"]) >= occ_gap_min]
        if len(trailing) < 2:
            continue
        mins = [D(u["min"]) for u in us if u.get("min")]
        spread = (max(mins) - min(mins)) / max(mins) if mins else None
        out.append({"check": 15, "cluster": f"{bld} {beds}-BR", "units": len(us),
                    "trailing_market": len(trailing),
                    "names": [u["name"] for u in trailing], "min_price_spread": spread,
                    "classification": "CONFIRMED",
                    "detail": f"{len(trailing)} of {len(us)} units trail market 30d. Stagger changes: "
                              "move one unit, watch pick-up, then the next."})
    return out
