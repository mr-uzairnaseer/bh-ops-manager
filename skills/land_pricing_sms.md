# Land Pricing SMS Pipeline Skill

## Overview
Complete SMS pipeline for marketing prep. Script: tools/scripts/process_market.py

## Stage 1 — Pricing
### Column Renaming (FIRST, before anything else)
- Lot Acres → Acreage
- Owner 1 First Name → First Name
- Owner 1 Last Name → Last Name

### Sorting
Sort ascending by Acreage BEFORE any External Ref ID assignment.

### Required Fields (hard-locked)
- Acreage: from Lot Acres or Acreage (SOLE source — NEVER use Calc Acreage)
- Market Value: must exist, do NOT calculate or infer
- Parcel State / Parcel County / Parcel Zip
- Owner Full Name, APN, Hyperlink (rename to Land Portal Link)

### Kill Switches (apply in order)
1. Yadkin County NC: remove all where State=NC AND County=Yadkin
2. Market Value < $50,000: remove
3. Owner Name Scrub: remove if contains LLC, INC, CORP, BUILDERS, REALTY, REAL ESTATE, ASSOCIATION, COMMONWEALTH, DNR, FOREST SERVICE, CONSERVATION, DISTRICT, TOWNSHIP, PARK, WATER, SCHOOL, VILLIAGE, USA, AMERICA, GOVT, CHURCH, HOMEOWNERS, CEMETARY, HOA, TRUST

### Acreage Bands (precise boundaries, no overlap)
- 1.00-4.99 Acres: >= 1.00 AND < 5.00
- 5.00-14.99 Acres: >= 5.00 AND < 15.00
- 15.00+ Acres: >= 15.00
- Out of range: "Other"

### Offer Logic (ONE branch per row)
Branch A (1.00-4.99): Blind Single
- MV < $70K → 50%, Final = MV × 0.50
- MV >= $70K → 60%, Final = MV × 0.60

Branch B (5.00-14.99): Blind Range or Neutral
- Market PPA < $10K → 45%/60%, Low = MV×0.45, High = MV×0.60
- Market PPA >= $10K → Neutral/No Price, all blanks

Branch C (15.00+): Blind Single, 60%

### Column Operations
- DELETE Calc Acreage (only column ever deleted)
- RENAME Hyperlink → Land Portal Link
- Currency format: Final Offer $ and Market Price Per Acre

### External Ref ID: MMYY-XXX-STATE-#### (sorted by acreage first)

## Stage 2 — GHL SMS Optimization
### Phone Priority
- GHL Mobile 1: Best mobile Owner 1 → fallback: best landline Owner 1
- GHL Mobile 2: Second unique mobile Owner 1 → fallback: best mobile Owner 2 (NO landline fallback)

### Phone Validation
- Reject identical last 7 digits
- Reject invalid area codes (000, 123)
- Reject sequential/repeating patterns

### Safety Status
- "LITIGATOR - DO NOT CONTACT" if any DNC/Litigator flag
- Otherwise: "SAFE"

### Final Column Order (1-21)
1.APN 2.Parcel County 3.Parcel State 4.Acreage 5.GHL Mobile 1 6.GHL Mobile 2 7.GHL Safety Status 8.External Ref ID 9.Owner 1 Full Name 10.Final Offer $ 11.Market Value 12.Market Price Per Acre 13.Offer Type 14.Acreage Band 15.Single Offer % 16.Offer Low % 17.Offer High % 18.Offer Low $ 19.Offer High $ 20.Land Portal Link 21.Parcel Zip

## Stage 3 — Audit Checks
C1-C10 as specified. All must PASS.

### File Naming
COUNTY STATE ACREAGE-RANGE ACRES MON YYYY Priced SMS Ready.xlsx
