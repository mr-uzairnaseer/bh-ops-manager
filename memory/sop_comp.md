# Full Comp Analysis SOP

## A. LAND ID CHECK

**URL:** https://id.land/discover

### Search Order
1. Parcel number (most precise)
2. Lat/long coordinates
3. Closest street address (least precise)

### Verify Parcel
- Confirm parcel boundary matches listing acreage
- If discrepancy exists: note it but do not auto-disqualify
- Verify road frontage: does parcel boundary touch a public road?

### 5 Characteristic Checks

1. **Surface Water** (streams, ponds)
   - Note presence but not an automatic disqualifier
   - Only a concern if it fragments buildable area severely

2. **Wetlands** (NWI overlay)
   - Note extent of coverage
   - Partial wetlands OK
   - >50% coverage = significant concern

3. **FEMA Flood Zones**
   - >50% in flood zone = **FAIL**
   - Partial flood zone: note which areas are affected, check if buildable area remains

4. **Topography** (steep slopes)
   - Note if buildable area is limited by terrain
   - Steep slopes reduce usable acreage for lot planning

5. **Transmission Lines**
   - Crossing buildable area = **major red flag** (usually FAIL)
   - Along property edge only = note but may be acceptable

### Save Links
- Land ID link
- Land Portal link
- Google Street View link (for road frontage visual verification)

---

## B. ZILLOW SOLD COMPS (PACR Methodology)

### Filter Settings
- Status: **SOLD** (not active or pending)
- Property type: **Land**
- Location: **Same county**
- Timeframe: **Last 12-24 months** (prefer 12, extend to 24 if insufficient data)
- Acreage: **2-5 acre parcels** (target lot size comps)

### Find 3-5 Comps

### PACR Scoring
- **P — Proximity:** Same county, ideally <10 miles from subject
- **A — Acreage Band:** Within +/-30% of target lot size
- **C — Condition:** Similar terrain, access type, and utilities
- **R — Recency:** Prefer most recent sales; weight newer sales more heavily

### Calculate
```
Median Comp PPA = Median of (Sale Price / Acreage) across all comps
Multiplier = Median Comp PPA / Subject Asking PPA
```

### Organize Comps by Acreage Bands
- 10-14 acres
- 15-17 acres
- 20+ acres
- Identify **market sweet spot** = acreage band with highest PPA

---

## C. SUBDIVISION MODEL

### Model Lot Configurations
- Try multiple configurations (e.g., 4 lots at 3ac vs 5 lots at 2.5ac)
- Account for **road footprint**: 0.5-1 acre for shared access drive
- Net usable acreage = Total acreage - road footprint - unbuildable areas

### Per Configuration, Calculate
- Lot count
- Lot acreage (per lot)
- 90% resale target per lot = Comp PPA x Lot Acreage x 0.90
- Total revenue = Sum of all lot 90% resale targets
- Profit = Total Revenue - Buy Price
- ROI = Profit / Buy Price

### Tool
Use `analyze_lot_pricing.py` to run multiple scenarios quickly.

---

## D. RED FLAG CHECK

### Active Nearby Listings
- Search active listings in same area
- High DOM (>180 days) on active inventory = **oversupply signal**
- Many active listings in same price range = competitive market

### Same-Seller Listings
- Is the seller listing multiple parcels?
- Could indicate flipping or dumping — investigate motivation

### 2-Sided Road Properties
- Parcels bordered by roads on 2+ sides = less desirable
- Traffic, noise, reduced privacy for residential buyers

### Transmission Lines
- Verify via Land ID overlays
- Crossing buildable area = major red flag

---

## E. COUNTY RULES RESEARCH

### Search Queries
1. "[County] [State] subdivision ordinance"
2. "[County] [State] minor lot split"
3. "[County] [State] land division regulations"

### Find and Document
- Minimum lot size (by zoning district)
- Maximum lots for minor split (no hearing required)
- Road frontage requirements per lot
- Septic/well rules and spacing requirements
- Private road / access easement allowances

### Check for Active Moratoriums FIRST
Before any other analysis, confirm the county has not placed a moratorium on subdivisions or building permits.

### Cross-Reference
- `memory/county_rules.md` — known county data
- `memory/exemption_strategies.md` — applicable exemptions
- `memory/state_rules.md` — state-level statutes
