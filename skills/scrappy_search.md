# Scrappy Search Skill — On-Market Property Search

## Overview
Search ALL on-market listing platforms for raw land parcels fitting BH Land Group criteria.

## Platforms to Search
1. Zillow (primary — most data, sold comps)
2. LandWatch (land-specific, good filtering)
3. Land.com (rural/recreational land focus)
4. Realtor.com (broad MLS coverage)
5. Redfin (price history, market data)
6. Any other available platforms (Lands of America, etc.)

## Search Parameters
- Acreage: 6-60+ acres (two strategies)
  - Strategy A: 6-20 acres → 2-5 lots of 1-5 acres
  - Strategy B: 20+ acres → 3-8+ lots of 2-5 acres (sweet spot: 20-40ac)
- Zoning: Residential or Agricultural only
- States: OH, IN, IL, WI, PA, NC, SC, TN, GA

## Zillow Map Search
- Filter: Land only, exclude non-land listings
- Min lot size: 871,200 sq ft (~20 acres) for Strategy B
- For Strategy A: 261,360 sq ft (~6 acres)
- Use mapBounds parameter for geographic targeting
- Sort by: Newest first, then by price ascending

## Priority Markets (search in this order)
TIER 1: Columbus OH, Cleveland OH, Dayton OH, Cincinnati OH, Indianapolis IN (Hendricks, Marion, Johnson, Shelby, Madison counties)
TIER 2: PA Cleveland-to-Erie corridor, IL Springfield/Fort Wayne/South Bend, KY Lexington
TIER 3: NC, SC, TN, GA

## Initial Filter Checklist
For each listing found:
- [ ] Is it raw/undeveloped land? (not already subdivided into small lots)
- [ ] Is zoning residential or agricultural? (not commercial/industrial)
- [ ] Does it appear to have road frontage? (check map/photos)
- [ ] Is it NOT a duplicate of existing Airtable prospect?
- [ ] Calculate asking PPA: Asking Price ÷ Acreage

## Priority Signals (flag and rank higher)
- CRAPPY LISTINGS: 1-2 photos only = less competition, MORE opportunity
- HIGH DOM: 180+ days on market = motivated seller, negotiation leverage
- PRICE ERROR: Obviously mispriced (too low) = act immediately
- COMING SOON: Pre-market listings = first-mover advantage

## Output per Lead
- Property address / location
- Asking price
- Acreage
- Asking PPA (Price Per Acre)
- County and State
- Listing URL
- Number of photos
- Days on Market (DOM)
- Agent name and phone
- Source platform
- Initial subdivide thesis

## Ranking
Rank all leads by estimated PPA spread potential:
1. Calculate rough comp PPA for the county (from memory or quick search)
2. Multiplier estimate = rough comp PPA ÷ asking PPA
3. Higher multiplier = higher rank
4. Bonus points for: high DOM, few photos, tier 1 market
