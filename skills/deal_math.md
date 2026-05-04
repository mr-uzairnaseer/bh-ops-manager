# Deal Math Skill

## Core Formulas
- **Asking PPA** = Asking Price ÷ Total Acreage
- **Comp PPA** = Median of sold comparable PPAs
- **Multiplier** = Comp PPA ÷ Asking PPA (target: 2x+)
- **90% Resale/lot** = Comp PPA × Lot Acreage × 0.90 (NEVER use 100%)
- **Total Revenue** = Sum of all lot 90% resale targets
- **Profit** = Total Revenue - Buy Price
- **ROI** = Profit ÷ Buy Price
- **Margin Ratio** = Profit ÷ Total Revenue

## 2x+ Threshold (Non-Negotiable)
Andrew Short's benchmark: minimum 2x PPA multiplier.
- 6-20 acres: needs 2.5x+ (tight lot count requires higher threshold)
- 20-40 acres: 2x+ acceptable (sweet spot — more lots spread the risk)
- 40-60+ acres: 2x+ but watch for major subdivision triggers

## Lot Modeling Steps
1. Determine total usable acreage
   - Deduct road footprint if shared access drive (0.5-1 acre)
   - Deduct for floodplain/wetland areas if applicable
2. Model 2-3 lot configurations
3. For each: calculate lot size, assign PPA from band analysis, compute 90% resale
4. Compare total revenue, profit, ROI across scenarios
5. Use tools/scripts/analyze_lot_pricing.py for automated calculation

## CAD Cost Deduction
When shared access drive is needed:
- Cost: $15,000-$30,000 (use $20,000 as default estimate)
- Deduct from profit
- Also deduct 0.5-1 acre from total usable acreage

## Acreage Band PPA Analysis
Group comps by lot size to find the sweet spot:
- 10-14 acre lots: typically highest PPA
- 15-17 acre lots: moderate PPA
- 20+ acre lots: typically lowest PPA
Optimize lot configuration to maximize lots in the highest-PPA band.

## Benchmark Reference
| Deal | Acres | Multiplier | Notes |
|------|-------|-----------|-------|
| Andrew 6.5ac | 6.5 | 2.18x | Small parcel benchmark |
| BH Union Co SC | 77 | 1.92x | Large parcel, 9 lots |
| Andrew IN 22.98ac | 22.98 | 2.23x | Sweet spot size |
| Andrew Pendleton IN | - | ~1.83x | $600K buy, $1.1M exit |

## Verdict Thresholds
| Verdict | Multiplier | Conditions |
|---------|-----------|------------|
| STRONG BUY | 2x+ | Clean parcel, county allows minor, no red flags |
| BUY WITH NEGOTIATION | 1.7-2x | Good spread if price reduced, OR high DOM leverage |
| CONDITIONAL | 1.5-1.7x | Concerns present, needs more due diligence |
| FAIL | <1.5x | Numbers don't work at any reasonable price |
