# Market Selection — Reference Data

## Google Sheet
- **Sheet name:** BH Land Group - Claude Market Research (Private)
- **Sheet ID:** 1HftVs-01KLzYDNpvsQ__vfwc-Rg-4bifSaucUZM3-ho
- **Worksheet:** Sheet1
- **Row update rule:** Individual row updates only (batch updates fail due to Zapier schema issues)
- **Sort order:** Strategy Rank ascending (1 = best)
- **Columns:** 31 total (see skills/market_selection.md for full column spec)

## Airtable — DO NOT WRITE
- **Prime Data Table ID:** tbltx9dlIpuX4GYuC
- **Base ID:** appWIQ3Ulr221EqkB
- **Records:** 120 existing market records
- **Rule:** READ ONLY during market selection. Do NOT create duplicate records. All market selection output goes to the Google Sheet only.

## Land Portal Metrics — Target Thresholds

| Metric | Target | Notes |
|--------|--------|-------|
| PPA 2-5ac | > $5,000 | Enough margin to work with |
| Population Density | 50-150 | Rural-suburban fringe sweet spot |
| Absorption 5-10ac (90d) | > 50% | Product is moving |
| Sales Density 3yr | > 400 | Consistent deal flow |
| STR (Sale-to-List Ratio) | > 1.0 | Seller's market signal |
| DOM 90d | < 100 days | Not sitting forever |

These are holistic targets, not hard cutoffs. A county can miss one and still rate BEST if others are strong.

## Spread Formulas

### Strategy A (6-20 acre parcels)
```
Spread A = Avg PPA (1-2ac) / Avg PPA (5-10ac)
```
- Buy 5-10ac parcels, sell 1-5ac lots
- 2x+ = Strong, 1.5-2x = Decent, <1.5x = Weak

### Strategy B (20+ acre parcels)
```
Spread B = Avg PPA (5-10ac) / Avg PPA (20-50ac)
```
- Buy 20-50ac parcels, sell 5-15ac lots
- 2x+ = Strong, 1.5-2x = Decent, <1.5x = Weak

## Rating and Ranking Methodology

### Ratings
- **BEST** — Spread 2x+, STR >1, absorption >50%, DOM <100, sales density >400
- **GOOD** — Spread 1.5-2x, most metrics decent, 1-2 weaknesses OK
- **AVERAGE** — Spread <1.5x or multiple weak metrics. Do not research further.

### Strategy Rank (combined score)
LP Rating x Feasibility = final rank. Market metrics alone don't matter without execution ability.
- BEST + HIGH = Rank 1-3
- BEST + MODERATE = Rank 4-6
- GOOD + HIGH = Rank 5-8
- GOOD + MODERATE = Rank 7-10
- GOOD + LOW = Rank 10+
- AVERAGE = No rank (gray)

### Color Coding
- Green = HIGH feasibility
- Yellow = MODERATE feasibility
- Red = LOW / NOT VIABLE
- Gray = AVERAGE (not researched)

## Andrew Short Territory — Flag List

| County | State | Reason |
|--------|-------|--------|
| Hendricks | IN | 3 active subdivisions — Andrew's primary territory |
| Marion | IN | Indianapolis metro core |
| Johnson | IN | Indianapolis metro |
| Shelby | IN | Indianapolis metro |
| Madison | IN | Indianapolis metro |

**Action:** Flag as "ANDREW TERRITORY — CHECK BEFORE PURSUING" in Notes column. Do NOT remove from list. Aaron decides.

## Metro-Circle Method (Stephen's Method)

Used in DISCOVER mode when Aaron wants to find new counties (not just research provided ones):
1. Take a target metro (e.g., "Columbus OH")
2. Draw a 30-60 mile radius circle around metro center
3. Identify all counties within that radius
4. Look up FIPS codes for each county
5. Run full Land Portal research on each
6. Score and rank
7. Return ranked list to Aaron for approval before deeper research

## Shared Access Drive Terminology by State

| State | Primary Term | Notes |
|-------|-------------|-------|
| Ohio | Common Access Drive (CAD) | — |
| Indiana | Common Access Drive (CAD) | — |
| Pennsylvania | Private driveway easement | Also: private local road |
| Wisconsin | Private road | Requires CSM (Certified Survey Map) |
| North Carolina | Private driveway easement | — |
| South Carolina | Shared driveway | Also: private residential access road |
| Tennessee | Common driveway easement | — |
| Georgia | Private drive easement | — |
| Illinois | Shared Access Easement | — |

Full alias search list: Common Access Drive, CAD, Private Road, Access Easement, Ingress/Egress Easement, Shared Driveway, Flag Lot Access, Panhandle Access, Private Lane, Private Unpaved Road, Shared Access Easement, Private Drive, Private Road Easement, Shared Driveway Easement
