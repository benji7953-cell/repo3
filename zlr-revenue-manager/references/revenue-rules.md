# ZRI revenue rules

Status key: **VALIDATED-ZLR** (proven on ZLR data) · **OBSERVED** (seen in ZLR data, not yet back-tested) · **PENDING-SOURCE** (external, not yet verified) · **REJECTED**.

Authority order (higher wins): 1 law/contract · 2 owner agreement · 3 approved ZLR policy · 4 property floor/restriction · 5 ZLR history · 6 Darwin market data · 7 software docs · 8 educators/YouTube · 9 social trends. A level 6–9 rule can never override 1–4; conflicts go to Benji.

| ID | Rule | Data needed | Exceptions / risks | Status | Confidence |
|---|---|---|---|---|---|
| ZRI-R001 | **Floor-binding:** if the PriceLabs min price beats the algorithm on ≥50 % of open nights in the next 30 days AND 30-day occupancy trails market by ≥15 pts, raise for review. | `get_listing_data`, `get_listing_prices` | Floor may be an owner-agreed minimum (level 2). Never propose below a verified owner floor. | OBSERVED (21Cullen 94 %, Kayak) | HIGH that it binds; MEDIUM on cause |
| ZRI-R002 | **Seasonal floors:** one annual min price set at dry-season level blocks wet-season sales. Review floors at each season change (Apr, Nov). | price calendar, revenue by month | Long-stay value may justify a high short-stay floor; model it with `corporate_comparison.py`. | OBSERVED | MEDIUM |
| ZRI-R003 | **Orphan lock:** a bounded gap shorter than the min-stay is unsellable. Gap-night min-stay should be ≤ gap length. | `compute_calendar_gaps`, `min_stay` per night | 1-night gaps may cost more to turn than they earn; check cleaning cost first. | OBSERVED (Kayak 27 Dec) | HIGH |
| ZRI-R004 | **Pace:** listing occupancy ≥15 pts behind market at equal lead time = price/restriction problem; ≥15 ahead = possible underpricing. | performance metrics | Small denominators (1 listing, 7 nights) are noisy; use 30+ days. | OBSERVED | MEDIUM |
| ZRI-R005 | **Unsynced = unknown:** never count nights with no synced calendar as vacancy. | Besty `unsynced_nights` | — | VALIDATED (Besty documented behaviour) | HIGH |
| ZRI-R006 | **Ungrouped listings** miss portfolio rules (orphan handling, last-minute). Every live listing needs a PriceLabs group. | `group` field | Some listings may be deliberately bespoke; record why. | OBSERVED (21 of 74 ungrouped) | MEDIUM |
| ZRI-R007 | **Stale rule names** ("2024-25") signal settings nobody has reviewed. Review annually. | group names | — | OBSERVED | MEDIUM |
| ZRI-R008 | **Corporate vs short-stay:** compare on owner net and ZLR contribution per *window* night (vacancy included), never on nightly rate. | verified owner terms | Blocked until owner terms are in a system. | PENDING-DATA | — |
| ZRI-X001 | External booking-pace, seasonal-restriction and mid-term pricing lessons from the three seed videos. | transcripts | Not accessible from this environment. Do not cite until verified. | PENDING-SOURCE | — |

## Rejected / conflicting advice
| Advice | Why rejected for ZLR |
|---|---|
| "Discount the whole building when several units are empty" | Skytower-style clusters compete with each other. Stagger: drop one or two units first, check pick-up, then the next. |
| "Always fill orphan nights with 1-night stays" | Darwin turnover cost (e.g. 21Cullen cleaning fee $349) can exceed a 1-night wet-season rate. Run `stay_economics` first. |
| Social-media demand spikes as a rate trigger | Level 9. Can trigger a look, never a rate change. |
