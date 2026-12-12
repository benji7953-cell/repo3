# Changelog
## 0.2.0 — 2026-12-12 (v1 scope, Phase 2A/2B)
- PriceLabs connector guard: write tools blocked (`guard.py`, repo `.claude/settings.json` deny list).
- Source-of-truth rules: identity, floors and terms from Mother Tracker/Hostaway/Besty; PriceLabs-vs-Besty crosswalk flags mismatches.
- New: booking pace & lead-time engine, weekly settings audit (A1–A7), owner-acquisition projector, leakage checks 1, 2, 7, 8 (proxy), 15, matched control group + DiD.
- `zri_v1.py` runner. Corporate calculator moved to `scripts/v2/`. 70 tests.
## 0.1.1 — 2026-12-12
- POL-001 wet-season floor (rent-equivalent) per Benji; `rent_equivalent_floor`, `gross_up_for_fees`; 35 tests.

## 0.1.0 — 2026-12-12
- First draft. Discovery against live connectors (read-only).
- Floor audit, gap analysis, booking pace, corporate calculator, validation gate.
- 33 tests passing. Pilot: 21Cullen.
