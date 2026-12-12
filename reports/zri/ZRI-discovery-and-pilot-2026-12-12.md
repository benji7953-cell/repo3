# ZEN Revenue Intelligence (ZRI): discovery and pilot report

**Date:** 12 Dec 2026 · **Mode:** read-only and shadow mode · **No live changes made.**

---

## 1. Executive summary

**Recommendation:** Benji should review the **21Cullen and Kayak minimum prices this week**. That is the biggest problem ZRI found that we can fix today with software we already pay for.

| # | Finding | Evidence | Decision owner |
|---|---|---|---|
| 1 | **21Cullen's floor is overriding PriceLabs.** The $439 minimum beats the algorithm on **78 of 83 open nights (94%)** over the next 90 days. Without the floor, PriceLabs would charge **$312 on average** ($229 for 13–21 Dec). | 0% booked for the next 10 days against a market at 47–62%. 30-day occupancy is 23% against a market of 49%. | Benji |
| 2 | **Kayak has the same problem.** Its $445 minimum compares with an algorithm price of $160–$316 on open nights. | 30-day occupancy is 33% against a market of 49%. | Benji |
| 3 | **There are orphan nights the current rules can't sell.** Kayak's 27 Dec is a 1-night gap with a 3-night minimum stay. Across the portfolio there are 25 bounded gaps of 1–3 nights in the next 30 days, 9 of them single nights. | Besty gaps, joined to PriceLabs groups | Nikki |
| 4 | **21 of the 74 listings syncing to PriceLabs have no group**, and the main groups are still named "2024-25". This suggests nobody has reviewed these settings since that season. | PriceLabs listing data | Nikki |
| 5 | **Owner terms aren't in any connected system.** The corporate calculator and the owner-floor check can't make decisions until they are. | Phase 1 audit | Benji |
| 6 | **The YouTube research couldn't run.** YouTube and most Darwin event sites are blocked from this environment. I've recorded no lessons, timestamps or event dates I couldn't verify. | Source register | Benji (allow the hosts) |

**Challenge:** a single annual floor set at dry-season level is a sound policy for July. In February it costs us bookings. The real fix is **seasonal floors**, plus a **separate long-stay price**. 21Cullen already accepted about $308 a night gross on a 66-night stay, which is below its own $439 floor, so the floor isn't really the owner's minimum.

Portfolio context (Besty, Dec 2025 – Nov 2026): **$6.82m revenue (+42% year on year), 20,434 nights (+12%), ADR $334.** July earned 5.5 times as much as February. The wet season (Dec–Mar) is 26% of nights but only 16% of revenue.

---

## 2. System and connector audit (tested, not assumed)

| System | Connected | Read | Write available | Tested result | Gaps / concerns |
|---|---|---|---|---|---|
| PriceLabs | ✅ | ✅ listings, prices, metrics, overrides, customisations, market | ⚠️ yes (overrides, customisations, listing data). **Not used.** | 74 listings syncing, push on | `recommended_base_price` sometimes "Unavailable" |
| Besty | ✅ | ✅ listings, gaps, occupancy, revenue, reservations, messages | ⚠️ yes. **Not used.** | 124 listings, 61 Besty-enabled | 42 of 61 listings have unsynced calendars for part of the next 30 days. Occupancy denominator is the 61 enabled listings, while revenue covers 101. Revenue includes fees, so it isn't accommodation-only. |
| Hostaway | Via PriceLabs/Besty only | Indirect | — | IDs match (PriceLabs id = Hostaway id) | **No direct access to channel markups or OTA promotions.** Blocks the channel-leakage audit. |
| Xero | ✅ | ✅ 1 org (ZLR Pty Ltd) | Read tools only | Connected | Owner statements and trust accounting not yet mapped |
| Stripe | ✅ | ✅ 1 live account | ⚠️ write exists. **Not used.** | Connected | Use for processing-fee verification only |
| GoHighLevel | ✅ | ✅ 1 location | ⚠️ | Connected | Lost-enquiry reasons not yet mapped |
| Slack, Gmail, Google Drive, Google Sheets | ✅ | ✅ | ⚠️ | Not exercised | Daily report would post here **only after approval** |
| Hostcase, Lovable | Lovable ✅, Hostcase ❌ | — | — | — | Hostcase not connected (claims only, not revenue) |
| YouTube / event sites | ❌ | — | — | Blocked | See section 14 |

**Duplicated functionality:** three systems produce an occupancy figure (PriceLabs, Besty and Hostaway), and they use different denominators. **Rule:** PriceLabs is the source for pace against the market, Besty for revenue and gaps, and Xero for money that has actually been received.

**Existing workflows to reuse:** the PriceLabs groups (rename and re-scope them, don't rebuild them), Besty's gap tool, and Besty gap-night offers (`export_gap_night_offers`), which are not yet reviewed.

---

## 3. Ranked training source register
See `zlr-revenue-manager/references/source-register.md`. The three seed videos are recorded as **NOT ACCESSED**. I retrieved no transcripts and recorded no timestamps. Ranking 15–25 videos wasn't possible without YouTube access.

## 4. Extracted rules
See `references/revenue-rules.md`. There are 8 rules (R001–R008), drawn from **ZLR's own data**, which sits at level 5 in the authority order and outranks YouTube. The external rules are parked as PENDING-SOURCE.

## 5. Conflicting or rejected advice
- "Discount every empty unit in a building": rejected, because our units compete with each other. Stagger the discounts instead.
- "Always fill 1-night orphans": conditional. Darwin turnover costs (for example 21Cullen's $349 cleaning fee) can exceed a wet-season single night, so run the stay economics first.
- Social-media trends as a trigger for a rate change: rejected. They can prompt a look, never a change.

## 6. Darwin demand calendar
See `references/darwin-seasonality.md`. The monthly pattern is verified from ZLR data. Event dates: only Darwin Festival (4–22 Aug 2027), Darwin Fringe (16–25 Jul 2027) and Million Dollar Fish (to 31 Mar 2027) were readable, all from Tourism NT. Cup Carnival, BASSINTHEGRASS, Supercars, public holidays and school terms are **unverified**.

## 7. Revenue leakage assessment

| Category | Classification | Detail |
|---|---|---|
| Floor overriding the algorithm (21Cullen, Kayak) | **Confirmed condition** | Two HIGH listings plus two MEDIUM high-floor listings (Sundaze, Vista), both of which currently beat the market, so leave them |
| Behind market pace, floor not the cause | **Confirmed condition, cause unknown** | 10 MEDIUM listings, e.g. OAKS 1406 and STU 516 at 0% for 30 days. **Check for owner blocks before assuming vacancy.** |
| Orphan locks | **Confirmed** (Kayak 27 Dec), **probable** (other 1-night gaps in the "no orphan" group) | Min-stay on the gap nights still needs confirming per listing |
| Unconverted inquiry | **Confirmed condition** | 21Cullen: Airbnb inquiry for 30 Dec – 6 Jan, $3,014 gross, not converted |
| Ungrouped or stale PriceLabs rules | **Confirmed condition** | 21 ungrouped, groups named "2024-25" |
| Channel markups, stacked promotions, cleaning-fee shortfall | **Not assessed** | No Hostaway channel data, no cleaning-cost data |

**No dollar value of leakage is claimed.** Until a floor change is made and measured, any figure would be hypothetical. For illustration only: if a lower floor sold 10 of 21Cullen's 78 floor-bound nights at the algorithm's average, that would be $3,124.60 gross accommodation. That's a sensitivity figure, not a forecast.

## 8. Draft Claude Code skill
`zlr-revenue-manager/` has a SKILL.md, 6 reference files, 6 scripts, 4 templates, a fixture of real 21Cullen price data, and tests. It is **not installed**.

## 9. Automated test results
`python3 -m pytest -q` → **33 passed**. The tests cover the KPI maths, Decimal rounding, managed/leased/partner splits, cleaning shortfall, break-even round trip, floor-binding on the real 21Cullen calendar, gap classification (including owner blocks and unsynced nights), pace sentinels, and the validation gate (owner floor, unverified calendar, live-change stop, Benji approval, expiry).

During the build I also checked my own arithmetic with a script and corrected one figure: the wet season's share of nights is 26%, not the 32% I first wrote.

---

## 10. Pilot property report: 21Cullen
**Identity confirmed:** LUX LAR 21 3-BR 4-BD IC (21Cullen). Besty 243097, Hostaway/PriceLabs 507167, on Airbnb only, no PriceLabs group, cleaning fee $349.
**Commercial rules: NOT confirmed.** There's no owner agreement in any system, so every rate recommendation stays blocked by the validation gate until one is.

| Setting | Value |
|---|---|
| Min / base / PriceLabs recommended base | $439 / $498 / $488 |
| Min-stay | 3 nights (to 19 Dec), 4 (20–26 Dec), 5 (from 27 Dec) |
| Date overrides, weekly/monthly discounts | None |

**Next 14 days (13–26 Dec)**

| Dates | Status | Published | PriceLabs algorithm | Issue |
|---|---|---|---|---|
| 13–21 Dec (9n) | Open | $439 | $195–$281 (avg $229) | Floor-bound on 100% of nights. 0% booked against a market at 47–62%. |
| 22–28 Dec (7n) | Booked (Airbnb, made 9 Dec) | — | — | Good: Christmas sold |

**Next 90 days (13 Dec – 12 Mar):** 83 open nights, 78 of them floor-bound. The algorithm averages $312.46 on those nights. Pace is behind the market at every window: 7 days 0% vs 47%, 30 days 23% vs 49%, 60 days 12% vs 34%, 90 days 8% vs 26%.

**History:** 1 May – 11 Sep was a 133-night direct stay ($63,559 gross). 30 Sep – 5 Dec was a 66-night Airbnb stay ($20,306 gross, about $308 a night). So long stays carried this property through 2026, and both were priced away from the $439 floor.

**Recommendations (shadow, not actioned)**

| # | Action | Owner | Due | Approval | Confidence |
|---|---|---|---|---|---|
| P1 | Reply to and try to convert the Airbnb inquiry for 30 Dec – 6 Jan ($3,014 gross). | Reservations lead | 13 Dec | None (it's within current rates) | HIGH |
| P2 | If P1 converts, set 29 Dec to a 1-night min-stay or offer it to the 22–29 Dec guest as an extension. | Nikki | When P1 converts | Nikki | HIGH |
| P3 | Decide a **wet-season floor** for 21Cullen (Dec–Mar), for example $299–$349. Confirm first that it's above the owner's minimum. Keep $439 or higher for May–Sep. | Benji | 16 Dec | **Benji** | MEDIUM: the floor binds, but the owner minimum is unknown |
| P4 | Add a monthly (28+ night) price so long-stay demand is captured on Airbnb and direct, not quoted by hand. | Benji / Taha | 19 Dec | Benji | MEDIUM |
| P5 | Put 21Cullen in a PriceLabs group with orphan-night handling. | Nikki | 19 Dec | Nikki | HIGH |

**Update, 12 Dec: wet-season floor using Benji's method (POL-001)**
The floor is the comparable furnished rent ($1,400/week), plus electricity at $25–$30 per guest per week and internet at $100/month, divided by 7. That gives **$217.58–$229.01 per night** for 4–6 guests, for both 21Cullen and Kayak, against current floors of $439 and $445.
- Over the next 90 days at 21Cullen, PriceLabs' own price drops below that floor on only **3–5 of 83 open nights** (its lowest is $195). A floor of about $229 would protect the owner on the weakest nights and leave the rest to PriceLabs.
- **To decide:** is the floor a published price or the owner's net? If it's net, gross it up for Airbnb commission and the ZLR fee. For example, $229 becomes about $337 at 15% and 20%, but those rates are examples, not verified terms.

**Backtest (wet vs dry, at equal lead times): not done.** The listing only started on 1 May 2026, so there's no wet-season history and STLY returns no data. Use Kayak or a CBD 3-bed with two years of history for the backtest.

---

## 11. Proposed Slack report (first issue, shadow, not posted)

> 💰 *ZEN REVENUE INTELLIGENCE*, Sat 12 Dec | Darwin | _Shadow mode_
>
> 🔴 *Decide (Benji)*
> • 21Cullen: the $439 floor overrides PriceLabs on 94% of open nights. 0% booked for the next 10 days vs a market at 47–62%. Ask: set a wet-season floor. (R001)
> • Kayak: the $445 floor vs a PriceLabs price of $160–$316. 30-day occupancy 33% vs a market of 49%. (R001)
>
> 🟠 *Fix (Nikki)*
> • Kayak 27 Dec: 1-night gap, 3-night minimum, unsellable. Open it as a 1-night stay or offer it as an extension. (R003)
> • 9 single-night gaps in the next 30 days. Confirm the min-stay on each.
> • OAKS 1406 and STU 516: 0% for the next 30 days. Check for owner blocks.
>
> 🟢 *Sell (Reservations)*
> • 21Cullen: Airbnb inquiry for 30 Dec – 6 Jan, $3,014 gross, unconverted. Reply today.
>
> ⚪ *Blocked:* owner floors and fees (Benji), Hostaway channel data.
>
> No live changes made.

## 12. Proposed Google Sheets dashboard
One spreadsheet, four tabs, built from the CSVs in `templates/`:
1. **Opportunity register**: seeded with OPP-001 to OPP-006.
2. **Approval register**: the decision, the approver, and the 7/14/30-day outcome.
3. **Floor audit**: daily output of `floor_audit.py` (see `reports/zri/floor-audit-2026-12-12.csv`).
4. **Owner terms**: per property: model (managed/leased/partner), fee %, owner minimum, cleaning cost. This tab unblocks R008 and the validation gate.

Not created yet. It needs your go-ahead.

## 13. Implementation roadmap

| Week | Deliverable | Owner | Done when |
|---|---|---|---|
| 1 (by 19 Dec) | Decide P1–P5. Fill in the owner-terms tab for the top 20 revenue listings and 21Cullen. | Benji / Nikki | Tab complete. Floors decided. |
| 2 | Shadow run every day. Nikki logs accept/reject/modify for each recommendation. | Nikki | 7 daily reports logged |
| 3 | Measure 7- and 14-day outcomes on the changed listings. Allow YouTube and nt.gov.au access, then complete Phase 2. | Benji | Outcome rows filled in |
| 4 | Go/no-go on installing the skill, then post the daily Slack report at 7am. | Benji | Approved in writing |
| 5+ | Backtest on listings with two years of history. Add Hostaway channel data. Then build the Corporate Sales and Leakage agents on the same data. | — | — |

## 14. Missing access and data
1. **Owner agreements and floors:** blocks every rate recommendation. *Owner: Benji.*
2. **Cleaning cost per turnover:** blocks the cleaning-leakage audit and the 1-night decision.
3. **Hostaway channel markups and OTA promotions:** blocks the channel-leakage audit.
4. **Network:** `www.youtube.com` and a transcript method, `nt.gov.au` (403), and the organiser sites for Darwin Cup, the Show, DAAF and Mindil. Phase 2 can't finish without them.
5. **Active listing list:** Besty has 124 listings, PriceLabs 74. Confirm which are live.
6. **Calendar sync:** 42 of 61 Besty-enabled listings have unsynced nights in the next 30 days.

## 15. Installation and rollback
Install (after the pilot is approved): `cp -r zlr-revenue-manager ~/.claude/skills/`
Roll back: `rm -rf ~/.claude/skills/zlr-revenue-manager`
The skill only reads, so rolling it back has no impact on any data.
