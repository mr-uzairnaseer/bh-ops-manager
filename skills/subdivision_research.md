# Subdivision Research Skill — Full 6-Phase Workflow

## Overview
Replicates the Manus subdivision research skill. Triggered by Zapier webhook with Airtable record ID from Leads table (tbl5sZfHj1aDEHuVD).

## Phase 1 — Property and Regulatory Foundation
- Extract from Airtable record: County, State, APN, total acreage, zoning, frontage, proposed access
- Locate county subdivision ordinances — download chapters covering zoning, subdivision, administration
- Check for active moratoriums FIRST
- Document all sources with URLs
- Find planning department contact info (name, phone, email)

## Phase 2 — Zoning and Lot Requirements
- Minimum lot area per zoning district
- Lot width requirements
- Maximum density (units per acre)
- Setbacks (front, side, rear)
- Pervious surface requirements
- Calculate theoretical max lots TWO ways:
  - Area-based: total acres ÷ min lot size
  - Density-based: total acres × max density
  - Use the MORE RESTRICTIVE result
- Identify practical constraints: road frontage limits, wetlands, topography, internal road requirements, stormwater

## Phase 3 — Exemption and Process Analysis
Search ordinance for ALL exemption types:
- Acreage-based: "lots greater than 10 acres" — NOTE: 10.01+ qualifies, 10.00 does NOT
- No new street construction exemptions
- Family transfers
- Lot recombination

Classify: Exempt Plat / Minor Subdivision / Major Subdivision

For private roads: analyze whether structurable as "private access easement" to avoid triggering "new street construction" requirements.

Plat language strategy:
- Label as "Private Access Easement" not "Private Road"
- Include note: "For ingress and egress only — private maintenance"

REQUIRED: Dedicated private road section searching ALL alias terms:
Common Access Drive, CAD, Private Road, Access Easement, Ingress/Egress Easement, Shared Driveway, Flag Lot Access, Panhandle Access, Private Lane, Private Unpaved Road, Shared Access Easement, Private Drive, Private Road Easement, Shared Driveway Easement

Must answer 4 questions:
1. Can we build a private gravel road to serve multiple lots? What does county call it?
2. How many lots can it serve?
3. Who at county to contact (department, name, phone, email)?
4. Road specs: width, surface, turnaround, maintenance agreement, signage?

## Phase 4 — Comparable Sales and Pricing Analysis
- Organize comps by acreage bands: 10-14ac, 15-17ac, 20+ac
- Calculate average PPA per band
- Identify market sweet spot (highest PPA band)
- Run pricing scenarios using: python analyze_lot_pricing.py <total_acres> <num_lots> <ppa_10_14> <ppa_15_17> <ppa_20_plus>
- Compare multiple configurations
- Identify value killers (lots falling in low-PPA bands)
- Always use 90% resale target — never 100%

## Phase 5 — Cost and Timeline Analysis
Exempt Plat: Survey/plat $8-15K, legal $2-5K, recording $500-1K, private road if needed $20-50K. Timeline: days to weeks.
Minor Subdivision: Survey/engineering $10-25K, fees $1-5K, infrastructure $10-50K, legal $3-8K. Timeline: 1-3 months.
Major Subdivision: Civil engineering $15-40K, paved road $100-250K+, stormwater $20-60K, fees $5-15K, legal $10-25K. Timeline: 6-18 months.

Always quantify cost savings of staying exempt vs triggering major subdivision.

## Phase 6 — Report Generation
Write ONLY to these Airtable fields (DO NOT write to any other fields):
1. AI Subdivision Analysis — attach PDF report
2. Subdivision Notes — emoji bullet format (see below)
3. Manus Research Status — set to "Complete"
4. Recommended Agents — 3 local land specialist agents (name, brokerage, phone, email — rural/vacant land specialists only)

### Subdivision Notes Emoji Format:
```
✅ FULLY VERIFIED — [verification method and date]
📍 APN [number] | [acreage] acres | [address] | [County], [State]
🏘️ Zoning: CONFIRMED [zone] ([type]) by [contact name]
🏠 Allows: [permitted uses]
✅ [ACCESS TYPE] CONFIRMED ALLOWED
🛣️ [County] calls it a "[terminology]" (not CAD)
🚗 Max [X] lots served by a single [access type] — CONFIRMED
📐 ROW width: [X] ft [standard per source]
📐 Travel way: [X] ft | [surface requirements] — CONFIRMED
📐 MINIMUM LOT DIMENSIONS — CONFIRMED
📐 Min lot area: [X] (net of ROW) — CONFIRMED by [name]
📏 Front setback: [X] ft | Side: [X] ft | Rear: [X] ft — CONFIRMED
📏 ROW excluded from lot area calc — CONFIRMED
✅ RECOMMENDED STRATEGY: [X]-Lot [type] — CONFIRMED VIABLE
🏗️ Lot 1 fronts [road] | Lots [X-X] off [access type]
✅ [Approval type] only — no Planning Board — CONFIRMED
⚠️ RISK FLAG: [any issues found]
```

Also include in Subdivision Notes:
- 2-3 suggested local surveyors: company name, phone, website, cost range
- 2-3 suggested local gravel road contractors: company name, phone, website, cost range
- Verbatim phone call script for contacting township/county:
  "Hi, I'm a land buyer looking at a [X]-acre parcel [APN/address]. I'd like to understand your subdivision requirements for splitting this into [X] lots using a [private access easement/road frontage]. Can you walk me through the process and any minimum lot sizes or exemptions that might apply?"

## Common Pitfalls
1. Not checking moratoriums first
2. Assuming "10 acres" means "10.00 acres" (it means 10.01+)
3. Treating access easements as new streets
4. Not searching all alias terms for private road
5. Writing to Airtable fields other than the 4 specified
6. Using median PPA instead of organizing by bands
7. Not including the phone call script
