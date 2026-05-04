#!/usr/bin/env python3
"""
SMS Pipeline: Full 3-stage market processing for SMS-ready mailer lists.
Usage: python3 process_market.py <input_file> <output_dir>

Stage 1: Column renaming, sorting, validation, kill switches, acreage bands, offer branches, External Ref ID, currency formatting
Stage 2: GHL phone optimization, phone validation, Safety Status, final column reorder
Stage 3: All 10 audit checks C1-C10
"""

import pandas as pd
import numpy as np
import re
import sys
import os
from datetime import datetime
from openpyxl import load_workbook
from openpyxl.styles import numbers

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

COLUMN_RENAME_MAP = {
    'Lot Acres': 'Acreage',
    'Owner 1 First Name': 'First Name',
    'Owner 1 Last Name': 'Last Name',
}

REQUIRED_FIELDS = [
    'Acreage', 'Market Value', 'Parcel State', 'Parcel County', 'APN',
    'First Name', 'Last Name',
]

INVALID_AREA_CODES = [
    '000', '111', '211', '311', '411', '511', '611', '711', '811', '911',
    '555',
]

CORE_FOUR_COLS = ['APN', 'Parcel County', 'Parcel State', 'Acreage']

STRATEGIC_DATA_BLOCK = [
    'Market Value', 'Market Price Per Acre', 'Acreage Band',
    'Offer Branch', 'Offer Low $', 'Offer High $',
    'First Name', 'Last Name', 'Mailing Address', 'Mailing City',
    'Mailing State', 'Mailing Zip', 'Mobile 1', 'Mobile 2',
    'Safety Status', 'External Ref ID', 'DNC Flag',
]

CURRENCY_COLUMNS = ['Market Value', 'Market Price Per Acre', 'Offer Low $', 'Offer High $']


# ──────────────────────────────────────────────────────────────────────────────
# STAGE 1
# ──────────────────────────────────────────────────────────────────────────────

def stage1_rename_columns(df):
    """Rename source columns to standard names."""
    df = df.rename(columns=COLUMN_RENAME_MAP)
    return df


def stage1_sort_by_acreage(df):
    """Sort by Acreage ascending BEFORE External Ref ID assignment."""
    df = df.sort_values('Acreage', ascending=True).reset_index(drop=True)
    return df


def stage1_validate_required(df):
    """Drop rows missing any required field. Returns (clean_df, dropped_count)."""
    before = len(df)
    df = df.dropna(subset=[f for f in REQUIRED_FIELDS if f in df.columns])
    dropped = before - len(df)
    return df, dropped


def stage1_kill_yadkin(df):
    """Kill switch: remove Yadkin County, NC."""
    mask = (
        df['Parcel County'].str.upper().str.strip() == 'YADKIN'
    ) & (
        df['Parcel State'].str.upper().str.strip() == 'NC'
    )
    removed = mask.sum()
    df = df[~mask].reset_index(drop=True)
    return df, removed


def stage1_kill_low_mv(df):
    """Kill switch: remove rows with Market Value < $50,000."""
    df['Market Value'] = pd.to_numeric(df.get('Market Value', pd.Series(dtype=float)), errors='coerce')
    mask = df['Market Value'] < 50000
    removed = mask.sum()
    df = df[~mask].reset_index(drop=True)
    return df, removed


def stage1_kill_owner_scrub(df):
    """Kill switch: remove rows where owner name matches scrub keywords."""
    combined_name = (
        df.get('First Name', pd.Series('', index=df.index)).fillna('').astype(str) + ' ' +
        df.get('Last Name', pd.Series('', index=df.index)).fillna('').astype(str)
    ).str.upper()
    pattern = '|'.join([re.escape(kw) for kw in OWNER_SCRUB_KEYWORDS])
    mask = combined_name.str.contains(pattern, na=False)
    removed = mask.sum()
    df = df[~mask].reset_index(drop=True)
    return df, removed


def assign_acreage_band(acreage):
    """Assign acreage band label."""
    if 1.00 <= acreage <= 4.99:
        return '1.00-4.99'
    elif 5.00 <= acreage <= 14.99:
        return '5.00-14.99'
    elif acreage >= 15.00:
        return '15.00+'
    else:
        return 'UNDER-1'


def stage1_acreage_bands(df):
    """Create Acreage Band column."""
    df['Acreage Band'] = df['Acreage'].apply(assign_acreage_band)
    return df


def stage1_calculate_mppa(df):
    """Calculate Market Price Per Acre."""
    df['Market Price Per Acre'] = np.where(
        df['Acreage'] > 0,
        df['Market Value'] / df['Acreage'],
        0
    )
    return df


def assign_offer_branch(row):
    """
    Determine offer branch and calculate offer amounts.
    A: Blind single offer at 50% (low) / 60% (high)
    B: Blind range at 45% (low) / 60% (high) — neutral
    C: Blind single offer at 60%
    """
    mv = row.get('Market Value', 0) or 0
    acreage = row.get('Acreage', 0) or 0
    mppa = row.get('Market Price Per Acre', 0) or 0

    if acreage >= 15.0:
        branch = 'A'
        low = round(mv * 0.50, 2)
        high = round(mv * 0.60, 2)
    elif 5.0 <= acreage < 15.0:
        branch = 'B'
        low = round(mv * 0.45, 2)
        high = round(mv * 0.60, 2)
    else:
        branch = 'C'
        low = round(mv * 0.60, 2)
        high = round(mv * 0.60, 2)

    return pd.Series({'Offer Branch': branch, 'Offer Low $': low, 'Offer High $': high})


def stage1_offer_branches(df):
    """Assign offer branch and calculate offer amounts."""
    offers = df.apply(assign_offer_branch, axis=1)
    df = pd.concat([df, offers], axis=1)
    return df


def generate_external_ref_id(row, idx, date_str, state_abbr):
    """
    Generate External Ref ID in format MMYY-XXX-STATE-####
    XXX = SMS
    """
    seq = str(idx + 1).zfill(4)
    return f"{date_str}-SMS-{state_abbr}-{seq}"


def stage1_external_ref_ids(df):
    """Assign External Ref IDs. Must be called AFTER sorting."""
    now = datetime.now()
    date_str = now.strftime('%m%y')

    if 'Parcel State' in df.columns:
        state_col = df['Parcel State'].str.upper().str.strip()
    else:
        state_col = pd.Series(['XX'] * len(df), index=df.index)

    ids = []
    for idx, row in df.iterrows():
        st = state_col.loc[idx] if pd.notna(state_col.loc[idx]) else 'XX'
        ids.append(generate_external_ref_id(row, len(ids), date_str, st))

    df['External Ref ID'] = ids
    return df


def stage1_delete_calc_acreage(df):
    """DELETE Calc Acreage column if it exists."""
    if 'Calc Acreage' in df.columns:
        df = df.drop(columns=['Calc Acreage'])
    return df


def stage1_currency_formatting(df):
    """Round currency columns to 2 decimal places."""
    for col in CURRENCY_COLUMNS:
        if col in df.columns:
            df[col] = pd.to_numeric(df[col], errors='coerce').round(2)
    return df


def run_stage1(df):
    """Execute all Stage 1 steps in order."""
    audit = {}
    initial_count = len(df)

    df = stage1_rename_columns(df)
    df = stage1_sort_by_acreage(df)
    df, dropped_req = stage1_validate_required(df)
    audit['dropped_required_fields'] = dropped_req

    df, yadkin_removed = stage1_kill_yadkin(df)
    audit['yadkin_removed'] = yadkin_removed

    df, low_mv_removed = stage1_kill_low_mv(df)
    audit['low_mv_removed'] = low_mv_removed

    df, owner_scrub_removed = stage1_kill_owner_scrub(df)
    audit['owner_scrub_removed'] = owner_scrub_removed

    df = stage1_acreage_bands(df)
    df = stage1_calculate_mppa(df)
    df = stage1_offer_branches(df)
    df = stage1_external_ref_ids(df)
    df = stage1_delete_calc_acreage(df)
    df = stage1_currency_formatting(df)

    audit['stage1_output_count'] = len(df)
    audit['stage1_total_removed'] = initial_count - len(df)

    print(f"  [Stage 1] Input: {initial_count} | Output: {len(df)}")
    print(f"    Dropped (required fields): {dropped_req}")
    print(f"    Kill: Yadkin NC: {yadkin_removed}")
    print(f"    Kill: MV<$50k: {low_mv_removed}")
    print(f"    Kill: Owner Scrub: {owner_scrub_removed}")

    return df, audit


# ──────────────────────────────────────────────────────────────────────────────
# STAGE 2
# ──────────────────────────────────────────────────────────────────────────────

def clean_phone(phone_str):
    """Strip non-numeric characters from phone number."""
    if pd.isna(phone_str) or str(phone_str).strip() == '':
        return ''
    return re.sub(r'[^\d]', '', str(phone_str).strip())


def is_valid_phone(phone):
    """Validate a 10-digit US phone number."""
    if not phone or len(phone) != 10:
        return False
    area_code = phone[:3]
    if area_code in INVALID_AREA_CODES:
        return False
    if len(set(phone)) == 1:
        return False
    sequential_asc = ''.join([str(i) for i in range(10)])
    sequential_desc = sequential_asc[::-1]
    if phone in sequential_asc or phone in sequential_desc:
        return False
    for i in range(len(phone) - 6):
        segment = phone[i:i+7]
        if segment in sequential_asc or segment in sequential_desc:
            return False
    return True


def phones_are_duplicate(p1, p2):
    """Reject if last 7 digits are identical."""
    if not p1 or not p2:
        return False
    return p1[-7:] == p2[-7:]


def get_phone_columns(df):
    """Identify available phone columns in the dataframe."""
    phone_cols = {}
    possible_mobile_1 = ['Owner 1 Mobile Phone', 'Owner1 Mobile', 'Mobile Phone 1']
    possible_mobile_2 = ['Owner 1 Mobile Phone 2', 'Owner1 Mobile 2', 'Mobile Phone 2']
    possible_landline_1 = ['Owner 1 Landline Phone', 'Owner1 Landline', 'Landline Phone 1']
    possible_mobile_o2 = ['Owner 2 Mobile Phone', 'Owner2 Mobile']
    possible_landline_o2 = ['Owner 2 Landline Phone', 'Owner2 Landline']

    for col_list, key in [
        (possible_mobile_1, 'mobile1'),
        (possible_mobile_2, 'mobile2'),
        (possible_landline_1, 'landline1'),
        (possible_mobile_o2, 'owner2_mobile'),
        (possible_landline_o2, 'owner2_landline'),
    ]:
        for c in col_list:
            if c in df.columns:
                phone_cols[key] = c
                break
    return phone_cols


def stage2_ghl_phone_optimization(df):
    """
    Mobile 1: Primary best mobile Owner 1, fallback landline
    Mobile 2: Secondary unique mobile Owner 1, fallback Owner 2 mobile, NO landline fallback
    """
    phone_cols = get_phone_columns(df)

    mobile1_results = []
    mobile2_results = []

    for _, row in df.iterrows():
        # Gather raw values
        m1_raw = clean_phone(row.get(phone_cols.get('mobile1', ''), ''))
        m2_raw = clean_phone(row.get(phone_cols.get('mobile2', ''), ''))
        ll1_raw = clean_phone(row.get(phone_cols.get('landline1', ''), ''))
        o2m_raw = clean_phone(row.get(phone_cols.get('owner2_mobile', ''), ''))

        # Mobile 1: best mobile Owner 1, fallback landline
        mob1 = ''
        if is_valid_phone(m1_raw):
            mob1 = m1_raw
        elif is_valid_phone(m2_raw):
            mob1 = m2_raw
        elif is_valid_phone(ll1_raw):
            mob1 = ll1_raw

        # Mobile 2: secondary unique mobile Owner 1, fallback Owner 2 mobile, NO landline
        mob2 = ''
        candidates = []
        if is_valid_phone(m2_raw) and m2_raw != mob1:
            candidates.append(m2_raw)
        if is_valid_phone(m1_raw) and m1_raw != mob1:
            candidates.append(m1_raw)
        if is_valid_phone(o2m_raw):
            candidates.append(o2m_raw)

        for c in candidates:
            if not phones_are_duplicate(mob1, c):
                mob2 = c
                break

        mobile1_results.append(mob1)
        mobile2_results.append(mob2)

    df['Mobile 1'] = mobile1_results
    df['Mobile 2'] = mobile2_results

    return df


def stage2_safety_status(df):
    """Set Safety Status to LITIGATOR if any DNC flag is present."""
    dnc_cols = [c for c in df.columns if 'DNC' in c.upper() or 'DO NOT CALL' in c.upper()]

    def check_dnc(row):
        for col in dnc_cols:
            val = str(row.get(col, '')).strip().upper()
            if val in ['TRUE', '1', 'YES', 'Y', 'X']:
                return 'LITIGATOR'
        return ''

    df['Safety Status'] = df.apply(check_dnc, axis=1)
    return df


def stage2_column_reorder(df):
    """
    Final column reorder: Core-Four + Strategic Data Block positions 1-21.
    Any remaining columns follow after.
    """
    ordered = []
    # Positions 1-4: Core Four
    for col in CORE_FOUR_COLS:
        if col in df.columns:
            ordered.append(col)

    # Positions 5-21: Strategic Data Block
    for col in STRATEGIC_DATA_BLOCK:
        if col in df.columns and col not in ordered:
            ordered.append(col)

    # Remaining columns
    for col in df.columns:
        if col not in ordered:
            ordered.append(col)

    df = df[ordered]
    return df


def run_stage2(df):
    """Execute all Stage 2 steps."""
    audit = {}
    df = stage2_ghl_phone_optimization(df)
    df = stage2_safety_status(df)

    litigator_count = (df['Safety Status'] == 'LITIGATOR').sum()
    audit['litigator_flagged'] = litigator_count

    phones_populated = (df['Mobile 1'] != '').sum()
    audit['mobile1_populated'] = phones_populated
    phones2_populated = (df['Mobile 2'] != '').sum()
    audit['mobile2_populated'] = phones2_populated

    df = stage2_column_reorder(df)

    print(f"  [Stage 2] LITIGATOR flagged: {litigator_count}")
    print(f"    Mobile 1 populated: {phones_populated}/{len(df)}")
    print(f"    Mobile 2 populated: {phones2_populated}/{len(df)}")

    return df, audit


# ──────────────────────────────────────────────────────────────────────────────
# STAGE 3 — AUDIT CHECKS C1-C10
# ──────────────────────────────────────────────────────────────────────────────

def run_stage3_audit(df, stage1_audit, stage2_audit):
    """
    Run all 10 audit checks.
    C1:  No blank APNs
    C2:  No blank Acreage
    C3:  All Acreage > 0
    C4:  No blank Market Value
    C5:  All Market Value >= $50,000
    C6:  No owner scrub keywords in First/Last Name
    C7:  No Yadkin NC records
    C8:  External Ref IDs all unique
    C9:  Calc Acreage column deleted
    C10: All currency columns are numeric
    """
    results = {}

    # C1: No blank APNs
    blank_apn = df['APN'].isna().sum() if 'APN' in df.columns else -1
    results['C1_no_blank_apn'] = 'PASS' if blank_apn == 0 else f'FAIL ({blank_apn} blank)'

    # C2: No blank Acreage
    blank_acreage = df['Acreage'].isna().sum() if 'Acreage' in df.columns else -1
    results['C2_no_blank_acreage'] = 'PASS' if blank_acreage == 0 else f'FAIL ({blank_acreage} blank)'

    # C3: All Acreage > 0
    if 'Acreage' in df.columns:
        bad_acreage = (df['Acreage'] <= 0).sum()
        results['C3_acreage_positive'] = 'PASS' if bad_acreage == 0 else f'FAIL ({bad_acreage} non-positive)'
    else:
        results['C3_acreage_positive'] = 'FAIL (column missing)'

    # C4: No blank Market Value
    blank_mv = df['Market Value'].isna().sum() if 'Market Value' in df.columns else -1
    results['C4_no_blank_mv'] = 'PASS' if blank_mv == 0 else f'FAIL ({blank_mv} blank)'

    # C5: All Market Value >= $50,000
    if 'Market Value' in df.columns:
        low_mv = (df['Market Value'] < 50000).sum()
        results['C5_mv_above_50k'] = 'PASS' if low_mv == 0 else f'FAIL ({low_mv} below $50k)'
    else:
        results['C5_mv_above_50k'] = 'FAIL (column missing)'

    # C6: No owner scrub keywords
    if 'First Name' in df.columns and 'Last Name' in df.columns:
        combined = (
            df['First Name'].fillna('').astype(str) + ' ' +
            df['Last Name'].fillna('').astype(str)
        ).str.upper()
        pattern = '|'.join([re.escape(kw) for kw in OWNER_SCRUB_KEYWORDS])
        scrub_hits = combined.str.contains(pattern, na=False).sum()
        results['C6_no_scrub_keywords'] = 'PASS' if scrub_hits == 0 else f'FAIL ({scrub_hits} matches)'
    else:
        results['C6_no_scrub_keywords'] = 'FAIL (columns missing)'

    # C7: No Yadkin NC records
    if 'Parcel County' in df.columns and 'Parcel State' in df.columns:
        yadkin_mask = (
            df['Parcel County'].str.upper().str.strip() == 'YADKIN'
        ) & (
            df['Parcel State'].str.upper().str.strip() == 'NC'
        )
        yadkin_count = yadkin_mask.sum()
        results['C7_no_yadkin_nc'] = 'PASS' if yadkin_count == 0 else f'FAIL ({yadkin_count} records)'
    else:
        results['C7_no_yadkin_nc'] = 'FAIL (columns missing)'

    # C8: External Ref IDs all unique
    if 'External Ref ID' in df.columns:
        dupes = df['External Ref ID'].duplicated().sum()
        results['C8_unique_ref_ids'] = 'PASS' if dupes == 0 else f'FAIL ({dupes} duplicates)'
    else:
        results['C8_unique_ref_ids'] = 'FAIL (column missing)'

    # C9: Calc Acreage deleted
    results['C9_calc_acreage_deleted'] = 'PASS' if 'Calc Acreage' not in df.columns else 'FAIL (still present)'

    # C10: Currency columns are numeric
    all_numeric = True
    for col in CURRENCY_COLUMNS:
        if col in df.columns:
            non_numeric = pd.to_numeric(df[col], errors='coerce').isna().sum()
            if non_numeric > 0:
                all_numeric = False
    results['C10_currency_numeric'] = 'PASS' if all_numeric else 'FAIL'

    # Print audit report
    print(f"\n{'='*70}")
    print("STAGE 3 — AUDIT REPORT (C1-C10)")
    print(f"{'='*70}")
    all_pass = True
    for check, result in results.items():
        status = 'PASS' if 'PASS' in result else 'FAIL'
        if status == 'FAIL':
            all_pass = False
        print(f"  {check}: {result}")
    print(f"{'='*70}")
    print(f"  OVERALL: {'ALL CHECKS PASSED' if all_pass else 'SOME CHECKS FAILED'}")
    print(f"{'='*70}\n")

    return results


# ──────────────────────────────────────────────────────────────────────────────
# OUTPUT
# ──────────────────────────────────────────────────────────────────────────────

def generate_output_filename(df):
    """
    Generate filename: COUNTY STATE ACREAGE-RANGE ACRES MON YYYY Priced SMS Ready.xlsx
    """
    if 'Parcel County' in df.columns:
        county = df['Parcel County'].mode().iloc[0] if len(df) > 0 else 'UNKNOWN'
        county = str(county).strip().upper()
    else:
        county = 'UNKNOWN'

    if 'Parcel State' in df.columns:
        state = df['Parcel State'].mode().iloc[0] if len(df) > 0 else 'XX'
        state = str(state).strip().upper()
    else:
        state = 'XX'

    if 'Acreage' in df.columns and len(df) > 0:
        min_ac = int(df['Acreage'].min())
        max_ac = int(df['Acreage'].max())
        acreage_range = f"{min_ac}-{max_ac}"
    else:
        acreage_range = '0-0'

    now = datetime.now()
    month = now.strftime('%b').upper()
    year = now.strftime('%Y')

    filename = f"{county} {state} {acreage_range} ACRES {month} {year} Priced SMS Ready.xlsx"
    return filename


def write_output(df, output_dir, filename):
    """Write DataFrame to formatted Excel file."""
    filepath = os.path.join(output_dir, filename)
    df.to_excel(filepath, index=False, engine='openpyxl')

    # Apply currency formatting
    wb = load_workbook(filepath)
    ws = wb.active
    headers = {cell.value: cell.column for cell in ws[1]}

    for col_name in CURRENCY_COLUMNS:
        if col_name in headers:
            col_idx = headers[col_name]
            for row in range(2, ws.max_row + 1):
                cell = ws.cell(row=row, column=col_idx)
                if cell.value is not None:
                    cell.number_format = '$#,##0.00'

    wb.save(filepath)
    return filepath


# ──────────────────────────────────────────────────────────────────────────────
# MAIN
# ──────────────────────────────────────────────────────────────────────────────

def main():
    if len(sys.argv) != 3:
        print("Usage: python3 process_market.py <input_file> <output_dir>")
        sys.exit(1)

    input_file = sys.argv[1]
    output_dir = sys.argv[2]

    if not os.path.exists(input_file):
        print(f"Error: Input file not found: {input_file}")
        sys.exit(1)

    os.makedirs(output_dir, exist_ok=True)

    print(f"\n{'='*70}")
    print("BH LAND GROUP — SMS PIPELINE")
    print(f"{'='*70}")
    print(f"Input: {input_file}")
    print(f"Output dir: {output_dir}")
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

    # Stage 1
    print("--- STAGE 1: Data Preparation ---")
    df, stage1_audit = run_stage1(df)

    # Stage 2
    print("\n--- STAGE 2: Phone Optimization & Reorder ---")
    df, stage2_audit = run_stage2(df)

    # Stage 3
    print("\n--- STAGE 3: Audit Checks ---")
    audit_results = run_stage3_audit(df, stage1_audit, stage2_audit)

    # Write output
    filename = generate_output_filename(df)
    filepath = write_output(df, output_dir, filename)

    print(f"Output written: {filepath}")
    print(f"Final record count: {len(df)}")
    print(f"\nPipeline complete.\n")


if __name__ == '__main__':
    main()
