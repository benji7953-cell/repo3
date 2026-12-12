"""Floor-binding audit (rule ZRI-R001 / ZRI-R002).

Input: PriceLabs listing payload (get_listing_data JSON) and, optionally,
per-listing price calendars (get_listing_prices JSON).

Flags listings where the PriceLabs minimum price is likely overriding the
algorithm (min close to base) while forward occupancy trails the market.
Pure read-only analysis: it never calls an API and never changes a price.

Usage: python floor_audit.py listings.json [--prices prices_dir] [--csv out.csv]
"""
from __future__ import annotations

import argparse
import csv
import json
import sys
from decimal import Decimal
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from zri_core import D, money, num_or_none  # noqa: E402

# Thresholds are review triggers, not pricing policy. Tune after the pilot.
MIN_TO_BASE_ALERT = Decimal("0.80")   # min >= 80 % of base
OCC_GAP_ALERT = Decimal("15")         # listing 30-day occupancy >= 15 pts below market


def _pct(s) -> Decimal | None:
    return num_or_none(s)


def load_listings(path: str) -> list[dict]:
    raw = json.loads(Path(path).read_text())
    if isinstance(raw, dict) and "data" in raw:
        raw = raw["data"]
    if isinstance(raw, dict) and "listings" in raw:
        raw = raw["listings"]
    return raw


def floor_binding_share(price_rows: list[dict], floor) -> dict:
    """How often the PriceLabs minimum price overrides the algorithm.

    A night is floor-bound when it is open (user_price > 0), the published
    price sits at the floor (within $1), and PriceLabs' uncustomized_price
    is below the floor. Returns counts plus the average algorithm price on
    floor-bound nights (what PriceLabs would have published without the floor).
    """
    f = D(floor)
    bound, open_n, unc_sum = 0, 0, Decimal("0")
    for r in price_rows:
        up = num_or_none(r.get("user_price"))
        if up is None or up <= 0:
            continue
        open_n += 1
        unc = num_or_none(r.get("uncustomized_price"))
        if unc is not None and unc < f and abs(up - f) <= 1:
            bound += 1
            unc_sum += unc
    return {
        "open_nights": open_n,
        "floor_bound_nights": bound,
        "floor_bound_share": (D(bound) / open_n).quantize(Decimal("0.01")) if open_n else None,
        "avg_algorithm_price_when_bound": money(unc_sum / bound) if bound else None,
    }


def audit(listings: list[dict]) -> list[dict]:
    out = []
    for l in listings:
        mn, base = l.get("min"), l.get("base")
        if not mn or not base:
            continue
        ratio = (D(mn) / D(base)).quantize(Decimal("0.01"))
        o30, m30 = _pct(l.get("occupancy_next_30")), _pct(l.get("market_occupancy_next_30"))
        o7, m7 = _pct(l.get("occupancy_next_7")), _pct(l.get("market_occupancy_next_7"))
        gap30 = (m30 - o30) if (o30 is not None and m30 is not None) else None
        flags = []
        if ratio >= MIN_TO_BASE_ALERT:
            flags.append("HIGH_FLOOR")
        if gap30 is not None and gap30 >= OCC_GAP_ALERT:
            flags.append("TRAILING_MARKET_30D")
        rec = num_or_none(l.get("recommended_base_price"))
        if rec and D(base) > D(rec) * Decimal("1.15"):
            flags.append("BASE_ABOVE_RECOMMENDED")
        if not l.get("group"):
            flags.append("NO_GROUP")
        priority = "HIGH" if {"HIGH_FLOOR", "TRAILING_MARKET_30D"} <= set(flags) else (
            "MEDIUM" if "TRAILING_MARKET_30D" in flags or "HIGH_FLOOR" in flags else "LOW")
        out.append({
            "listing_id": l["id"], "name": l["name"].split(" -- ")[0],
            "bedrooms": l.get("no_of_bedrooms"), "min": money(mn), "base": money(base),
            "recommended_base": money(rec) if rec else "", "min_to_base": ratio,
            "occ_7": o7, "mkt_7": m7, "occ_30": o30, "mkt_30": m30,
            "occ_gap_30": gap30, "group": l.get("group") or "", "flags": "|".join(flags),
            "priority": priority,
        })
    order = {"HIGH": 0, "MEDIUM": 1, "LOW": 2}
    out.sort(key=lambda r: (order[r["priority"]], -(r["occ_gap_30"] or 0)))
    return out


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("listings")
    ap.add_argument("--csv")
    a = ap.parse_args(argv)
    rows = audit(load_listings(a.listings))
    if a.csv:
        with open(a.csv, "w", newline="") as f:
            w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
            w.writeheader()
            w.writerows(rows)
    for r in rows:
        if r["priority"] != "LOW":
            print(f'{r["priority"]:6} {r["name"][:40]:40} min {r["min"]:>8} base {r["base"]:>8} '
                  f'ratio {r["min_to_base"]} occ30 {r["occ_30"]} vs mkt {r["mkt_30"]} [{r["flags"]}]')
    print(f"\n{len(rows)} listings audited; "
          f"{sum(r['priority']=='HIGH' for r in rows)} HIGH, "
          f"{sum(r['priority']=='MEDIUM' for r in rows)} MEDIUM")


if __name__ == "__main__":
    main()
