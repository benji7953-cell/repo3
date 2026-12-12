# Source register

| # | Source | Type | Accessed | Status | Used for |
|---|---|---|---|---|---|
| S1 | PriceLabs account (MCP) — listing data, prices, metrics, overrides, customizations | ZLR system | 2026-12-12 | VERIFIED live read | R001–R007 |
| S2 | Besty (MCP) — listings, gaps, occupancy, revenue, reservations | ZLR system | 2026-12-12 | VERIFIED live read | R003, R005, portfolio KPIs |
| S3 | Xero (1 org), Stripe (1 live account), GHL (1 location) | ZLR systems | 2026-12-12 | Connected; not yet queried for revenue | Phase 5 finance |
| S4 | Freewyld Foundry — Daily Pricing Framework https://www.youtube.com/watch?v=1zT1PjYx7ow | Video | — | **NOT ACCESSED** (YouTube not reachable from this environment) | Pending |
| S5 | PriceLabs — Changing Seasons & Minimum Stay Rules https://www.youtube.com/watch?v=XAueaBcxTrU | Video | — | **NOT ACCESSED** | Pending |
| S6 | PriceLabs — Revenue Management for Mid-Term Rentals https://www.youtube.com/watch?v=dFA9zF-TQbE | Video | — | **NOT ACCESSED** | Pending |
| S7 | Tourism NT "What's on" — https://northernterritory.com/ | Tourism listing | 2026-12-12 | Read; secondary source | Darwin Festival 2027 dates |
| S8 | nt.gov.au (public holidays, school terms) | Government | 2026-12-12 | **BLOCKED** (HTTP 403) | Pending |
| S9 | darwinfestival.org.au, darwincup.com.au, darwinshow.com.au, daaf.com.au, mindil.com.au | Organisers | 2026-12-12 | **BLOCKED / empty** | Pending |

No timestamps, transcripts or quotes are recorded for S4–S6 because none were retrieved. To complete Phase 2: allow `www.youtube.com` (and a transcript method) in the environment, or paste transcripts, then extract rules into `revenue-rules.md` with verified timestamps.

## Optional repositories (not installed)
| Repo | Purpose | Recommendation |
|---|---|---|
| jdepoix/youtube-transcript-api | Pull captions | Useful once YouTube is reachable. Review licence/deps before use. |
| yt-dlp/yt-dlp | Metadata/captions | Heavier; only if the above fails. |
| anthropics/skills | Skill structure reference | Followed its SKILL.md + references pattern. |
| mvanhorn/last30days-skill | Trend research | Level 9 input only. Low priority. |
