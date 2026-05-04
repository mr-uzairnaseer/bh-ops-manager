#!/usr/bin/env python3
"""
Bulk Import Workflow: Import mailer spreadsheets into Airtable.
Reads spreadsheet_mapping.json, parses filenames, analyzes spreadsheets,
checks for duplicates, and creates Airtable records via subprocess MCP calls.

Usage: python3 bulk_import.py [--dry-run] [--phase <1|5|10|all>]
"""

import json
import os
import re
import sys
import time
import subprocess
from datetime import datetime

# ──────────────────────────────────────────────────────────────────────────────
# CONSTANTS
# ──────────────────────────────────────────────────────────────────────────────

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
BASE_DIR = os.path.dirname(os.path.dirname(SCRIPT_DIR))
MAPPING_FILE = os.path.join(SCRIPT_DIR, 'spreadsheet_mapping.json')
CREATED_RECORDS_FILE = os.path.join(SCRIPT_DIR, 'created_records.json')
FAILED_RECORDS_FILE = os.path.join(SCRIPT_DIR, 'failed_records.json')

FILENAME_PATTERN = re.compile(
    r'^(.+?)\s+([A-Z]{2})\s+(\d+-\d+)\s+ACRES\s+([A-Z]{3})\s+(\d{4})\s+Priced Direct Mail\.xlsx$'
)

AIRTABLE_BASE_ID = "appWIQ3Ulr221EqkB"
AIRTABLE_MAILERS_TABLE_ID = "tbl120HR6CE4yiPi9"

MAILER_PRICE = 0.59

API_DELAY = 0.5  # seconds between API calls


# ──────────────────────────────────────────────────────────────────────────────
# FUNCTIONS
# ──────────────────────────────────────────────────────────────────────────────

def load_mapping():
    """Load spreadsheet mapping configuration."""
    if not os.path.exists(MAPPING_FILE):
        print(f"Warning: {MAPPING_FILE} not found. Creating empty mapping.")
        mapping = {
            'source_directory': '',
            'files': [],
            'google_drive_base_url': '',
        }
        with open(MAPPING_FILE, 'w') as f:
            json.dump(mapping, f, indent=2)
        return mapping

    with open(MAPPING_FILE, 'r') as f:
        return json.load(f)


def get_gdrive_link(path):
    """
    Convert a local file path to a Google Drive link.
    Uses the mapping file's google_drive_base_url or returns a placeholder.
    """
    mapping = load_mapping()
    base_url = mapping.get('google_drive_base_url', '')

    if base_url:
        filename = os.path.basename(path)
        return f"{base_url}/{filename}"

    # Check if there's a specific mapping for this file
    for file_entry in mapping.get('files', []):
        if file_entry.get('local_path') == path or file_entry.get('filename') == os.path.basename(path):
            if file_entry.get('drive_link'):
                return file_entry['drive_link']

    return f"PENDING_UPLOAD:{os.path.basename(path)}"


def parse_filename(filename):
    """
    Parse a mailer filename into components.
    Expected format: COUNTY STATE ACREAGE-RANGE ACRES MON YYYY Priced Direct Mail.xlsx
    Example: SAMPSON NC 10-80 ACRES MAR 2026 Priced Direct Mail.xlsx

    Returns dict with: county, state, acres_range, month, year, date_sent
    """
    match = FILENAME_PATTERN.match(filename)
    if not match:
        return None

    county_raw = match.group(1).strip()
    state = match.group(2)
    acres_range = match.group(3)
    month_abbr = match.group(4)
    year = match.group(5)

    # Parse date_sent from month/year
    try:
        month_num = datetime.strptime(month_abbr, '%b').month
    except ValueError:
        # Try uppercase mapping
        month_map = {
            'JAN': 1, 'FEB': 2, 'MAR': 3, 'APR': 4, 'MAY': 5, 'JUN': 6,
            'JUL': 7, 'AUG': 8, 'SEP': 9, 'OCT': 10, 'NOV': 11, 'DEC': 12
        }
        month_num = month_map.get(month_abbr.upper(), 1)

    date_sent = datetime(int(year), month_num, 1).strftime('%Y-%m-%d')

    # Title case the county
    county = county_raw.title()

    return {
        'county': county,
        'state': state,
        'acres_range': acres_range,
        'month': month_abbr,
        'year': year,
        'date_sent': date_sent,
        'filename': filename,
    }


def analyze_spreadsheet(local_path):
    """
    Analyze a mailer spreadsheet to extract key metrics.
    Returns dict with: row_count, ref_id_min, ref_id_max, acres_range, county, state
    """
    try:
        import pandas as pd
    except ImportError:
        print("Error: pandas required for spreadsheet analysis")
        return None

    if not os.path.exists(local_path):
        print(f"Warning: File not found: {local_path}")
        return None

    try:
        df = pd.read_excel(local_path, engine='openpyxl')
    except Exception as e:
        print(f"Error reading {local_path}: {e}")
        return None

    result = {
        'row_count': len(df),
        'ref_id_min': None,
        'ref_id_max': None,
        'acres_range': None,
        'county': None,
        'state': None,
    }

    # Extract External Ref IDs
    ref_col = None
    for col in df.columns:
        if 'ref' in col.lower() and 'id' in col.lower():
            ref_col = col
            break
        if 'external' in col.lower():
            ref_col = col
            break

    if ref_col and len(df) > 0:
        refs = df[ref_col].dropna().astype(str).tolist()
        if refs:
            result['ref_id_min'] = refs[0]
            result['ref_id_max'] = refs[-1]

    # Extract acreage range
    acre_col = None
    for col in df.columns:
        if col.lower() in ['acreage', 'lot acres', 'acres']:
            acre_col = col
            break

    if acre_col and len(df) > 0:
        acres = pd.to_numeric(df[acre_col], errors='coerce').dropna()
        if len(acres) > 0:
            result['acres_range'] = f"{int(acres.min())}-{int(acres.max())}"

    # Extract county/state
    for col in df.columns:
        if 'county' in col.lower():
            vals = df[col].dropna().unique()
            if len(vals) > 0:
                result['county'] = str(vals[0]).strip().title()
            break

    for col in df.columns:
        if 'state' in col.lower():
            vals = df[col].dropna().unique()
            if len(vals) > 0:
                result['state'] = str(vals[0]).strip().upper()
            break

    return result


def check_duplicate(county, state, acres, date_sent):
    """
    Check if a mailer record already exists in Airtable.
    Returns True if duplicate found, False otherwise.
    """
    try:
        # Use subprocess to call airtable MCP for duplicate check
        cmd = [
            'python3', '-c',
            f"""
import os, json
try:
    from pyairtable import Api
    api = Api(os.environ.get('AIRTABLE_API_KEY', ''))
    table = api.table('{AIRTABLE_BASE_ID}', '{AIRTABLE_MAILERS_TABLE_ID}')
    formula = "AND({{County}}='{county}', {{State}}='{state}', {{Acres}}='{acres}')"
    records = table.all(formula=formula)
    print(json.dumps({{'duplicate': len(records) > 0, 'count': len(records)}}))
except Exception as e:
    print(json.dumps({{'duplicate': False, 'error': str(e)}}))
"""
        ]
        result = subprocess.run(cmd, capture_output=True, text=True, timeout=30)
        if result.stdout.strip():
            data = json.loads(result.stdout.strip())
            return data.get('duplicate', False)
    except Exception as e:
        print(f"    Duplicate check failed: {e}")

    return False


def create_airtable_record(fields):
    """
    Create an Airtable record via subprocess.
    Returns record_id on success, None on failure.
    """
    fields_json = json.dumps(fields)
    try:
        cmd = [
            'python3', '-c',
            f"""
import os, json
try:
    from pyairtable import Api
    api = Api(os.environ.get('AIRTABLE_API_KEY', ''))
    table = api.table('{AIRTABLE_BASE_ID}', '{AIRTABLE_MAILERS_TABLE_ID}')
    record = table.create({json.dumps(fields)})
    print(json.dumps({{'success': True, 'record_id': record['id']}}))
except Exception as e:
    print(json.dumps({{'success': False, 'error': str(e)}}))
"""
        ]
        result = subprocess.run(cmd, capture_output=True, text=True, timeout=30)
        if result.stdout.strip():
            data = json.loads(result.stdout.strip())
            if data.get('success'):
                return data.get('record_id')
            else:
                print(f"    API error: {data.get('error')}")
    except Exception as e:
        print(f"    Create record failed: {e}")

    return None


def build_airtable_fields(parsed, analysis, drive_link):
    """
    Build Airtable field mapping from parsed filename and analysis.
    Field mappings:
      Date Sent, Drive Mailer Link, Land Type ["Recreational"],
      County (title case), State, Acres, Reference # range,
      Mailers Quantity, Mailer Price ($0.59), Postage Total
    """
    fields = {}

    # Date Sent
    if parsed.get('date_sent'):
        fields['Date Sent'] = parsed['date_sent']

    # Drive Mailer Link
    fields['Drive Mailer Link'] = drive_link

    # Land Type
    fields['Land Type'] = ['Recreational']

    # County (title case)
    if parsed.get('county'):
        fields['County'] = parsed['county'].title()

    # State
    if parsed.get('state'):
        fields['State'] = parsed['state']

    # Acres
    if parsed.get('acres_range'):
        fields['Acres'] = parsed['acres_range']

    # Reference # range
    if analysis and analysis.get('ref_id_min') and analysis.get('ref_id_max'):
        fields['Reference #'] = f"{analysis['ref_id_min']} - {analysis['ref_id_max']}"

    # Mailers Quantity
    quantity = analysis['row_count'] if analysis else 0
    fields['Mailers Quantity'] = quantity

    # Mailer Price
    fields['Mailer Price'] = MAILER_PRICE

    # Postage Total
    fields['Postage Total'] = round(quantity * MAILER_PRICE, 2)

    return fields


def process_file(filepath, dry_run=False):
    """Process a single mailer file for import."""
    filename = os.path.basename(filepath)
    print(f"\n  Processing: {filename}")

    # Parse filename
    parsed = parse_filename(filename)
    if not parsed:
        print(f"    SKIP: Filename does not match expected pattern")
        return None, f"Filename pattern mismatch: {filename}"

    print(f"    Parsed: {parsed['county']} {parsed['state']} {parsed['acres_range']} acres ({parsed['date_sent']})")

    # Check for duplicate
    is_dupe = check_duplicate(parsed['county'], parsed['state'], parsed['acres_range'], parsed['date_sent'])
    if is_dupe:
        print(f"    SKIP: Duplicate record exists")
        return None, f"Duplicate: {parsed['county']} {parsed['state']}"

    # Analyze spreadsheet
    analysis = analyze_spreadsheet(filepath)
    if analysis:
        print(f"    Analysis: {analysis['row_count']} rows, refs {analysis.get('ref_id_min', 'N/A')}-{analysis.get('ref_id_max', 'N/A')}")

    # Get drive link
    drive_link = get_gdrive_link(filepath)
    print(f"    Drive link: {drive_link}")

    # Build fields
    fields = build_airtable_fields(parsed, analysis, drive_link)
    print(f"    Fields: {json.dumps(fields, indent=6)}")

    if dry_run:
        print(f"    DRY RUN: Would create record")
        return {'dry_run': True, 'fields': fields}, None

    # Create record
    record_id = create_airtable_record(fields)
    if record_id:
        print(f"    SUCCESS: Created record {record_id}")
        return {'record_id': record_id, 'fields': fields}, None
    else:
        return None, f"API create failed for {filename}"


def run_import(dry_run=False, phase='all'):
    """
    Run the bulk import workflow.
    Phased rollout: 1→5→10→all
    """
    mapping = load_mapping()
    source_dir = mapping.get('source_directory', '')
    files = mapping.get('files', [])

    # If no files in mapping, try to scan source directory
    if not files and source_dir and os.path.isdir(source_dir):
        for f in sorted(os.listdir(source_dir)):
            if f.endswith('.xlsx') and 'Priced Direct Mail' in f:
                files.append({
                    'filename': f,
                    'local_path': os.path.join(source_dir, f),
                })

    if not files:
        print("No files found to import. Check spreadsheet_mapping.json")
        return

    # Apply phase limit
    phase_limits = {'1': 1, '5': 5, '10': 10, 'all': len(files)}
    limit = phase_limits.get(str(phase), len(files))
    files_to_process = files[:limit]

    print(f"\n{'='*70}")
    print(f"BH LAND GROUP — BULK IMPORT")
    print(f"{'='*70}")
    print(f"Phase: {phase} (processing {len(files_to_process)}/{len(files)} files)")
    print(f"Dry run: {dry_run}")
    print()

    created_records = []
    failed_records = []

    for file_entry in files_to_process:
        filepath = file_entry.get('local_path', '')
        if not filepath:
            filepath = os.path.join(source_dir, file_entry.get('filename', ''))

        result, error = process_file(filepath, dry_run=dry_run)

        if result:
            created_records.append({
                'filename': os.path.basename(filepath),
                'filepath': filepath,
                **result,
            })
        if error:
            failed_records.append({
                'filename': os.path.basename(filepath),
                'filepath': filepath,
                'error': error,
            })

        # Delay between API calls
        if not dry_run:
            time.sleep(API_DELAY)

    # Save results
    with open(CREATED_RECORDS_FILE, 'w') as f:
        json.dump(created_records, f, indent=2, default=str)
    print(f"\nCreated records saved: {CREATED_RECORDS_FILE}")

    with open(FAILED_RECORDS_FILE, 'w') as f:
        json.dump(failed_records, f, indent=2, default=str)
    print(f"Failed records saved: {FAILED_RECORDS_FILE}")

    # Summary
    print(f"\n{'='*70}")
    print(f"IMPORT SUMMARY")
    print(f"{'='*70}")
    print(f"  Total files: {len(files_to_process)}")
    print(f"  Created: {len(created_records)}")
    print(f"  Failed: {len(failed_records)}")
    if failed_records:
        print(f"\n  Failed files:")
        for fr in failed_records:
            print(f"    - {fr['filename']}: {fr['error']}")
    print(f"{'='*70}\n")


# ──────────────────────────────────────────────────────────────────────────────
# MAIN
# ──────────────────────────────────────────────────────────────────────────────

def main():
    dry_run = '--dry-run' in sys.argv
    phase = 'all'

    if '--phase' in sys.argv:
        idx = sys.argv.index('--phase')
        if idx + 1 < len(sys.argv):
            phase = sys.argv[idx + 1]

    run_import(dry_run=dry_run, phase=phase)


if __name__ == '__main__':
    main()
