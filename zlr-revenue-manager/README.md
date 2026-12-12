# zlr-revenue-manager (ZRI) — draft skill

Status: **DRAFT v0.1, shadow mode.** Built 12 Dec 2026. Not installed as a Claude skill.

- `SKILL.md` — what Claude follows.
- `scripts/` — deterministic maths (Python 3.10+, standard library only).
- `tests/` — `python3 -m pytest -q` (35 tests).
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
