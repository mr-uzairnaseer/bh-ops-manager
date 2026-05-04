# Land Pricing V6 Pipeline Skill

## Overview
Complete V6 pipeline: Direct Mail + Subdivide PDF + Cold Call. Script: tools/scripts/process_market_v6.py
Command: python3 process_market_v6.py <input> <output_dir> [--dm] [--subdivide] [--cc] [--all]

## CRITICAL RULES
- ALL V6 logic uses AVERAGE PPA ONLY (never median in validation/decisions)
- ZERO-DELETION RULE: no original columns deleted, only rows filtered
- Cold Call runs LAST
- Completely independent from SMS pipeline

## Stage 1 — Pricing & Spreadsheet
### Required Fields
Lot Acres, Market Value, Parcel State, Parcel County, APN, Owner Name
Missing = STOP immediately.

### Kill Switches
1. Market Value missing/blank/non-numeric/<=0: remove
2. Lot Acres missing/blank/non-numeric/<=0: remove
3. Owner scrub (same keywords as SMS)

### 4-Band Subdivide Model (BEFORE 10-80 filter)
Bands: 5-10ac, 10-15ac, 15-20ac, 20+ac
Calculate Average PPA per band.

### Three Compression Metrics
1. 20+→5-10: Avg PPA(5-10) ÷ Avg PPA(20+), threshold 1.7x
2. 20+→10-20: Avg PPA(10-20 combined) ÷ Avg PPA(20+), threshold 1.7x
3. 15-20→5-10: Avg PPA(5-10) ÷ Avg PPA(15-20), threshold 1.6x

### Decision Logic (INDEPENDENT)
- 20+ acres: EITHER metric 1 OR metric 2 >= 1.7x → Major Subdivide; BOTH < 1.7x → Regular Flip
- 15-20 acres: Metric 3 >= 1.6x → Minor Subdivide; < 1.6x → Regular Flip
- 10-14 acres: Same as 15-20 (Minor logic)

### Direct Mail Filter: 10-80 acres only

### Offers
- Major/Minor Subdivide: 75-90%
- Regular Flip: 40-60%
- Offer Type: ALWAYS "Blind Range"

### External Ref IDs: MMYY-XXX-ST-####

## Stage 2 — Subdivide PDF
Filename: Subdivide Opportunity Analysis Report {County} County, {State} (V6 Execution Model).pdf
WeasyPrint HTML→PDF, max 2 pages, steel blue header (#5B7BA5).

6 Sections: Title Block, Executive Summary, Acreage Band Analysis table, Price Compression Metrics table, Strategy Recommendations (narrative), Closing Note.

## Stage 3 — Cold Call (LAST)
Start from pre-filtered dataset (before 10-80 filter).
Filters: MV >= $50K, Acreage >= 5.
Minor Subdivide pricing: 65-75% (NOT 75-90%).
IDs: CC-MMYY-XXX-ST-####

## Stage 4 — Drive Upload + Link Handoff
Upload to correct folders, generate shareable links, deliver Link Handoff block.

## Audits
C1-C14 for Direct Mail, CC1-CC7 for Cold Call.
