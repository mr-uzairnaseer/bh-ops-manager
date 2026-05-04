# Land ID Check Skill

## Overview
Verify parcel characteristics using Land ID (https://id.land/discover) and Land Portal.

## Search Order (try each until parcel found)
1. Parcel number / APN (most precise)
2. Latitude/longitude coordinates
3. Closest street address

## Parcel Boundary Verification
- Does the boundary on Land ID match the listing acreage?
- If discrepancy: note it but do NOT disqualify. Many listings have minor acreage differences.
- Record the Land ID acreage alongside listing acreage.

## Road Frontage Check (CRITICAL — hard filter)
- Does the parcel boundary touch a public road?
- Look for road lines intersecting or bordering the parcel
- Types: county road (paved/gravel), state road, private road
- NO road frontage = FAIL unless shared access drive is viable

## 5 Characteristic Overlay Checks
Toggle each overlay on Land ID and document findings:

1. **Surface Water** — streams, ponds, lakes
   - Note location relative to buildable area
   - Not a disqualifier unless it severely limits buildable area

2. **Wetlands (NWI)** — National Wetlands Inventory
   - Note percentage of parcel affected
   - Partial wetlands OK if buildable area remains
   - >50% wetland coverage = major concern

3. **FEMA Flood Zones**
   - Zone A/AE/AH = high risk
   - Zone X = minimal risk
   - >50% in flood zone = FAIL (hard filter)
   - Document which zones are present

4. **Topography** — steep slopes, elevation changes
   - Note if terrain limits buildable lots
   - Steep slopes increase development cost
   - Flat to gently rolling = ideal

5. **Transmission Lines**
   - Crossing through buildable area = MAJOR RED FLAG
   - Along edge/boundary = less concern but note it
   - Transmission line easements reduce usable acreage

## Links to Save
For every property checked, save:
1. Land ID link: https://id.land/discover/[parcel-specific-url]
2. Land Portal link: [county-specific Land Portal URL]
3. Google Street View link: [nearest road view]

## Output Format
```
LAND ID VERIFICATION REPORT
Property: [address]
APN: [number]
Land ID Acreage: [X] | Listing Acreage: [Y] | Match: [Yes/Discrepancy of Z]
Road Frontage: [YES/NO] — [road name, type]

Characteristic Checks:
1. Surface Water: [findings]
2. Wetlands: [findings, % affected]
3. FEMA Flood: [zone(s), % affected] — [PASS/FAIL]
4. Topography: [findings]
5. Transmission Lines: [findings]

Overall: [PASS/FAIL]
Rationale: [explanation]

Links:
- Land ID: [url]
- Land Portal: [url]
- Street View: [url]
```
