"""V1 engine 1: booking pace and lead time (from Besty reservations).

- On-the-books (OTB) nights for each forward window, as at a date.
- Same-time-last-year (STLY): the window shifted back 364 days (same weekday),
  counting only bookings made by as_of - 364.
- Like-for-like: only listings with stays in both years, so growth in the
  portfolio does not look like pace.
- STLY is reported as a range: low = bookings still live today; high = also
  bookings that were later cancelled (we do not know when they cancelled, so
  they may or may not have been on the books then).
- Lead-time profile of realised stays (nights-weighted), by season.

Reservations whose booking_at is missing or after arrival (bulk re-sync
stamps) are excluded from as-at counts and reported.
"""
from __future__ import annotations

from collections import Counter, defaultdict
from datetime import date, timedelta
from decimal import Decimal

from data_io import Reservation
from zri_core import lead_time_bucket, pct

WINDOWS = [(0, 3), (4, 7), (8, 14), (15, 30), (31, 60), (61, 90), (91, 180), (181, 365)]
STLY_SHIFT = timedelta(days=364)
AHEAD, BEHIND = Decimal("1.10"), Decimal("0.90")   # pace index thresholds


def _nights_in(r: Reservation, start: date, end_excl: date) -> int:
    a, b = max(r.arrival, start), min(r.departure, end_excl)
    return max(0, (b - a).days)


def otb_nights(res, as_of: date, start: date, end_excl: date, listings=None,
               include_cancelled=False) -> int:
    total = 0
    for r in res:
        if r.booked is None or r.booked > as_of:
            continue
        if listings is not None and r.listing_id not in listings:
            continue
        if r.live or (include_cancelled and r.status == "canceled"):
            total += _nights_in(r, start, end_excl)
    return total


def like_for_like_listings(res, as_of: date, active_now: set[int] | None = None) -> set[int]:
    """Listings with live stay nights in both the year before as_of and the year before that.

    Pass `active_now` (e.g. Besty ids of listings syncing in PriceLabs). Without
    it, offboarded listings drag current pace down: on 12 Dec 2026, 17 of 65
    listings with STLY bookings were no longer live.
    """
    cur, prev = set(), set()
    y1, y0 = as_of - timedelta(days=365), as_of - timedelta(days=730)
    for r in res:
        if not r.live:
            continue
        if _nights_in(r, y1, as_of):
            cur.add(r.listing_id)
        if _nights_in(r, y0, y1):
            prev.add(r.listing_id)
    both = cur & prev
    return both & active_now if active_now is not None else both


def pace_table(res, as_of: date, listings=None) -> list[dict]:
    rows = []
    for lo, hi in WINDOWS:
        s, e = as_of + timedelta(days=lo), as_of + timedelta(days=hi + 1)
        now = otb_nights(res, as_of, s, e, listings)
        ly_as_of = as_of - STLY_SHIFT
        stly_lo = otb_nights(res, ly_as_of, s - STLY_SHIFT, e - STLY_SHIFT, listings)
        stly_hi = otb_nights(res, ly_as_of, s - STLY_SHIFT, e - STLY_SHIFT, listings,
                             include_cancelled=True)
        idx_lo = pct(now, stly_hi)      # conservative: vs the higher STLY
        idx_hi = pct(now, stly_lo)
        if idx_hi is not None and idx_hi < BEHIND:
            signal = "BEHIND"
        elif idx_lo is not None and idx_lo > AHEAD:
            signal = "AHEAD"
        elif idx_lo is None and idx_hi is None:
            signal = "NO_STLY"
        else:
            signal = "IN_LINE"
        rows.append({"window": f"{lo}-{hi}", "otb_nights": now, "stly_low": stly_lo,
                     "stly_high": stly_hi, "pace_index_low": idx_lo, "pace_index_high": idx_hi,
                     "signal": signal})
    return rows


def pickup(res, as_of: date, days: int, horizon: int = 365, listings=None) -> dict:
    """Nights booked in the last `days` for arrivals in the next `horizon` days, vs STLY."""
    def _p(ref: date) -> int:
        n = 0
        for r in res:
            if not r.live or r.booked is None:
                continue
            if listings is not None and r.listing_id not in listings:
                continue
            if ref - timedelta(days=days) < r.booked <= ref:
                n += _nights_in(r, ref, ref + timedelta(days=horizon))
        return n
    return {"days": days, "pickup_nights": _p(as_of), "stly_pickup_nights": _p(as_of - STLY_SHIFT)}


def season(d: date) -> str:
    """Darwin: wet = Nov-Apr, dry = May-Oct."""
    return "dry" if 5 <= d.month <= 10 else "wet"


def lead_time_profile(res, start: date, end_excl: date, listings=None) -> dict:
    """Share of stayed nights by lead-time bucket, split by season of arrival."""
    by = defaultdict(Counter)
    for r in res:
        if not r.live or r.booked is None or not (start <= r.arrival < end_excl):
            continue
        if listings is not None and r.listing_id not in listings:
            continue
        by[season(r.arrival)][lead_time_bucket((r.arrival - r.booked).days)] += r.nights
    out = {}
    for s, c in by.items():
        tot = sum(c.values())
        out[s] = {k: pct(v, tot) for k, v in sorted(c.items(), key=lambda kv: _bucket_order(kv[0]))}
        out[s]["_nights"] = tot
    return out


def _bucket_order(label: str) -> int:
    order = ["0-3", "4-7", "8-14", "15-30", "31-60", "61-90", "91-180", "181-365", "365+"]
    return order.index(label) if label in order else 99


def data_quality(res) -> dict:
    c = Counter(r.booked_raw_issue for r in res)
    return {"total": len(res), "booking_date_missing": c["missing"],
            "booking_date_after_arrival": c["after_arrival"]}


def listing_pace(res, as_of: date, window=(0, 90)) -> dict[int, dict]:
    s, e = as_of + timedelta(days=window[0]), as_of + timedelta(days=window[1] + 1)
    out = {}
    ids = {r.listing_id for r in res}
    for lid in ids:
        now = otb_nights(res, as_of, s, e, {lid})
        ly = otb_nights(res, as_of - STLY_SHIFT, s - STLY_SHIFT, e - STLY_SHIFT, {lid})
        out[lid] = {"otb": now, "stly": ly, "index": pct(now, ly)}
    return out
