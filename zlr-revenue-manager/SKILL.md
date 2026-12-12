---
name: zlr-revenue-manager
description: ZEN Revenue Intelligence (ZRI) for Zen Luxury Retreats, Darwin. Use when asked to audit revenue, find revenue leakage, review PriceLabs floors/min-stays, find orphan or gap nights, check booking pace against market, compare corporate/extended stays with short stays, or prepare the daily/weekly revenue report. Read-only and approval-gated: never changes live prices, restrictions, calendars, CRM or guest messages.
status: DRAFT v0.1 — shadow mode. Not installed. Benji approves activation.
---

# ZLR Revenue Manager (ZRI)

## Hard rules
1. **Read-only.** Never call a write tool on PriceLabs, Hostaway, Besty, GHL, Stripe or Xero. Recommendations go to the approval register only.
2. **No model arithmetic.** Every money, occupancy or rate figure comes from `scripts/` (Decimal maths) or a system's canonical metric tool (Besty `compute_*`, PriceLabs metrics).
3. **Authority order** (higher wins; conflicts go to Benji): law/contract → owner agreement → approved ZLR policy → property floors/restrictions → ZLR history → Darwin market data → software docs → educators/YouTube → social trends. See `references/revenue-rules.md`.
4. **Never invent** a fee, owner floor, agreement term, event date, timestamp or source. Unknown = `UNVERIFIED`, and the recommendation is blocked by `scripts/validation.py`.
5. **No guest PII** in reports, registers or commits.
6. ClickUp and Breezeway are retired. Do not route work to them.

## Data map (tested 12 Dec 2026)
| Need | Tool | Notes |
|---|---|---|
| Listing IDs | Besty `list_listings`, PriceLabs `get_listings` | Besty id ≠ PriceLabs id. PriceLabs id = Hostaway id (`pms_id`). |
| Floors, base, fwd occupancy vs market | PriceLabs `get_listing_data` | Portfolio in one call. `recommended_base_price` can be `"Unavailable"`. |
| Daily price, algorithm price, min-stay | PriceLabs `get_listing_prices` | `user_price = -1` = booked/blocked. |
| Overrides / customizations | PriceLabs `get_listing_date_overrides`, `get_customizations` | |
| Pace by lead time | PriceLabs `get_listing_performance_metrics` | Keys are days-from-today; `-2`/`-4` = no data. |
| Gaps / orphans | Besty `compute_calendar_gaps` | Rows with `unsynced_nights > 0` are NOT confirmed vacancy. |
| Revenue, occupancy | Besty `compute_revenue_summary`, `compute_occupancy` | Occupancy denominator = Besty-enabled listings only. |
| Reservations | Besty `export_reservations` | Max 730-day window. Keep `include_pii` false. |
| Finance | Xero (1 org), Stripe (live, read only) | Owner terms are not in any connected system yet. |

## Workflows (proposed commands — not installed)
| Command | Does | Script |
|---|---|---|
| `/zlr-pricing-review` | Floor-binding + pace audit, portfolio | `floor_audit.py`, `booking_pace.py` |
| `/zlr-gap-nights` | Orphans locked by min-stay, next 30 days | `gap_analysis.py` |
| `/zlr-revenue-audit` | Both above + revenue summary → opportunity register | all |
| `/zlr-corporate-quote` | Corporate vs short-stay economics | `corporate_comparison.py` |
| `/zlr-event-forecast` | Events in next 180 days vs pace | `references/darwin-seasonality.md` |
| `/zlr-channel-leakage` | Channel mix, markups, stacked promos | BLOCKED: needs Hostaway channel-markup access |
| `/zlr-weekly-revenue` | Weekly management report | `templates/weekly-report.md` |

## Daily run (shadow mode)
1. `get_listing_data` (syncing, not hidden) → save JSON → `python scripts/floor_audit.py file.json --csv out.csv`.
2. For each HIGH listing: `get_listing_prices` next 90 days → `floor_binding_share()`; `get_listing_performance_metrics` → `pace()`.
3. `compute_calendar_gaps` next 30 days, `bounded_only`, `max_nights 3`, `split_at_blocks` → `gap_analysis.py` with min-stay from step 2.
4. Build each recommendation with every field in `validation.REQUIRED_FIELDS`; run `validate()`. Only clean ones go to the register; blocked ones list their blockers.
5. Fill `templates/daily-report.md`. Exceptions only. End with "No live changes made."

## Ownership
Nikki: operational recommendations (min-stays, gaps, calendar). Benji: any rate, floor or commercial change. Taha: corporate quotes/extensions.

Detail lives in `references/`. Load only what the task needs.
