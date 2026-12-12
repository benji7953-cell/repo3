"""ZRI v1 runner. Read-only: takes saved exports, prints JSON. Never calls a live system.

  python scripts/zri_v1.py pace --reservations res.csv --pricelabs pl.json --as-of 2026-12-12
  python scripts/zri_v1.py settings-audit --pricelabs pl.json --besty besty.json \
         --groups groups.json --nudges nudges.json
  python scripts/zri_v1.py channels --reservations res.csv --as-of 2026-12-12
"""
import argparse
import json
import sys
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from data_io import crosswalk, load_json, load_reservations  # noqa: E402
from leakage import check_channels  # noqa: E402
from pace_engine import (data_quality, lead_time_profile, like_for_like_listings,  # noqa: E402
                         pace_table, pickup)
from settings_audit import run as settings_run  # noqa: E402


def _live_besty_ids(pl_path, besty_path):
    rows, _ = crosswalk(load_json(pl_path), load_json(besty_path))
    return {r["besty_id"] for r in rows if r.get("besty_id") is not None}


def cmd_pace(a):
    res = load_reservations(a.reservations)
    as_of = date.fromisoformat(a.as_of)
    active = _live_besty_ids(a.pricelabs, a.besty) if a.pricelabs and a.besty else None
    lfl = like_for_like_listings(res, as_of, active_now=active)
    return {"as_of": a.as_of, "like_for_like_listings": len(lfl),
            "pace": pace_table(res, as_of, lfl),
            "pickup": [pickup(res, as_of, d, listings=lfl) for d in (7, 14, 28)],
            "lead_time_last_12m": lead_time_profile(res, as_of - timedelta(days=365), as_of, lfl),
            "data_quality": data_quality(res)}


def cmd_settings(a):
    return settings_run(load_json(a.pricelabs), load_json(a.groups), load_json(a.nudges),
                        load_json(a.besty), datetime.now(timezone.utc))


def cmd_channels(a):
    as_of = date.fromisoformat(a.as_of)
    out = check_channels(load_reservations(a.reservations), as_of - timedelta(days=365), as_of)
    return {"classification": "PROXY (realised ADR, not Hostaway markup settings)",
            "flagged": len(out), "findings": out}


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = p.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("pace")
    s.add_argument("--reservations", required=True)
    s.add_argument("--as-of", required=True)
    s.add_argument("--pricelabs")
    s.add_argument("--besty")
    s = sub.add_parser("settings-audit")
    for f in ("pricelabs", "besty", "groups", "nudges"):
        s.add_argument(f"--{f}", required=True)
    s = sub.add_parser("channels")
    s.add_argument("--reservations", required=True)
    s.add_argument("--as-of", required=True)
    a = p.parse_args(argv)
    out = {"pace": cmd_pace, "settings-audit": cmd_settings, "channels": cmd_channels}[a.cmd](a)
    print(json.dumps(out, indent=2, default=str))


if __name__ == "__main__":
    main()
