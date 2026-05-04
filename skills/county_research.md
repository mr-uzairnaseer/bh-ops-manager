# County Research Skill

## Overview
Research subdivision ordinances, zoning rules, and private road regulations for a given county.

## Step 0: CHECK MORATORIUMS FIRST
Before any analysis, search for active moratoriums:
- "[County] [State] building moratorium"
- "[County] [State] subdivision moratorium"
- If active moratorium found → STOP, flag as blocking issue

## Step 1: Find Ordinances
Search queries (try all):
- "[County] [State] subdivision ordinance"
- "[County] [State] minor lot split"
- "[County] [State] land subdivision regulations"
- "[County] [State] zoning code"
- Check county website planning/zoning department page

## Step 2: Extract Key Rules
From the ordinance, find and document:
- Minimum lot size (per zoning district)
- Maximum lots for minor subdivision
- Road frontage requirement per lot (feet)
- Septic/well requirements and minimum lot size for septic
- Setbacks (front, side, rear)
- Pervious surface requirements
- Maximum density (units per acre)
- Planning commission triggers vs administrative approval

## Step 3: Private Road / Access Drive Research
Search the ordinance using ALL alias terms:
- Common Access Drive, CAD, Private Road, Access Easement
- Ingress/Egress Easement, Shared Driveway, Flag Lot Access
- Panhandle Access, Private Lane, Private Unpaved Road
- Shared Access Easement, Private Drive, Private Road Easement
- Shared Driveway Easement

Must answer these 4 questions:
1. Can we build a private gravel road to serve multiple lots? What does the county call it?
2. How many lots can it serve?
3. Who at county to contact (department, name, phone, email)?
4. Road specs: width, surface type, turnaround requirement, maintenance agreement, signage?

## Step 4: Exemption Analysis
Check for all exemption types:
- Acreage-based: "lots greater than X acres" (10.01+ not 10.00!)
- No new street construction exemptions
- Family transfer exemptions
- Lot recombination exemptions

Classify the proposed subdivision as:
- Exempt Plat (no approval needed)
- Minor Subdivision (staff-level)
- Major Subdivision (planning commission)

## Step 5: Cross-Reference Known Rules
Check memory/county_rules.md for any previously researched data on this county.
Check memory/state_rules.md for state-level exemptions.
Check memory/exemption_strategies.md for strategy guidance.

## Step 6: Identify Planning Contact
Find the county planning/zoning department:
- Department name
- Contact person (if available)
- Phone number
- Email
- Office hours

## Output Format
```
COUNTY RULES RESEARCH
County: [name], [state]
Moratorium Status: [None found / ACTIVE — details]

SUBDIVISION RULES:
- Min lot size: [X] acres ([zoning district])
- Max lots (minor): [X]
- Road frontage: [X] ft per lot
- Septic: [requirements]
- Setbacks: Front [X], Side [X], Rear [X]

PRIVATE ROAD/ACCESS:
- County terminology: "[term]"
- Max lots served: [X]
- Specs: [width, surface, turnaround]
- Maintenance agreement: [required/not required]

EXEMPTION STATUS:
- Classification: [Exempt Plat / Minor / Major]
- Exemption type: [acreage-based / no new street / etc.]
- Rationale: [explanation]

PLANNING CONTACT:
[name, department, phone, email]

FEASIBILITY: [VIABLE / CONCERNS / NOT VIABLE]
Rationale: [explanation]
```
