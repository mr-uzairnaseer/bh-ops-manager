# Market Selection Skill — Land Portal County Research & Ranking

## Overview
Research and rank counties for BH Land Group land acquisition using Land Portal market data, subdivision feasibility analysis, and dual-strategy spread scoring.

## Two Strategy Contexts

### Strategy A (6-20 Acre Parcels)
- **Buy-side product:** 5-10 acre parcels
- **Sell-side product:** 1-5 acre lots (3-5 lots per parcel via minor subdivision + shared access drive)
- **Key metric:** Strategy A Spread = Avg PPA (1-2ac) / Avg PPA (5-10ac)
- **Target:** 2x+ spread minimum
- This is the smaller, quicker-flip strategy. More parcels available, faster exit.

### Strategy B (20+ Acre Parcels)
- **Buy-side product:** 20-50 acre parcels
- **Sell-side product:** 5-15 acre lots (3-8+ lots per parcel via minor subdivision)
- **Key metric:** Strategy B Spread = Avg PPA (5-10ac) / Avg PPA (20-50ac)
- **Target:** 2x+ spread minimum
- Larger deals, more lots, higher total profit per deal but more capital required.

Both strategies are scored INDEPENDENTLY for every county. A county may be BEST for Strategy A but only GOOD for Strategy B, or vice versa.

---

## Two Operating Modes

### Mode 1: RESEARCH (Aaron provides county list)
Aaron gives you a list of specific counties. For each:
1. Look up FIPS code
2. Pull Land Portal data
3. Score and rank
4. Research subdivision rules (BEST/GOOD only)
5. Write to Google Sheet

### Mode 2: DISCOVER (metro-circle method)
Aaron gives you a metro name + radius. Stephen's method:
1. Take the target metro (e.g., "Columbus OH")
2. Draw a 30-60 mile radius circle around the metro center
3. Identify ALL counties whose borders fall within that radius
4. Look up FIPS codes for each county
5. Run full Land Portal research on each county
6. Score and rank them
7. Return ranked list to Aaron for approval BEFORE deeper subdivision research
8. Aaron picks which counties to pursue — then run subdivision research on those only

---

## Land Portal Navigation Steps

### Step 1: Look Up FIPS Code
Every US county has a unique 5-digit FIPS code. Look up the code for the target county before navigating to Land Portal.

### Step 2: Navigate to Land Portal
URL pattern: `landportal.com/market-research?template=search&fips=XXXXX`
Replace XXXXX with the county's 5-digit FIPS code.

### Step 3: Switch to Land Data Tab
**CRITICAL:** After the page loads, it defaults to "All data" (includes residential, commercial, etc.). You MUST click/switch to the **"Land data"** tab first. All metrics must come from Land data only.

### Step 4: Dropdown Quirk
After a fresh page load, the dropdown menus don't show all options. You need to **scroll down 2 ticks** to reveal "Price per acre" and "Days on Market" sections. If you've already scrolled from a previous county selection, the position persists and you don't need to scroll again.

### Step 5: Pull All Metrics
Always use the **1-Year column** for price data (larger sample sizes = more reliable).

---

## Metrics to Pull (and Which View Each Comes From)

### From COUNTS SOLD View:
| Metric | Column | Description |
|--------|--------|-------------|
| Sold 90d | 90-day | Number of land parcels sold in last 90 days |
| Sales Density 3yr | 3-year | Total sales over 3 years (consistency signal) |
| Population Density | — | People per square mile |

### From FOR SALE Tab:
| Metric | Column | Description |
|--------|--------|-------------|
| For Sale 90d | 90-day | Number of active land listings |

### From OWN Views:
| Metric | Column | Description |
|--------|--------|-------------|
| STR | — | Sale-to-List Ratio (sales / active listings) |
| Absorption 5-10ac 90d | 90-day | % of 5-10ac listings sold in 90 days |
| DOM 90d | 90-day | Median days on market |

### From PRICE PER ACRE View (1-Year Column):
| Metric | 1-Year | Description |
|--------|--------|-------------|
| Avg PPA 0-1ac | 1-year | Average price per acre for sub-1-acre parcels |
| Avg PPA 1-2ac | 1-year | Average PPA for 1-2 acre parcels |
| Avg PPA 2-5ac | 1-year | Average PPA for 2-5 acre parcels |
| Avg PPA 5-10ac | 1-year | Average PPA for 5-10 acre parcels |
| Avg PPA 20-50ac | 1-year | Average PPA for 20-50 acre parcels |

---

## SOP Target Metric Thresholds

These are targets, not hard cutoffs. Evaluate holistically — a county that misses one threshold but crushes others may still be BEST.

| Metric | Target | Why |
|--------|--------|-----|
| PPA 2-5ac | > $5,000 | Enough margin to work with after subdivision |
| Population Density | 50-150 | Rural-suburban fringe sweet spot (demand without rural isolation) |
| Absorption 5-10ac | > 50% at 90d | Product is actually moving, not sitting |
| Sales Density 3yr | > 400 | Consistent deal flow, not a one-off market |
| STR | > 1.0 | More selling than listing = seller's market |
| DOM | < 100 days | Deals aren't sitting forever |

---

## Spread Calculation Formulas

### Strategy A Spread
```
Spread A = Avg PPA (1-2ac) / Avg PPA (5-10ac)
```
- **2x+ = Strong** — Buy at 5-10ac PPA, sell lots at 1-2ac PPA, double your money
- **1.5-2x = Decent** — Workable but thinner margin, need good execution
- **<1.5x = Weak** — Not enough spread to justify the work and risk

### Strategy B Spread
```
Spread B = Avg PPA (5-10ac) / Avg PPA (20-50ac)
```
- **2x+ = Strong** — Buy at 20-50ac PPA, sell lots at 5-10ac PPA, double your money
- **1.5-2x = Decent** — Workable with careful lot modeling
- **<1.5x = Weak** — Numbers don't pencil for large-parcel subdivision

---

## Rating Logic (BEST / GOOD / AVERAGE)

Rate HOLISTICALLY, not by rigid single-threshold cutoffs. A county that excels in 5 of 6 metrics but misses one slightly is still likely BEST.

### BEST
- Spread 2x+ for the relevant strategy
- STR > 1.0
- Absorption 5-10ac > 50%
- DOM < 100
- Sales Density 3yr > 400
- Most/all SOP metrics strong
- Clear evidence of an active land market

### GOOD
- Spread 1.5-2x
- Most metrics decent (4 of 6 in target range)
- One or two weaknesses acceptable
- Still worth researching subdivision rules
- Market has potential even if not top-tier

### AVERAGE
- Spread < 1.5x OR multiple weak metrics
- Do NOT research subdivision rules (waste of time)
- Mark as gray in the sheet
- May revisit if market conditions change

---

## Strategy Rank Methodology

The final Strategy Rank (1 = best overall) combines the LP rating WITH subdivision/CAD feasibility. This is the key insight: **market metrics alone don't matter if you can't execute.**

| LP Rating | Feasibility | Rank Range | Action |
|-----------|-------------|------------|--------|
| BEST | HIGH | 1-3 | Act now — research deals |
| BEST | MODERATE | 4-6 | Strong market, navigate the friction |
| GOOD | HIGH | 5-8 | Easy execution, decent market |
| GOOD | MODERATE | 7-10 | Monitor, pursue if pipeline is thin |
| GOOD | LOW | 10+ | Can't execute despite decent market |
| AVERAGE | — | No rank | Gray — not researched |

A great market with bad subdivision rules ranks BELOW a good market with easy rules. If you cannot execute minor subdivision + shared access drive, the market metrics are irrelevant.

### Color Coding
- **Green** = Tier 1 HIGH feasibility
- **Yellow** = Tier 2 MODERATE feasibility
- **Red** = Tier 3 LOW / NOT VIABLE
- **Gray** = AVERAGE (not researched for subdivision)

---

## State-by-State Shared Access Drive Terminology

When researching subdivision rules for a county, use the correct state-specific term:

| State | Primary Term | Secondary/Alias Terms |
|-------|-------------|----------------------|
| Ohio | Common Access Drive (CAD) | Private Drive, Access Easement |
| Indiana | Common Access Drive (CAD) | Access Easement, Shared Driveway |
| Pennsylvania | Private driveway easement | Private local road |
| Wisconsin | Private road (with CSM) | Certified Survey Map |
| North Carolina | Private driveway easement | Private Unpaved Road, Private Road Easement |
| South Carolina | Shared driveway | Private residential access road |
| Tennessee | Common driveway easement | Shared Driveway Easement |
| Georgia | Private drive easement | Private Road |
| Illinois | Shared Access Easement | Private Drive |

Also search ALL alias terms when researching any county:
Common Access Drive, CAD, Private Road, Access Easement, Ingress/Egress Easement,
Shared Driveway, Flag Lot Access, Panhandle Access, Private Lane, Private Unpaved Road,
Shared Access Easement, Private Drive, Private Road Easement, Shared Driveway Easement

---

## Andrew Short Territory Cross-Reference Rule

Before finalizing ANY county ranking, check against Andrew's known active territory:

| County | State | Status |
|--------|-------|--------|
| Hendricks | IN | 3 active subdivisions — PRIMARY territory |
| Marion | IN | Indianapolis metro — Andrew's zone |
| Johnson | IN | Indianapolis metro — Andrew's zone |
| Shelby | IN | Indianapolis metro — Andrew's zone |
| Madison | IN | Indianapolis metro — Andrew's zone |

If a county overlaps: flag as **"ANDREW TERRITORY — CHECK BEFORE PURSUING"**
- Do NOT remove from the list
- Do NOT deprioritize automatically
- Aaron decides whether to pursue or defer
- Include the flag in the Notes column of the Google Sheet

---

## Google Sheet Output Format

**Sheet name:** BH Land Group - Claude Market Research (Private)
**Sheet ID:** 1HftVs-01KLzYDNpvsQ__vfwc-Rg-4bifSaucUZM3-ho
**Worksheet:** Sheet1
**Sort order:** Strategy Rank ascending (1 = best)

### 31 Columns in Order:
| # | Column Name | Format/Notes |
|---|-------------|-------------|
| 1 | Strategy Rank | Integer (1 = best). Blank for AVERAGE counties. |
| 2 | County | Title case |
| 3 | State | 2-letter uppercase |
| 4 | Rating | BEST / GOOD / AVERAGE |
| 5 | Market Stage | Free text (e.g., "Growing suburban fringe") |
| 6 | LP: STR | Decimal (e.g., 1.23) |
| 7 | LP: LIO Sold 90d | Integer |
| 8 | LP: LIO For Sale 90d | Integer |
| 9 | LP: Sales Density 3yr | Integer |
| 10 | LP: Absorption 5-10 (90d) | Percentage (e.g., "62%") |
| 11 | LP: DOM 90d | Integer (days) |
| 12 | LP: Population Density | Integer (people per sq mi) |
| 13 | LP: Avg PPA 0-1 | Currency |
| 14 | LP: Avg PPA 1-2 | Currency |
| 15 | LP: Avg PPA 2-5 | Currency |
| 16 | LP: Avg PPA 5-10 | Currency |
| 17 | LP: Avg PPA 20-50 | Currency |
| 18 | LP Data Pulled Date | YYYY-MM-DD |
| 19 | Check Subdivide Rules | "Yes" for BEST/GOOD, blank for AVERAGE |
| 20 | County Legal Summary | Brief summary of subdivision ordinance findings |
| 21 | Subdivide Feasibility | HIGH / MODERATE / LOW (blank for AVERAGE) |
| 22 | Minor Sub Threshold | e.g., "4 lots max" or "5 lots within 5 years" |
| 23 | Private Access Mechanism | County's term + what it allows |
| 24 | Min Lot Size | e.g., "2 acres" or "5 acres (AG zone)" |
| 25 | Growth Driver | What's driving growth (e.g., "Columbus exurb expansion") |
| 26 | Velocity (DOM) | Restatement of DOM with context |
| 27 | Exemptions/Shortcuts | Any exemptions found (acreage-based, no-new-street, etc.) |
| 28 | Spread (PPA 1-2 / PPA 5-10) | Strategy A spread as decimal (e.g., "2.14x") |
| 29 | Spread B (PPA 5-10 / PPA 20-50) | Strategy B spread as decimal (e.g., "1.87x") |
| 30 | Notes | Flags, caveats, Andrew territory warnings |
| 31 | Source | "Land Portal" + date |

### Individual Row Update Requirement
**IMPORTANT:** Updates must be done as individual row updates (one row at a time).
Batch updates fail due to Zapier schema matching issues. When writing to the Google Sheet,
create or update one row per API call. Do not attempt to batch multiple rows in a single update.

---

## DO NOT Write to Airtable
The Airtable base (appWIQ3Ulr221EqkB) has a Prime Data Table (tbltx9dlIpuX4GYuC) with
120 existing market records. Do NOT create, update, or duplicate records there during
market selection. All output goes to the Google Sheet only.
