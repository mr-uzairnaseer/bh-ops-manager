#!/usr/bin/env python3
"""
Mailer Status Updater: Automatically update campaign status based on rules.
Connects to Airtable Mailers table and applies status priority logic.

Status Priority:
  1) No Date Sent → "Awaiting Approval"
  2) Leads >= 1 → "Responses Received"
  3) 45+ days no leads → "No Response"
  4) 30+ days → "Campaign Complete"
  5) 0+ days → "Mail Sent"

Usage: python3 status_updater.py [--dry-run]
"""

import os
import sys
import json
from datetime import datetime, timedelta

# ──────────────────────────────────────────────────────────────────────────────
# CONSTANTS
# ──────────────────────────────────────────────────────────────────────────────

AIRTABLE_BASE_ID = "appWIQ3Ulr221EqkB"
AIRTABLE_TABLE_ID = "tbl120HR6CE4yiPi9"

STATUS_AWAITING_APPROVAL = "Awaiting Approval"
STATUS_RESPONSES_RECEIVED = "Responses Received"
STATUS_NO_RESPONSE = "No Response"
STATUS_CAMPAIGN_COMPLETE = "Campaign Complete"
STATUS_MAIL_SENT = "Mail Sent"


# ──────────────────────────────────────────────────────────────────────────────
# AIRTABLE API FUNCTIONS
# ──────────────────────────────────────────────────────────────────────────────

def get_api():
    """Get pyairtable Api instance."""
    api_key = os.environ.get('AIRTABLE_API_KEY') or os.environ.get('AIRTABLE_PAT')
    if not api_key:
        print("Error: AIRTABLE_API_KEY or AIRTABLE_PAT environment variable not set.")
        sys.exit(1)
    try:
        from pyairtable import Api
        return Api(api_key)
    except ImportError:
        return None


def get_table():
    """Get pyairtable Table instance."""
    api = get_api()
    if api:
        return api.table(AIRTABLE_BASE_ID, AIRTABLE_TABLE_ID)
    return None


def get_all_records():
    """
    Fetch all records from the Mailers table.
    Returns list of dicts with 'id' and 'fields' keys.
    Falls back to requests if pyairtable not available.
    """
    # Try pyairtable first
    table = get_table()
    if table:
        try:
            records = table.all()
            return records
        except Exception as e:
            print(f"Error fetching records via pyairtable: {e}")
            return []

    # Fallback to requests
    import requests
    api_key = os.environ.get('AIRTABLE_API_KEY') or os.environ.get('AIRTABLE_PAT')
    if not api_key:
        print("Error: No API key found.")
        return []

    url = f"https://api.airtable.com/v0/{AIRTABLE_BASE_ID}/{AIRTABLE_TABLE_ID}"
    headers = {
        'Authorization': f'Bearer {api_key}',
        'Content-Type': 'application/json',
    }

    all_records = []
    offset = None

    while True:
        params = {}
        if offset:
            params['offset'] = offset

        response = requests.get(url, headers=headers, params=params)
        if response.status_code != 200:
            print(f"Error: API returned {response.status_code}: {response.text}")
            break

        data = response.json()
        all_records.extend(data.get('records', []))

        offset = data.get('offset')
        if not offset:
            break

    return all_records


def update_record_status(record_id, status, county=None, state=None):
    """
    Update the Status field of a specific record.
    Returns True on success, False on failure.
    """
    # Try pyairtable
    table = get_table()
    if table:
        try:
            fields = {'Status': status}
            table.update(record_id, fields)
            return True
        except Exception as e:
            print(f"Error updating {record_id}: {e}")
            return False

    # Fallback to requests
    import requests
    api_key = os.environ.get('AIRTABLE_API_KEY') or os.environ.get('AIRTABLE_PAT')
    url = f"https://api.airtable.com/v0/{AIRTABLE_BASE_ID}/{AIRTABLE_TABLE_ID}/{record_id}"
    headers = {
        'Authorization': f'Bearer {api_key}',
        'Content-Type': 'application/json',
    }
    payload = {'fields': {'Status': status}}

    response = requests.patch(url, headers=headers, json=payload)
    if response.status_code == 200:
        return True
    else:
        print(f"Error updating {record_id}: {response.status_code} {response.text}")
        return False


# ──────────────────────────────────────────────────────────────────────────────
# STATUS DETERMINATION LOGIC
# ──────────────────────────────────────────────────────────────────────────────

def determine_status(record, today):
    """
    Determine the correct status for a record based on priority rules.

    Priority (highest first):
      1) No Date Sent → "Awaiting Approval"
      2) Leads >= 1 → "Responses Received"
      3) 45+ days since Date Sent, no leads → "No Response"
      4) 30+ days since Date Sent → "Campaign Complete"
      5) 0+ days since Date Sent → "Mail Sent"

    Args:
        record: dict with 'id' and 'fields' keys
        today: datetime.date object for current date

    Returns:
        str: the determined status
    """
    fields = record.get('fields', {})

    # Priority 1: No Date Sent → "Awaiting Approval"
    date_sent_raw = fields.get('Date Sent')
    if not date_sent_raw or str(date_sent_raw).strip() == '':
        return STATUS_AWAITING_APPROVAL

    # Parse Date Sent
    try:
        if isinstance(date_sent_raw, str):
            # Try multiple date formats
            for fmt in ['%Y-%m-%d', '%m/%d/%Y', '%m-%d-%Y', '%Y-%m-%dT%H:%M:%S.%fZ']:
                try:
                    date_sent = datetime.strptime(date_sent_raw.split('T')[0], fmt.split('T')[0]).date()
                    break
                except ValueError:
                    continue
            else:
                # If no format works, treat as awaiting
                return STATUS_AWAITING_APPROVAL
        else:
            date_sent = date_sent_raw
    except Exception:
        return STATUS_AWAITING_APPROVAL

    # Calculate days since mailing
    days_elapsed = (today - date_sent).days
    if days_elapsed < 0:
        # Future date — treat as awaiting
        return STATUS_AWAITING_APPROVAL

    # Get leads count
    leads = fields.get('Leads', 0)
    if isinstance(leads, list):
        leads_count = len(leads)
    elif isinstance(leads, (int, float)):
        leads_count = int(leads)
    else:
        try:
            leads_count = int(leads) if leads else 0
        except (ValueError, TypeError):
            leads_count = 0

    # Priority 2: Leads >= 1 → "Responses Received"
    if leads_count >= 1:
        return STATUS_RESPONSES_RECEIVED

    # Priority 3: 45+ days, no leads → "No Response"
    if days_elapsed >= 45 and leads_count == 0:
        return STATUS_NO_RESPONSE

    # Priority 4: 30+ days → "Campaign Complete"
    if days_elapsed >= 30:
        return STATUS_CAMPAIGN_COMPLETE

    # Priority 5: 0+ days → "Mail Sent"
    return STATUS_MAIL_SENT


# ──────────────────────────────────────────────────────────────────────────────
# MAIN
# ──────────────────────────────────────────────────────────────────────────────

def run_status_update(dry_run=False):
    """Run the status update workflow."""
    today = datetime.now().date()

    print(f"\n{'='*70}")
    print("BH LAND GROUP — MAILER STATUS UPDATER")
    print(f"{'='*70}")
    print(f"Date: {today}")
    print(f"Dry run: {dry_run}")
    print()

    # Fetch all records
    print("Fetching records from Airtable...")
    records = get_all_records()
    print(f"Found {len(records)} records.\n")

    if not records:
        print("No records to process.")
        return

    updates = []
    no_change = []
    errors = []

    for record in records:
        record_id = record.get('id', '')
        fields = record.get('fields', {})
        current_status = fields.get('Status', '')
        county = fields.get('County', 'Unknown')
        state = fields.get('State', 'XX')

        # Determine correct status
        new_status = determine_status(record, today)

        if new_status != current_status:
            updates.append({
                'record_id': record_id,
                'county': county,
                'state': state,
                'old_status': current_status,
                'new_status': new_status,
            })

            if not dry_run:
                success = update_record_status(record_id, new_status, county, state)
                if not success:
                    errors.append(record_id)

            print(f"  {county} {state}: '{current_status}' → '{new_status}' {'[DRY RUN]' if dry_run else ''}")
        else:
            no_change.append(record_id)

    # Summary
    print(f"\n{'='*70}")
    print("STATUS UPDATE SUMMARY")
    print(f"{'='*70}")
    print(f"  Total records: {len(records)}")
    print(f"  Updated: {len(updates)}")
    print(f"  No change: {len(no_change)}")
    print(f"  Errors: {len(errors)}")

    if updates:
        # Group by status
        status_counts = {}
        for u in updates:
            s = u['new_status']
            status_counts[s] = status_counts.get(s, 0) + 1
        print(f"\n  Status distribution of updates:")
        for status, count in sorted(status_counts.items()):
            print(f"    {status}: {count}")

    if errors:
        print(f"\n  Failed record IDs:")
        for e in errors:
            print(f"    {e}")

    print(f"{'='*70}\n")


def main():
    dry_run = '--dry-run' in sys.argv
    run_status_update(dry_run=dry_run)


if __name__ == '__main__':
    main()
