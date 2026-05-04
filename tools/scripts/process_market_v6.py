#!/usr/bin/env python3
"""
V6 Pipeline: Full multi-channel market processing with DM, Subdivide, Cold Call, and Drive upload.
Usage: python3 process_market_v6.py <input_file> <output_dir> [--dm] [--subdivide] [--cc] [--all]

Flags:
  --dm         Run Direct Mail pipeline
  --subdivide  Run Subdivide analysis + PDF report
  --cc         Run Cold Call pipeline (runs LAST)
  --all        Run all pipelines

Stage 1: Validation, kill switches, 4-band subdivide model, compression metrics, decision logic, offers, Ref IDs
Stage 2: Subdivide PDF report (WeasyPrint or fpdf2 fallback)
Stage 3: Cold Call output with CC- prefix, different pricing
Stage 4: Google Drive upload stubs + link handoff template
"""

import pandas as pd
import numpy as np
import json
import re
import math
import sys
import os
from datetime import datetime

# ──────────────────────────────────────────────────────────────────────────────
# CONSTANTS
# ──────────────────────────────────────────────────────────────────────────────

OWNER_SCRUB_KEYWORDS = [
    'LLC', 'INC', 'CORP', 'BUILDERS', 'REALTY', 'REAL ESTATE',
    'ASSOCIATION', 'COMMONWEALTH', 'DNR', 'FOREST SERVICE',
    'CONSERVATION', 'DISTRICT', 'TOWNSHIP', 'PARK', 'WATER',
    'SCHOOL', 'VILLIAGE', 'USA', 'AMERICA', 'GOVT', 'CHURCH',
    'HOMEOWNERS', 'CEMETARY', 'HOA', 'TRUST',
]

MAJOR_THRESHOLD = 1.7
MINOR_THRESHOLD = 1.6

CORE_FOUR = ['APN', 'Parcel County', 'Parcel State', 'Lot Acres']

CURRENCY_COLUMNS = ['Market Value', 'Market Price Per Acre', 'Offer Low $', 'Offer High $']

REQUIRED_FIELDS = ['Lot Acres', 'Market Value', 'Parcel State', 'Parcel County', 'APN', 'Owner Name']

# Subdivide acreage bands for the 4-band model
SUBDIVIDE_BANDS = {
    '5-10': (5, 10),
    '10-15': (10, 15),
    '15-20': (15, 20),
    '20+': (20, float('inf')),
}

# Compression metric definitions: (numerator_band, denominator_band, threshold)
COMPRESSION_METRICS = [
    ('20+', '5-10', MAJOR_THRESHOLD),   # 20+→5-10 threshold 1.7x
    ('20+', '10-20', MAJOR_THRESHOLD),   # 20+→10-20 threshold 1.7x (combined 10-15 and 15-20)
    ('15-20', '5-10', MINOR_THRESHOLD),  # 15-20→5-10 threshold 1.6x
]


# ──────────────────────────────────────────────────────────────────────────────
# UTILITY FUNCTIONS
# ──────────────────────────────────────────────────────────────────────────────

def get_owner_name(row):
    """Extract owner name from various possible column formats."""
    if 'Owner Name' in row.index and pd.notna(row.get('Owner Name')):
        return str(row['Owner Name']).upper()
    parts = []
    for col in ['Owner 1 First Name', 'Owner 1 Last Name', 'First Name', 'Last Name']:
        if col in row.index and pd.notna(row.get(col)):
            parts.append(str(row[col]))
    return ' '.join(parts).upper()


def is_owner_scrubbed(name):
    """Check if owner name matches any scrub keyword."""
    name_upper = name.upper()
    for kw in OWNER_SCRUB_KEYWORDS:
        if kw in name_upper:
            return True
    return False


def assign_subdivide_band(acreage):
    """Assign subdivide band label for the 4-band model."""
    if 5 <= acreage < 10:
        return '5-10'
    elif 10 <= acreage < 15:
        return '10-15'
    elif 15 <= acreage < 20:
        return '15-20'
    elif acreage >= 20:
        return '20+'
    else:
        return 'UNDER-5'


def format_currency(val):
    """Format a numeric value as currency string."""
    if pd.isna(val) or val is None:
        return '$0.00'
    return f"${val:,.2f}"


# ──────────────────────────────────────────────────────────────────────────────
# STAGE 1: DATA PREPARATION & ANALYSIS
# ──────────────────────────────────────────────────────────────────────────────

def stage1_validate_required(df):
    """Validate required fields. Flag rows but do NOT delete (ZERO-DELETION RULE)."""
    flags = []
    for _, row in df.iterrows():
        missing = []
        for field in REQUIRED_FIELDS:
            if field in df.columns:
                val = row.get(field)
                if pd.isna(val) or str(val).strip() == '':
                    missing.append(field)
            else:
                # Try alternative column names
                if field == 'Owner Name':
                    name = get_owner_name(row)
                    if not name.strip():
                        missing.append(field)
        flags.append(', '.join(missing) if missing else '')
    df['Validation Flags'] = flags
    flagged = (df['Validation Flags'] != '').sum()
    print(f"    Validation flags set: {flagged}/{len(df)}")
    return df


def stage1_kill_switches(df):
    """
    Apply kill switches — flag but do NOT delete (ZERO-DELETION RULE).
    Kill: MV missing/<=0, Lot Acres missing/<=0, owner scrub.
    """
    kill_reasons = []
    for _, row in df.iterrows():
        reasons = []
        # MV check
        mv = pd.to_numeric(row.get('Market Value'), errors='coerce')
        if pd.isna(mv) or mv <= 0:
            reasons.append('MV_INVALID')
        # Lot Acres check
        acres = pd.to_numeric(row.get('Lot Acres'), errors='coerce')
        if pd.isna(acres) or acres <= 0:
            reasons.append('ACRES_INVALID')
        # Owner scrub
        name = get_owner_name(row)
        if is_owner_scrubbed(name):
            reasons.append('OWNER_SCRUB')
        kill_reasons.append('|'.join(reasons) if reasons else '')

    df['Kill Flags'] = kill_reasons
    killed = (df['Kill Flags'] != '').sum()
    print(f"    Kill flags set: {killed}/{len(df)}")
    return df


def stage1_calculate_bands(df):
    """Calculate subdivide bands and Average PPA per band (ONLY metric)."""
    df['Lot Acres'] = pd.to_numeric(df['Lot Acres'], errors='coerce')
    df['Market Value'] = pd.to_numeric(df['Market Value'], errors='coerce')

    df['Subdivide Band'] = df['Lot Acres'].apply(assign_subdivide_band)

    # Calculate Market Price Per Acre
    df['Market Price Per Acre'] = np.where(
        df['Lot Acres'] > 0,
        df['Market Value'] / df['Lot Acres'],
        0
    )

    # Average PPA per band — ONLY metric used
    band_ppa = df[df['Kill Flags'] == ''].groupby('Subdivide Band')['Market Price Per Acre'].mean()
    df['Band Avg PPA'] = df['Subdivide Band'].map(band_ppa).fillna(0)

    print(f"    Band Average PPAs:")
    for band in ['5-10', '10-15', '15-20', '20+']:
        if band in band_ppa.index:
            print(f"      {band}: ${band_ppa[band]:,.0f}")
        else:
            print(f"      {band}: N/A (no data)")

    return df, band_ppa


def stage1_compression_metrics(df, band_ppa):
    """
    Calculate 3 compression metrics using Average PPA per band.
    20+→5-10 threshold 1.7x
    20+→10-20 threshold 1.7x (combine 10-15 and 15-20 for 10-20 average)
    15-20→5-10 threshold 1.6x
    """
    compressions = {}

    # Helper to get combined 10-20 PPA
    ppa_10_15 = band_ppa.get('10-15', 0)
    ppa_15_20 = band_ppa.get('15-20', 0)
    if ppa_10_15 > 0 and ppa_15_20 > 0:
        ppa_10_20 = (ppa_10_15 + ppa_15_20) / 2
    elif ppa_10_15 > 0:
        ppa_10_20 = ppa_10_15
    elif ppa_15_20 > 0:
        ppa_10_20 = ppa_15_20
    else:
        ppa_10_20 = 0

    band_values = {
        '5-10': band_ppa.get('5-10', 0),
        '10-15': band_ppa.get('10-15', 0),
        '15-20': band_ppa.get('15-20', 0),
        '20+': band_ppa.get('20+', 0),
        '10-20': ppa_10_20,
    }

    print(f"\n    Compression Metrics:")
    for num_band, den_band, threshold in COMPRESSION_METRICS:
        num_val = band_values.get(num_band, 0)
        den_val = band_values.get(den_band, 0)
        if den_val > 0 and num_val > 0:
            ratio = num_val / den_val
        else:
            ratio = 0
        passes = ratio >= threshold if ratio > 0 else False
        compressions[f"{num_band}_to_{den_band}"] = {
            'ratio': round(ratio, 3),
            'threshold': threshold,
            'passes': passes,
        }
        status = 'PASS' if passes else 'FAIL'
        print(f"      {num_band}→{den_band}: {ratio:.3f}x (threshold {threshold}x) [{status}]")

    return compressions


def stage1_decision_logic(df, compressions):
    """
    Independent decision logic per row based on compression metrics.
    Assigns Subdivide Type: Major Subdivide, Minor Subdivide, Regular Flip, or Excluded.
    """
    major_pass = (
        compressions.get('20+_to_5-10', {}).get('passes', False) or
        compressions.get('20+_to_10-20', {}).get('passes', False)
    )
    minor_pass = compressions.get('15-20_to_5-10', {}).get('passes', False)

    decisions = []
    for _, row in df.iterrows():
        if row.get('Kill Flags', '') != '':
            decisions.append('Excluded')
            continue

        acres = row.get('Lot Acres', 0) or 0
        band = row.get('Subdivide Band', '')

        if band == '20+' and major_pass:
            decisions.append('Major Subdivide')
        elif band == '15-20' and minor_pass:
            decisions.append('Minor Subdivide')
        elif band in ['20+', '15-20'] and not major_pass and not minor_pass:
            decisions.append('Regular Flip')
        else:
            decisions.append('Regular Flip')

    df['Subdivide Decision'] = decisions

    counts = df['Subdivide Decision'].value_counts()
    print(f"\n    Decision Distribution:")
    for dec, cnt in counts.items():
        print(f"      {dec}: {cnt}")

    return df


def stage1_filter_dm(df):
    """Apply 10-80 acre filter for DM output."""
    df_dm = df[
        (df['Lot Acres'] >= 10) &
        (df['Lot Acres'] <= 80) &
        (df['Kill Flags'] == '')
    ].copy()
    print(f"    DM filter (10-80 acres, no kill flags): {len(df_dm)} records")
    return df_dm


def stage1_offer_generation(df):
    """
    Generate offers based on Subdivide Decision.
    Major/Minor Subdivide: 75-90% of Market Value
    Regular Flip: 40-60% of Market Value
    """
    offer_lows = []
    offer_highs = []

    for _, row in df.iterrows():
        mv = row.get('Market Value', 0) or 0
        decision = row.get('Subdivide Decision', 'Regular Flip')

        if decision == 'Major Subdivide':
            offer_lows.append(round(mv * 0.75, 2))
            offer_highs.append(round(mv * 0.90, 2))
        elif decision == 'Minor Subdivide':
            offer_lows.append(round(mv * 0.75, 2))
            offer_highs.append(round(mv * 0.90, 2))
        elif decision == 'Excluded':
            offer_lows.append(0)
            offer_highs.append(0)
        else:  # Regular Flip
            offer_lows.append(round(mv * 0.40, 2))
            offer_highs.append(round(mv * 0.60, 2))

    df['Offer Low $'] = offer_lows
    df['Offer High $'] = offer_highs
    return df


def stage1_external_ref_ids(df, prefix='DM'):
    """
    Generate External Ref ID: MMYY-XXX-ST-####
    XXX = DM or CC depending on pipeline.
    """
    now = datetime.now()
    date_str = now.strftime('%m%y')

    ids = []
    counter = 1
    for _, row in df.iterrows():
        state = str(row.get('Parcel State', 'XX')).strip().upper()[:2]
        ref_id = f"{date_str}-{prefix}-{state}-{str(counter).zfill(4)}"
        ids.append(ref_id)
        counter += 1

    df['External Ref ID'] = ids
    return df


def stage1_currency_format(df):
    """Round currency columns to 2 decimal places."""
    for col in CURRENCY_COLUMNS:
        if col in df.columns:
            df[col] = pd.to_numeric(df[col], errors='coerce').round(2)
    return df


def run_stage1(df, run_dm=True):
    """Execute all Stage 1 steps. Returns full df (ZERO-DELETION) and optionally DM-filtered df."""
    audit = {'initial_count': len(df)}

    print("--- STAGE 1: Data Preparation & Analysis ---")
    df = stage1_validate_required(df)
    df = stage1_kill_switches(df)
    df, band_ppa = stage1_calculate_bands(df)
    compressions = stage1_compression_metrics(df, band_ppa)
    df = stage1_decision_logic(df, compressions)

    df_dm = None
    if run_dm:
        df_dm = stage1_filter_dm(df)
        df_dm = stage1_offer_generation(df_dm)
        df_dm = stage1_external_ref_ids(df_dm, prefix='DM')
        df_dm = stage1_currency_format(df_dm)

    # Also set offers on the full df for subdivide analysis
    df = stage1_offer_generation(df)
    df = stage1_external_ref_ids(df, prefix='DM')
    df = stage1_currency_format(df)

    audit['final_count'] = len(df)
    audit['dm_count'] = len(df_dm) if df_dm is not None else 0
    audit['compressions'] = compressions
    audit['band_ppa'] = {k: round(v, 2) for k, v in band_ppa.items()}

    return df, df_dm, audit


# ──────────────────────────────────────────────────────────────────────────────
# STAGE 2: SUBDIVIDE PDF REPORT
# ──────────────────────────────────────────────────────────────────────────────

def generate_subdivide_html(df, audit):
    """Generate HTML for subdivide PDF report with exact 6 sections, steel blue header, max 2 pages."""
    compressions = audit.get('compressions', {})
    band_ppa = audit.get('band_ppa', {})

    county = df['Parcel County'].mode().iloc[0] if 'Parcel County' in df.columns and len(df) > 0 else 'UNKNOWN'
    state = df['Parcel State'].mode().iloc[0] if 'Parcel State' in df.columns and len(df) > 0 else 'XX'
    date_str = datetime.now().strftime('%B %d, %Y')

    # Count decisions
    decision_counts = df['Subdivide Decision'].value_counts().to_dict()
    major_count = decision_counts.get('Major Subdivide', 0)
    minor_count = decision_counts.get('Minor Subdivide', 0)
    flip_count = decision_counts.get('Regular Flip', 0)
    excluded_count = decision_counts.get('Excluded', 0)

    # Build compression rows
    compression_rows = ''
    for key, data in compressions.items():
        status = '<span style="color:green;font-weight:bold;">PASS</span>' if data['passes'] else '<span style="color:red;font-weight:bold;">FAIL</span>'
        compression_rows += f"""
        <tr>
            <td>{key.replace('_to_', ' → ')}</td>
            <td>{data['ratio']:.3f}x</td>
            <td>{data['threshold']}x</td>
            <td>{status}</td>
        </tr>"""

    # Build band PPA rows
    band_rows = ''
    for band in ['5-10', '10-15', '15-20', '20+']:
        ppa_val = band_ppa.get(band, 0)
        count = len(df[df['Subdivide Band'] == band])
        band_rows += f"""
        <tr>
            <td>{band} acres</td>
            <td>{count}</td>
            <td>${ppa_val:,.0f}</td>
        </tr>"""

    # Top subdivide candidates (up to 10)
    subdivide_df = df[df['Subdivide Decision'].isin(['Major Subdivide', 'Minor Subdivide'])].head(10)
    candidate_rows = ''
    for _, row in subdivide_df.iterrows():
        candidate_rows += f"""
        <tr>
            <td>{row.get('APN', 'N/A')}</td>
            <td>{row.get('Lot Acres', 0):.1f}</td>
            <td>${row.get('Market Value', 0):,.0f}</td>
            <td>${row.get('Market Price Per Acre', 0):,.0f}</td>
            <td>{row.get('Subdivide Decision', '')}</td>
            <td>${row.get('Offer Low $', 0):,.0f} - ${row.get('Offer High $', 0):,.0f}</td>
        </tr>"""

    if not candidate_rows:
        candidate_rows = '<tr><td colspan="6">No subdivide candidates identified</td></tr>'

    html = f"""<!DOCTYPE html>
<html>
<head>
<style>
    @page {{ size: letter; margin: 0.5in; }}
    body {{ font-family: Arial, sans-serif; font-size: 10px; color: #333; margin: 0; padding: 0; }}
    .header {{ background-color: #4682B4; color: white; padding: 15px 20px; margin-bottom: 15px; }}
    .header h1 {{ margin: 0; font-size: 18px; }}
    .header p {{ margin: 3px 0 0 0; font-size: 11px; opacity: 0.9; }}
    .section {{ margin-bottom: 12px; page-break-inside: avoid; }}
    .section h2 {{ font-size: 13px; color: #4682B4; border-bottom: 2px solid #4682B4; padding-bottom: 3px; margin-bottom: 6px; }}
    table {{ width: 100%; border-collapse: collapse; font-size: 9px; }}
    th {{ background-color: #4682B4; color: white; padding: 4px 6px; text-align: left; }}
    td {{ padding: 3px 6px; border-bottom: 1px solid #ddd; }}
    tr:nth-child(even) {{ background-color: #f8f8f8; }}
    .summary-grid {{ display: flex; gap: 15px; flex-wrap: wrap; }}
    .summary-box {{ background: #f0f4f8; border-left: 3px solid #4682B4; padding: 8px 12px; flex: 1; min-width: 120px; }}
    .summary-box .label {{ font-size: 9px; color: #666; text-transform: uppercase; }}
    .summary-box .value {{ font-size: 16px; font-weight: bold; color: #333; }}
    .recommendation {{ background: #f0f8f0; border: 1px solid #4682B4; padding: 10px; border-radius: 4px; }}
</style>
</head>
<body>

<!-- SECTION 1: HEADER -->
<div class="header">
    <h1>BH Land Group — Subdivide Analysis Report</h1>
    <p>{county} County, {state} | Generated {date_str}</p>
</div>

<!-- SECTION 2: EXECUTIVE SUMMARY -->
<div class="section">
    <h2>1. Executive Summary</h2>
    <div class="summary-grid">
        <div class="summary-box">
            <div class="label">Total Parcels</div>
            <div class="value">{len(df)}</div>
        </div>
        <div class="summary-box">
            <div class="label">Major Subdivide</div>
            <div class="value">{major_count}</div>
        </div>
        <div class="summary-box">
            <div class="label">Minor Subdivide</div>
            <div class="value">{minor_count}</div>
        </div>
        <div class="summary-box">
            <div class="label">Regular Flip</div>
            <div class="value">{flip_count}</div>
        </div>
        <div class="summary-box">
            <div class="label">Excluded</div>
            <div class="value">{excluded_count}</div>
        </div>
    </div>
</div>

<!-- SECTION 3: BAND ANALYSIS -->
<div class="section">
    <h2>2. Acreage Band Analysis (Average PPA)</h2>
    <table>
        <tr><th>Band</th><th>Parcel Count</th><th>Avg PPA</th></tr>
        {band_rows}
    </table>
</div>

<!-- SECTION 4: COMPRESSION METRICS -->
<div class="section">
    <h2>3. Compression Metrics</h2>
    <table>
        <tr><th>Comparison</th><th>Ratio</th><th>Threshold</th><th>Result</th></tr>
        {compression_rows}
    </table>
</div>

<!-- SECTION 5: TOP CANDIDATES -->
<div class="section">
    <h2>4. Top Subdivide Candidates</h2>
    <table>
        <tr><th>APN</th><th>Acres</th><th>Market Value</th><th>PPA</th><th>Decision</th><th>Offer Range</th></tr>
        {candidate_rows}
    </table>
</div>

<!-- SECTION 6: RECOMMENDATION -->
<div class="section">
    <h2>5. Recommendation</h2>
    <div class="recommendation">
        <p><strong>Market:</strong> {county} County, {state}</p>
        <p><strong>Subdivide Opportunity:</strong> {major_count + minor_count} parcels identified for potential subdivision.</p>
        <p><strong>Compression Signal:</strong> {'Strong — at least one metric passes threshold.' if any(c['passes'] for c in compressions.values()) else 'Weak — no compression metrics pass threshold. Consider regular flip strategy.'}</p>
        <p><strong>Next Steps:</strong> Review top candidates, verify zoning/subdivision regulations for {county} County, confirm road access and utility availability.</p>
    </div>
</div>

</body>
</html>"""
    return html


def stage2_generate_pdf(df, audit, output_dir):
    """Generate subdivide PDF report. Tries WeasyPrint first, falls back to fpdf2."""
    html_content = generate_subdivide_html(df, audit)

    county = df['Parcel County'].mode().iloc[0] if 'Parcel County' in df.columns and len(df) > 0 else 'UNKNOWN'
    state = df['Parcel State'].mode().iloc[0] if 'Parcel State' in df.columns and len(df) > 0 else 'XX'
    date_str = datetime.now().strftime('%b_%Y').upper()
    pdf_filename = f"{county}_{state}_Subdivide_Report_{date_str}.pdf"
    pdf_path = os.path.join(output_dir, pdf_filename)

    # Try WeasyPrint
    try:
        from weasyprint import HTML
        HTML(string=html_content).write_pdf(pdf_path)
        print(f"    PDF generated (WeasyPrint): {pdf_path}")
        return pdf_path
    except ImportError:
        print("    WeasyPrint not available, trying fpdf2 fallback...")
    except Exception as e:
        print(f"    WeasyPrint failed: {e}, trying fpdf2 fallback...")

    # Fallback to fpdf2
    try:
        from fpdf import FPDF

        class SubdividePDF(FPDF):
            def header(self):
                self.set_fill_color(70, 130, 180)  # Steel blue
                self.rect(0, 0, 210, 25, 'F')
                self.set_text_color(255, 255, 255)
                self.set_font('Helvetica', 'B', 14)
                self.set_y(5)
                self.cell(0, 8, 'BH Land Group - Subdivide Analysis Report', ln=True, align='L')
                self.set_font('Helvetica', '', 9)
                self.cell(0, 5, f'{county} County, {state} | Generated {datetime.now().strftime("%B %d, %Y")}', ln=True, align='L')
                self.set_text_color(0, 0, 0)
                self.ln(5)

            def section_title(self, title):
                self.set_font('Helvetica', 'B', 11)
                self.set_text_color(70, 130, 180)
                self.cell(0, 7, title, ln=True)
                self.set_draw_color(70, 130, 180)
                self.line(10, self.get_y(), 200, self.get_y())
                self.ln(2)
                self.set_text_color(0, 0, 0)

            def add_table(self, headers, data):
                self.set_font('Helvetica', 'B', 8)
                self.set_fill_color(70, 130, 180)
                self.set_text_color(255, 255, 255)
                col_w = (190) / len(headers)
                for h in headers:
                    self.cell(col_w, 5, str(h), border=1, fill=True, align='C')
                self.ln()
                self.set_text_color(0, 0, 0)
                self.set_font('Helvetica', '', 7)
                for i, row_data in enumerate(data):
                    if i % 2 == 0:
                        self.set_fill_color(248, 248, 248)
                    else:
                        self.set_fill_color(255, 255, 255)
                    for val in row_data:
                        self.cell(col_w, 4, str(val), border=1, fill=True, align='C')
                    self.ln()

        compressions = audit.get('compressions', {})
        band_ppa = audit.get('band_ppa', {})
        decision_counts = df['Subdivide Decision'].value_counts().to_dict()

        pdf = SubdividePDF()
        pdf.add_page()

        # Section 1: Executive Summary
        pdf.section_title('1. Executive Summary')
        pdf.set_font('Helvetica', '', 9)
        pdf.cell(0, 5, f'Total Parcels: {len(df)} | Major: {decision_counts.get("Major Subdivide", 0)} | Minor: {decision_counts.get("Minor Subdivide", 0)} | Flip: {decision_counts.get("Regular Flip", 0)} | Excluded: {decision_counts.get("Excluded", 0)}', ln=True)
        pdf.ln(3)

        # Section 2: Band Analysis
        pdf.section_title('2. Acreage Band Analysis')
        band_data = []
        for band in ['5-10', '10-15', '15-20', '20+']:
            count = len(df[df['Subdivide Band'] == band])
            ppa = band_ppa.get(band, 0)
            band_data.append([f'{band} ac', str(count), f'${ppa:,.0f}'])
        pdf.add_table(['Band', 'Count', 'Avg PPA'], band_data)
        pdf.ln(3)

        # Section 3: Compression Metrics
        pdf.section_title('3. Compression Metrics')
        comp_data = []
        for key, data in compressions.items():
            status = 'PASS' if data['passes'] else 'FAIL'
            comp_data.append([key.replace('_to_', ' > '), f"{data['ratio']:.3f}x", f"{data['threshold']}x", status])
        pdf.add_table(['Comparison', 'Ratio', 'Threshold', 'Result'], comp_data)
        pdf.ln(3)

        # Section 4: Top Candidates
        pdf.section_title('4. Top Subdivide Candidates')
        subdivide_df = df[df['Subdivide Decision'].isin(['Major Subdivide', 'Minor Subdivide'])].head(10)
        cand_data = []
        for _, row in subdivide_df.iterrows():
            cand_data.append([
                str(row.get('APN', 'N/A'))[:15],
                f"{row.get('Lot Acres', 0):.1f}",
                f"${row.get('Market Value', 0):,.0f}",
                row.get('Subdivide Decision', ''),
                f"${row.get('Offer Low $', 0):,.0f}-${row.get('Offer High $', 0):,.0f}",
            ])
        if cand_data:
            pdf.add_table(['APN', 'Acres', 'MV', 'Decision', 'Offer Range'], cand_data)
        else:
            pdf.set_font('Helvetica', 'I', 9)
            pdf.cell(0, 5, 'No subdivide candidates identified.', ln=True)
        pdf.ln(3)

        # Section 5: Recommendation
        pdf.section_title('5. Recommendation')
        pdf.set_font('Helvetica', '', 9)
        has_signal = any(c['passes'] for c in compressions.values())
        pdf.multi_cell(0, 4,
            f"Market: {county} County, {state}\n"
            f"Subdivide Opportunity: {decision_counts.get('Major Subdivide', 0) + decision_counts.get('Minor Subdivide', 0)} parcels identified.\n"
            f"Signal: {'Strong compression detected.' if has_signal else 'Weak compression — consider flip strategy.'}\n"
            f"Next: Verify zoning, road access, utilities."
        )
        pdf.ln(3)

        # Section 6: Methodology Note
        pdf.section_title('6. Methodology')
        pdf.set_font('Helvetica', '', 8)
        pdf.multi_cell(0, 3.5,
            "This analysis uses the 4-band subdivide model comparing Average PPA across acreage bands (5-10, 10-15, 15-20, 20+). "
            "Three compression metrics evaluate price differential: 20+>5-10 (1.7x), 20+>10-20 (1.7x), 15-20>5-10 (1.6x). "
            "Major Subdivide assigned when 20+ band compression passes. Minor when 15-20 compression passes. "
            "Offer ranges: Major/Minor 75-90% MV, Regular Flip 40-60% MV."
        )

        pdf.output(pdf_path)
        print(f"    PDF generated (fpdf2): {pdf_path}")
        return pdf_path

    except ImportError:
        print("    ERROR: Neither weasyprint nor fpdf2 installed. Saving HTML instead.")
        html_path = pdf_path.replace('.pdf', '.html')
        with open(html_path, 'w') as f:
            f.write(html_content)
        print(f"    HTML report saved: {html_path}")
        return html_path


# ──────────────────────────────────────────────────────────────────────────────
# STAGE 3: COLD CALL OUTPUT
# ──────────────────────────────────────────────────────────────────────────────

def run_stage3_cold_call(df_full, output_dir):
    """
    Cold Call pipeline — runs LAST.
    Starts from pre-filtered dataset: $50k min MV, 5ac min.
    Different pricing for minor subdivide: 65-75% (not 75-90%).
    CC- prefix on External Ref IDs.
    """
    print("\n--- STAGE 3: Cold Call Output ---")

    # Start from full df, apply CC-specific filters
    df_cc = df_full[
        (df_full['Kill Flags'] == '') &
        (df_full['Market Value'] >= 50000) &
        (df_full['Lot Acres'] >= 5)
    ].copy()
    print(f"    CC pre-filter: {len(df_cc)} records (MV>=$50k, Acres>=5, no kill flags)")

    # CC-specific offer generation
    cc_offer_lows = []
    cc_offer_highs = []
    for _, row in df_cc.iterrows():
        mv = row.get('Market Value', 0) or 0
        decision = row.get('Subdivide Decision', 'Regular Flip')

        if decision == 'Major Subdivide':
            cc_offer_lows.append(round(mv * 0.75, 2))
            cc_offer_highs.append(round(mv * 0.90, 2))
        elif decision == 'Minor Subdivide':
            # CC uses 65-75% for minor (not 75-90%)
            cc_offer_lows.append(round(mv * 0.65, 2))
            cc_offer_highs.append(round(mv * 0.75, 2))
        else:  # Regular Flip
            cc_offer_lows.append(round(mv * 0.40, 2))
            cc_offer_highs.append(round(mv * 0.60, 2))

    df_cc['Offer Low $'] = cc_offer_lows
    df_cc['Offer High $'] = cc_offer_highs

    # CC- prefix on IDs
    df_cc = stage1_external_ref_ids(df_cc, prefix='CC')

    # Currency formatting
    df_cc = stage1_currency_format(df_cc)

    # Output
    county = df_cc['Parcel County'].mode().iloc[0] if 'Parcel County' in df_cc.columns and len(df_cc) > 0 else 'UNKNOWN'
    state = df_cc['Parcel State'].mode().iloc[0] if 'Parcel State' in df_cc.columns and len(df_cc) > 0 else 'XX'
    now = datetime.now()
    cc_filename = f"{county.upper()} {state.upper()} Cold Call List {now.strftime('%b %Y').upper()}.xlsx"
    cc_path = os.path.join(output_dir, cc_filename)
    df_cc.to_excel(cc_path, index=False, engine='openpyxl')
    print(f"    Cold Call output: {cc_path} ({len(df_cc)} records)")

    return df_cc, cc_path


# ──────────────────────────────────────────────────────────────────────────────
# STAGE 4: GOOGLE DRIVE UPLOAD STUBS + LINK HANDOFF
# ──────────────────────────────────────────────────────────────────────────────

def stage4_drive_upload_stubs(output_files, output_dir):
    """
    Google Drive upload stubs + link handoff template.
    Creates a JSON template for each output file that can be used
    to upload to Google Drive via the MCP tools.
    """
    print("\n--- STAGE 4: Google Drive Upload Stubs ---")

    handoff = {
        'generated_at': datetime.now().isoformat(),
        'files': [],
        'upload_instructions': (
            'Use google_drive_upload_file MCP tool for each file. '
            'After upload, update the Airtable Mailers record with the Drive link.'
        ),
    }

    for filepath in output_files:
        filename = os.path.basename(filepath)
        ext = os.path.splitext(filename)[1].lower()
        mime_types = {
            '.xlsx': 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',
            '.pdf': 'application/pdf',
            '.html': 'text/html',
            '.json': 'application/json',
        }
        file_entry = {
            'local_path': filepath,
            'filename': filename,
            'mime_type': mime_types.get(ext, 'application/octet-stream'),
            'drive_folder': 'BH Land Group/Market Processing/Output',
            'drive_link': None,  # To be filled after upload
            'uploaded': False,
        }
        handoff['files'].append(file_entry)
        print(f"    Stub: {filename}")

    handoff_path = os.path.join(output_dir, 'drive_upload_handoff.json')
    with open(handoff_path, 'w') as f:
        json.dump(handoff, f, indent=2)
    print(f"    Handoff template saved: {handoff_path}")

    return handoff_path


# ──────────────────────────────────────────────────────────────────────────────
# AUDIT CHECKS
# ──────────────────────────────────────────────────────────────────────────────

def run_dm_audit(df, df_dm, audit):
    """Run DM audit checks C1-C14."""
    print(f"\n{'='*70}")
    print("DM AUDIT CHECKS (C1-C14)")
    print(f"{'='*70}")
    results = {}

    # C1: ZERO-DELETION RULE — full df count equals initial
    results['C1_zero_deletion'] = 'PASS' if len(df) == audit['initial_count'] else f'FAIL (expected {audit["initial_count"]}, got {len(df)})'

    # C2: All rows have External Ref ID
    if df_dm is not None and 'External Ref ID' in df_dm.columns:
        blank_ids = df_dm['External Ref ID'].isna().sum() + (df_dm['External Ref ID'] == '').sum()
        results['C2_all_ref_ids'] = 'PASS' if blank_ids == 0 else f'FAIL ({blank_ids} missing)'
    else:
        results['C2_all_ref_ids'] = 'SKIP (no DM output)'

    # C3: Ref IDs unique
    if df_dm is not None and 'External Ref ID' in df_dm.columns:
        dupes = df_dm['External Ref ID'].duplicated().sum()
        results['C3_unique_ref_ids'] = 'PASS' if dupes == 0 else f'FAIL ({dupes} dupes)'
    else:
        results['C3_unique_ref_ids'] = 'SKIP'

    # C4: DM filter range 10-80 acres
    if df_dm is not None and 'Lot Acres' in df_dm.columns:
        out_of_range = ((df_dm['Lot Acres'] < 10) | (df_dm['Lot Acres'] > 80)).sum()
        results['C4_dm_acre_range'] = 'PASS' if out_of_range == 0 else f'FAIL ({out_of_range} out of range)'
    else:
        results['C4_dm_acre_range'] = 'SKIP'

    # C5: No kill-flagged rows in DM output
    if df_dm is not None and 'Kill Flags' in df_dm.columns:
        killed_in_dm = (df_dm['Kill Flags'] != '').sum()
        results['C5_no_kills_in_dm'] = 'PASS' if killed_in_dm == 0 else f'FAIL ({killed_in_dm} kill-flagged)'
    else:
        results['C5_no_kills_in_dm'] = 'SKIP'

    # C6: All Subdivide Decisions assigned
    if 'Subdivide Decision' in df.columns:
        blank_dec = (df['Subdivide Decision'].isna() | (df['Subdivide Decision'] == '')).sum()
        results['C6_all_decisions'] = 'PASS' if blank_dec == 0 else f'FAIL ({blank_dec} missing)'
    else:
        results['C6_all_decisions'] = 'FAIL (column missing)'

    # C7: Band PPAs calculated
    band_ppa = audit.get('band_ppa', {})
    results['C7_band_ppas'] = 'PASS' if len(band_ppa) > 0 else 'FAIL (no band PPAs)'

    # C8: Compression metrics calculated
    compressions = audit.get('compressions', {})
    results['C8_compressions'] = 'PASS' if len(compressions) == 3 else f'FAIL ({len(compressions)}/3 metrics)'

    # C9: Offer amounts > 0 for non-excluded
    if df_dm is not None:
        non_excl = df_dm[df_dm.get('Subdivide Decision', pd.Series()) != 'Excluded']
        if len(non_excl) > 0 and 'Offer Low $' in non_excl.columns:
            zero_offers = (non_excl['Offer Low $'] <= 0).sum()
            results['C9_offers_positive'] = 'PASS' if zero_offers == 0 else f'FAIL ({zero_offers} zero offers)'
        else:
            results['C9_offers_positive'] = 'SKIP'
    else:
        results['C9_offers_positive'] = 'SKIP'

    # C10: Currency columns are numeric
    all_numeric = True
    check_df = df_dm if df_dm is not None else df
    for col in CURRENCY_COLUMNS:
        if col in check_df.columns:
            non_num = pd.to_numeric(check_df[col], errors='coerce').isna().sum()
            if non_num > 0:
                all_numeric = False
    results['C10_currency_numeric'] = 'PASS' if all_numeric else 'FAIL'

    # C11: Subdivide Band assigned to all
    if 'Subdivide Band' in df.columns:
        blank_band = (df['Subdivide Band'].isna() | (df['Subdivide Band'] == '')).sum()
        results['C11_bands_assigned'] = 'PASS' if blank_band == 0 else f'FAIL ({blank_band} missing)'
    else:
        results['C11_bands_assigned'] = 'FAIL (column missing)'

    # C12: Market Price Per Acre calculated
    if 'Market Price Per Acre' in df.columns:
        blank_mppa = df['Market Price Per Acre'].isna().sum()
        results['C12_mppa_calculated'] = 'PASS' if blank_mppa == 0 else f'FAIL ({blank_mppa} missing)'
    else:
        results['C12_mppa_calculated'] = 'FAIL (column missing)'

    # C13: Kill Flags column exists
    results['C13_kill_flags_col'] = 'PASS' if 'Kill Flags' in df.columns else 'FAIL'

    # C14: Validation Flags column exists
    results['C14_validation_flags_col'] = 'PASS' if 'Validation Flags' in df.columns else 'FAIL'

    for check, result in results.items():
        print(f"  {check}: {result}")

    all_pass = all('PASS' in str(v) or 'SKIP' in str(v) for v in results.values())
    print(f"\n  OVERALL: {'ALL CHECKS PASSED' if all_pass else 'SOME CHECKS FAILED'}")
    print(f"{'='*70}")

    return results


def run_cc_audit(df_cc):
    """Run Cold Call audit checks CC1-CC7."""
    print(f"\n{'='*70}")
    print("COLD CALL AUDIT CHECKS (CC1-CC7)")
    print(f"{'='*70}")
    results = {}

    # CC1: All MV >= $50k
    if 'Market Value' in df_cc.columns:
        low_mv = (df_cc['Market Value'] < 50000).sum()
        results['CC1_mv_min_50k'] = 'PASS' if low_mv == 0 else f'FAIL ({low_mv} below $50k)'
    else:
        results['CC1_mv_min_50k'] = 'FAIL (column missing)'

    # CC2: All Lot Acres >= 5
    if 'Lot Acres' in df_cc.columns:
        low_ac = (df_cc['Lot Acres'] < 5).sum()
        results['CC2_acres_min_5'] = 'PASS' if low_ac == 0 else f'FAIL ({low_ac} below 5ac)'
    else:
        results['CC2_acres_min_5'] = 'FAIL (column missing)'

    # CC3: No kill-flagged rows
    if 'Kill Flags' in df_cc.columns:
        killed = (df_cc['Kill Flags'] != '').sum()
        results['CC3_no_kills'] = 'PASS' if killed == 0 else f'FAIL ({killed} kill-flagged)'
    else:
        results['CC3_no_kills'] = 'SKIP'

    # CC4: All Ref IDs have CC- prefix
    if 'External Ref ID' in df_cc.columns:
        non_cc = (~df_cc['External Ref ID'].str.contains('-CC-', na=False)).sum()
        results['CC4_cc_prefix'] = 'PASS' if non_cc == 0 else f'FAIL ({non_cc} missing CC prefix)'
    else:
        results['CC4_cc_prefix'] = 'FAIL (column missing)'

    # CC5: Ref IDs unique
    if 'External Ref ID' in df_cc.columns:
        dupes = df_cc['External Ref ID'].duplicated().sum()
        results['CC5_unique_ids'] = 'PASS' if dupes == 0 else f'FAIL ({dupes} dupes)'
    else:
        results['CC5_unique_ids'] = 'FAIL (column missing)'

    # CC6: Minor subdivide offers in 65-75% range
    if 'Subdivide Decision' in df_cc.columns:
        minor = df_cc[df_cc['Subdivide Decision'] == 'Minor Subdivide']
        if len(minor) > 0 and 'Offer Low $' in minor.columns and 'Market Value' in minor.columns:
            bad_minor = 0
            for _, row in minor.iterrows():
                mv = row['Market Value']
                if mv > 0:
                    low_pct = row['Offer Low $'] / mv
                    high_pct = row['Offer High $'] / mv
                    if abs(low_pct - 0.65) > 0.01 or abs(high_pct - 0.75) > 0.01:
                        bad_minor += 1
            results['CC6_minor_pricing'] = 'PASS' if bad_minor == 0 else f'FAIL ({bad_minor} wrong pricing)'
        else:
            results['CC6_minor_pricing'] = 'SKIP (no minor subdivide rows)'
    else:
        results['CC6_minor_pricing'] = 'SKIP'

    # CC7: Offers positive for all rows
    if 'Offer Low $' in df_cc.columns:
        zero_off = (df_cc['Offer Low $'] <= 0).sum()
        results['CC7_offers_positive'] = 'PASS' if zero_off == 0 else f'FAIL ({zero_off} zero offers)'
    else:
        results['CC7_offers_positive'] = 'FAIL (column missing)'

    for check, result in results.items():
        print(f"  {check}: {result}")

    all_pass = all('PASS' in str(v) or 'SKIP' in str(v) for v in results.values())
    print(f"\n  OVERALL: {'ALL CHECKS PASSED' if all_pass else 'SOME CHECKS FAILED'}")
    print(f"{'='*70}")

    return results


# ──────────────────────────────────────────────────────────────────────────────
# MAIN
# ──────────────────────────────────────────────────────────────────────────────

def main():
    if len(sys.argv) < 3:
        print("Usage: python3 process_market_v6.py <input_file> <output_dir> [--dm] [--subdivide] [--cc] [--all]")
        sys.exit(1)

    input_file = sys.argv[1]
    output_dir = sys.argv[2]
    flags = sys.argv[3:]

    if not os.path.exists(input_file):
        print(f"Error: Input file not found: {input_file}")
        sys.exit(1)

    os.makedirs(output_dir, exist_ok=True)

    run_dm = '--dm' in flags or '--all' in flags
    run_subdivide = '--subdivide' in flags or '--all' in flags
    run_cc = '--cc' in flags or '--all' in flags

    if not any([run_dm, run_subdivide, run_cc]):
        print("Error: Specify at least one flag: --dm, --subdivide, --cc, or --all")
        sys.exit(1)

    print(f"\n{'='*70}")
    print("BH LAND GROUP — V6 PIPELINE")
    print(f"{'='*70}")
    print(f"Input: {input_file}")
    print(f"Output dir: {output_dir}")
    print(f"Pipelines: DM={run_dm} | Subdivide={run_subdivide} | CC={run_cc}")
    print()

    # Load data
    ext = os.path.splitext(input_file)[1].lower()
    if ext == '.csv':
        df = pd.read_csv(input_file)
    elif ext in ['.xlsx', '.xls']:
        df = pd.read_excel(input_file, engine='openpyxl')
    else:
        print(f"Error: Unsupported file type: {ext}")
        sys.exit(1)

    print(f"Loaded {len(df)} records.\n")

    output_files = []

    # Stage 1: Always runs
    df_full, df_dm, audit = run_stage1(df, run_dm=run_dm)

    # DM output
    if run_dm and df_dm is not None and len(df_dm) > 0:
        county = df_dm['Parcel County'].mode().iloc[0] if len(df_dm) > 0 else 'UNKNOWN'
        state = df_dm['Parcel State'].mode().iloc[0] if len(df_dm) > 0 else 'XX'
        now = datetime.now()
        dm_filename = f"{str(county).upper()} {str(state).upper()} Direct Mail {now.strftime('%b %Y').upper()}.xlsx"
        dm_path = os.path.join(output_dir, dm_filename)
        df_dm.to_excel(dm_path, index=False, engine='openpyxl')
        output_files.append(dm_path)
        print(f"\n    DM output: {dm_path} ({len(df_dm)} records)")

        # DM Audit
        run_dm_audit(df_full, df_dm, audit)

    # Stage 2: Subdivide PDF
    if run_subdivide:
        print("\n--- STAGE 2: Subdivide PDF Report ---")
        pdf_path = stage2_generate_pdf(df_full, audit, output_dir)
        output_files.append(pdf_path)

    # Stage 3: Cold Call (runs LAST)
    if run_cc:
        df_cc, cc_path = run_stage3_cold_call(df_full, output_dir)
        output_files.append(cc_path)
        run_cc_audit(df_cc)

    # Stage 4: Drive upload stubs
    if output_files:
        handoff_path = stage4_drive_upload_stubs(output_files, output_dir)
        output_files.append(handoff_path)

    print(f"\n{'='*70}")
    print(f"V6 Pipeline Complete. {len(output_files)} files generated.")
    for f in output_files:
        print(f"  -> {f}")
    print(f"{'='*70}\n")


if __name__ == '__main__':
    main()
