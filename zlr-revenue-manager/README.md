# zlr-revenue-manager (ZRI) — draft skill

Status: **v0.2.0 (v1 scope), shadow mode.** 12 Dec 2026. Not installed as a Claude skill.

- `SKILL.md` — what Claude follows.
- `scripts/` — deterministic maths (Python 3.10+, standard library only).
- `scripts/zri_v1.py` — read-only runner: `pace`, `settings-audit`, `channels` (see SKILL.md).
- `scripts/v2/` — parked for v2 (corporate calculator). Not part of v1.
- `tests/` — `python3 -m pytest -q` (70 tests).
- `../.claude/settings.json` — denies the PriceLabs write tools for this repo.
- `references/` — rules, sources, seasonality, groups, controls, policies (policies await Benji).
- `templates/` — daily/weekly reports, approval and opportunity registers.
- `data/samples/` — real PriceLabs extract for 21Cullen (no guest data) used by tests.

## Install (only after Benji approves the pilot)
```bash
cp -r zlr-revenue-manager ~/.claude/skills/
```
## Rollback
```bash
rm -rf ~/.claude/skills/zlr-revenue-manager
```
The skill writes nothing to live systems, so rollback has no data impact.
