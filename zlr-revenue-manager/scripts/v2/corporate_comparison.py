"""Corporate / extended-stay vs short-stay comparison (Phase 6).

Reads a JSON scenario file. Every commercial input must be supplied and
marked verified; unverified inputs are reported, never silently defaulted.

Usage: python corporate_comparison.py scenario.json
Scenario format: see ../data/samples/corporate_scenario_template.json
"""
from __future__ import annotations

import json
import sys
from decimal import Decimal
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from zri_core import D, StayTerms, money, stay_economics  # noqa: E402

REQUIRED = ["nightly_rate", "nights", "channel_commission", "payment_processing",
            "management_fee", "cleaning_fee_charged", "cleaning_cost"]


def build_terms(opt: dict) -> tuple[StayTerms, list[str]]:
    missing = [k for k in REQUIRED if k not in opt]
    if missing:
        raise ValueError(f'{opt.get("name", "?")}: missing {missing}')
    unverified = [k for k in REQUIRED if k not in opt.get("verified", [])]
    t = StayTerms(
        nightly_rate=D(opt["nightly_rate"]), nights=int(opt["nights"]),
        channel_commission=D(opt["channel_commission"]),
        payment_processing=D(opt["payment_processing"]),
        management_fee=D(opt["management_fee"]),
        cleaning_fee_charged=D(opt["cleaning_fee_charged"]),
        cleaning_cost=D(opt["cleaning_cost"]),
        mid_stay_cleans=int(opt.get("mid_stay_cleans", 0)),
        variable_cost_per_night=D(opt.get("variable_cost_per_night", 0)),
        model=opt.get("model", "managed"),
    )
    return t, unverified


def compare(scenario: dict) -> list[dict]:
    """Normalise every option to the same window so vacancy is priced in.

    window_nights: the calendar window being sold (e.g. 30).
    Short-stay options supply expected nights sold (<= window) per scenario
    (conservative / expected / optimistic) via `nights`.
    """
    window = int(scenario["window_nights"])
    rows = []
    for opt in scenario["options"]:
        t, unverified = build_terms(opt)
        if t.nights > window:
            raise ValueError(f'{opt["name"]}: nights exceed window')
        r = stay_economics(t)
        rows.append({
            "option": opt["name"], "case": opt.get("case", "expected"),
            "nights_sold": t.nights, "vacant_nights": window - t.nights,
            "gross": r.gross_accommodation, "owner_net": r.owner_net,
            "zlr_contribution": r.zlr_contribution,
            "owner_per_window_night": money(r.owner_net / window),
            "zlr_per_window_night": money(r.zlr_contribution / window),
            "unverified_inputs": unverified, "notes": r.notes,
        })
    return rows


def main(argv=None):
    path = (argv or sys.argv[1:])[0]
    sc = json.loads(Path(path).read_text())
    rows = compare(sc)
    best_owner = max(rows, key=lambda r: r["owner_net"])
    best_zlr = max(rows, key=lambda r: r["zlr_contribution"])
    for r in rows:
        flag = " [UNVERIFIED: " + ",".join(r["unverified_inputs"]) + "]" if r["unverified_inputs"] else ""
        print(f'{r["option"]:28} {r["case"]:12} sold {r["nights_sold"]:>3} gross {r["gross"]:>10} '
              f'owner {r["owner_net"]:>10} zlr {r["zlr_contribution"]:>9}{flag}')
    print(f'\nHighest owner return: {best_owner["option"]} ({best_owner["case"]})')
    print(f'Highest ZLR contribution: {best_zlr["option"]} ({best_zlr["case"]})')
    if any(r["unverified_inputs"] for r in rows):
        print("NOT DECISION-READY: verify flagged inputs against the owner agreement and channel settings.")


if __name__ == "__main__":
    main()
