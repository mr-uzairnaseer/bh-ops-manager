# Property Comping Skill — PACR Methodology

## Overview
Pull sold comps from Zillow and calculate PPA spread using PACR methodology.

## Step 1: Zillow Sold Search
- Filter: SOLD land only
- Same county as subject property
- Time frame: last 12-24 months (start with 12, expand to 24 if needed)
- Acreage: 2-5 acre parcels (these are the lots we'd sell after subdividing)
- Find 3-5 quality comps

## Step 2: PACR Evaluation
For each potential comp, evaluate:
- **P**roximity: Same county, ideally <10 miles from subject. Closer = better.
- **A**creage Band: Within ±30% of target lot size. Organize into bands:
  - 10-14 acre band
  - 15-17 acre band
  - 20+ acre band
- **C**ondition: Similar terrain, road access, utilities
- **R**ecency: Prefer most recent sales. Older than 24 months = lower weight.

## Step 3: Calculate Metrics
- Median Comp PPA = median of all comp PPAs
- **Multiplier** = Median Comp PPA ÷ Subject Asking PPA
  - 2x+ = target minimum
  - 2.5x+ = strong for 6-20ac parcels
  - <1.5x = FAIL
- **90% Resale per lot** = Comp PPA × Lot Acreage × 0.90 (NEVER use 100%)
- **Total Revenue** = Sum of all lot 90% resale targets
- **Profit** = Total Revenue - Buy Price
- **ROI** = Profit ÷ Buy Price
- **Margin Ratio** = Profit ÷ Total Revenue

## Step 4: Acreage Band Analysis
Organize all comps into bands and calculate average PPA per band:
| Band | Comp Count | Avg PPA | Notes |
|------|-----------|---------|-------|
| 10-14 ac | | | |
| 15-17 ac | | | |
| 20+ ac | | | |

Identify the sweet spot: which band has the highest PPA? This tells us the optimal lot size for maximum revenue.

## Step 5: Subdivision Model
Model 2-3 lot configurations:
For each configuration:
- Lot count
- Lot acreage (total ÷ lots, minus road footprint if CAD)
- PPA for that lot size (from band analysis)
- 90% resale target per lot
- Total revenue
- Profit (revenue - buy price)
- ROI
- Margin ratio

Use tools/scripts/analyze_lot_pricing.py for scenario calculations.

## Step 6: Red Flag Check
- Active nearby unsold listings: count and DOM
- High DOM (>180 days) on similar listings = oversupply warning
- Same-seller multiple listings = possible dumping
- 2-sided road properties nearby = mixed signal

## Output Format
```
COMP ANALYSIS REPORT
Subject: [address] | [acreage] acres | Asking: $[price] ($[PPA]/ac)

SOLD COMPS:
| # | Address | Acres | Sold Price | PPA | Sold Date | Distance |
|---|---------|-------|-----------|-----|-----------|----------|
| 1 | | | | | | |

Median Comp PPA: $[X]/ac
MULTIPLIER: [X]x (Target: 2x+)

ACREAGE BAND ANALYSIS:
[band table]
Sweet Spot: [X]-acre lots at $[Y]/ac

SUBDIVISION SCENARIOS:
[scenario comparison table]

RECOMMENDED: [best scenario]
Verdict: [STRONG BUY / BUY WITH NEGOTIATION / CONDITIONAL / FAIL]
```
