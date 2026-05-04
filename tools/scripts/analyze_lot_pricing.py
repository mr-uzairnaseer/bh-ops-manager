#!/usr/bin/env python3
"""
Analyze subdivision lot pricing based on comparable sales data.
Usage: python analyze_lot_pricing.py <total_acres> <num_lots> <ppa_10_14> <ppa_15_17> <ppa_20_plus>
Example: python analyze_lot_pricing.py 112 10 8500 8138 6421
"""
import sys

def calculate_ppa(lot_size, ppa_10_14, ppa_15_17, ppa_20_plus):
    if 10 <= lot_size <= 14:
        return ppa_10_14
    elif 15 <= lot_size <= 17:
        return ppa_15_17
    elif lot_size >= 20:
        return ppa_20_plus
    else:
        return (ppa_15_17 + ppa_20_plus) // 2

def analyze_scenario(total_acres, num_lots, ppa_10_14, ppa_15_17, ppa_20_plus):
    lot_size = total_acres / num_lots
    ppa = calculate_ppa(lot_size, ppa_10_14, ppa_15_17, ppa_20_plus)
    price_per_lot = lot_size * ppa
    resale_target = price_per_lot * 0.90
    total_revenue = price_per_lot * num_lots
    total_resale = resale_target * num_lots
    return {
        'num_lots': num_lots,
        'lot_size': round(lot_size, 2),
        'ppa': ppa,
        'price_per_lot': round(price_per_lot, 2),
        'resale_target': round(resale_target, 2),
        'total_revenue': round(total_revenue, 2),
        'total_resale': round(total_resale, 2),
        'qualifies_exemption': 'YES' if lot_size > 10 else 'NO'
    }

def main():
    if len(sys.argv) != 6:
        print("Usage: python analyze_lot_pricing.py <total_acres> <num_lots> <ppa_10_14> <ppa_15_17> <ppa_20_plus>")
        sys.exit(1)
    total_acres = float(sys.argv[1])
    num_lots = int(sys.argv[2])
    ppa_10_14 = int(sys.argv[3])
    ppa_15_17 = int(sys.argv[4])
    ppa_20_plus = int(sys.argv[5])
    result = analyze_scenario(total_acres, num_lots, ppa_10_14, ppa_15_17, ppa_20_plus)
    print(f"\n{'='*70}")
    print(f"SUBDIVISION PRICING ANALYSIS")
    print(f"{'='*70}")
    print(f"Total Acres: {total_acres}")
    print(f"Number of Lots: {result['num_lots']}")
    print(f"Lot Size: {result['lot_size']} acres")
    print(f"PPA: ${result['ppa']:,}")
    print(f"Price per Lot: ${result['price_per_lot']:,.0f}")
    print(f"Resale Target (90%): ${result['resale_target']:,.0f}")
    print(f"Total Revenue: ${result['total_revenue']:,.0f}")
    print(f"Total Resale Target: ${result['total_resale']:,.0f}")
    print(f"Qualifies for 10-Acre Exemption: {result['qualifies_exemption']}")
    print(f"{'='*70}\n")

if __name__ == '__main__':
    main()
