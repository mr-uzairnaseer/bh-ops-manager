#!/usr/bin/env python3
"""
Airtable Client: Centralized API client for all BH Land Group Airtable operations.
Provides typed field ID constants and CRUD functions for all 3 tables:
  - Leads (tbl5sZfHj1aDEHuVD)
  - ON-MARKET Prospects (tblG6Wv1MO7zN8x86)
  - Mailers (tbl120HR6CE4yiPi9)

Uses pyairtable if available, falls back to requests with AIRTABLE_API_KEY from env.
"""

import os
import json
from typing import Optional, Dict, List, Any, Union

# ──────────────────────────────────────────────────────────────────────────────
# BASE & TABLE IDS
# ──────────────────────────────────────────────────────────────────────────────

BASE_ID = "appWIQ3Ulr221EqkB"

LEADS_TABLE = "tbl5sZfHj1aDEHuVD"
PROSPECTS_TABLE = "tblG6Wv1MO7zN8x86"
MAILERS_TABLE = "tbl120HR6CE4yiPi9"


# ──────────────────────────────────────────────────────────────────────────────
# ON-MARKET PROSPECTS FIELD IDS
# ──────────────────────────────────────────────────────────────────────────────

# Core identification
PROSPECTS_FLD_PROSPECT = "flddt1GTTQjA9lZaU"
PROSPECTS_FLD_FIT_SCORE = "fldMDbO23mqH6V96V"
PROSPECTS_FLD_MARKET = "fldT6GPGUsQL9pvMp"
PROSPECTS_FLD_STATE = "fldHgVNnUyMgrIGEM"
PROSPECTS_FLD_COUNTY = "fldhHCBrcaQhXyvpO"

# Pricing
PROSPECTS_FLD_ASKING_PRICE = "fldQZq2bmBWZKJ2Qe"
PROSPECTS_FLD_ACREAGE = "fldxzs8fYN99g72ly"
PROSPECTS_FLD_ASKING_DOLLAR_PER_ACRE = "fldCfVNnYt2TmvcIL"

# Listing info
PROSPECTS_FLD_LISTING_TITLE = "fld6Wd1HHSKEl4K4O"
PROSPECTS_FLD_LISTING_URL = "fldd6amHBgt0Eoenx"
PROSPECTS_FLD_SOURCE_SITE = "fldc8B0DZjUCqJTXv"
PROSPECTS_FLD_STATUS = "fld2KGk0vl0kEdtqn"

# Location & physical
PROSPECTS_FLD_ADDRESS_LOCATION = "fldxFkwWNyBDkF6Tq"
PROSPECTS_FLD_ROAD_TYPE_ACCESS = "fldMNPrB1HODAMcfL"
PROSPECTS_FLD_ROAD_FRONTAGE = "flduX2ei1WyNkaWLm"
PROSPECTS_FLD_UTILITIES = "fldgPkxwiU4lQzGBN"
PROSPECTS_FLD_TERRAIN = "fld3tS43RpAWhEuTR"
PROSPECTS_FLD_WETLANDS_FLOODPLAIN = "fld52drAMptEoHNvL"

# Analysis
PROSPECTS_FLD_SUBDIVIDE_THESIS = "fld98Wner09Gx18cK"
PROSPECTS_FLD_WHY_IT_FITS = "fldevzz64CcPypE3N"
PROSPECTS_FLD_RED_FLAGS = "fldSrQM51QsmdCuzS"
PROSPECTS_FLD_NEXT_STEP = "fldPx0fOxuSAnLe5w"
PROSPECTS_FLD_PARCEL_IDS = "fldDvwgFZoyjfEYfT"

# Contact
PROSPECTS_FLD_AGENT_BROKER = "fldkmW65jtvHHhLCc"

# Notes
PROSPECTS_FLD_NOTES = "fldUYW3YTAZZU1dGv"
PROSPECTS_FLD_STAGE = "fldCnuIvRMbmw7wTU"
PROSPECTS_FLD_AARON_NOTES = "fldjvz9DJuoVPyxvT"

# Scrub & classification
PROSPECTS_FLD_SCRUB_ROUND = "fldlZQThgFCCUDPdR"
PROSPECTS_FLD_ACREAGE_BAND = "fldsbGF6VK5djVM0z"
PROSPECTS_FLD_REGIONAL_ZONE = "fldhuON1hUbiCwooN"
PROSPECTS_FLD_SUBDIVIDE_TYPE = "fldRaOYF4Ia6xa6RC"

# SOA (Subdivision Opportunity Analysis)
PROSPECTS_FLD_SOA_BENCHMARK_PPA = "fldEmyiWdVBIk0Sje"
PROSPECTS_FLD_SOA_SPREAD_DOLLAR = "fld50zsi2SxMVqQWS"
PROSPECTS_FLD_SOA_SPREAD_PCT = "fldtjKE7zs088JMru"
PROSPECTS_FLD_SOA_BUY_SIGNAL = "fld0dyVLRKiQ31YdN"

# Metadata
PROSPECTS_FLD_DATE_FOUND = "fldMBHlcJCpdSaHcg"
PROSPECTS_FLD_COUNTY_RATING = "fld6YpQtfZ1h9H3q0"
PROSPECTS_FLD_MARGIN_RATIO = "fldHOIaN0c0PjLxcY"
PROSPECTS_FLD_EST_LOTS = "fldZQdI3sbyiGw2ex"
PROSPECTS_FLD_UNDERVALUED_REASONS = "fldmz7mBdBhzKcLRH"
PROSPECTS_FLD_ALERT = "fldw5pjB83QA161Dw"
PROSPECTS_FLD_UNDERVALUED_LISTING_POTENTIAL = "fld8iNoL0BBrhGS4O"
PROSPECTS_FLD_DATE_LISTED = "fldFt1p20EY1vgw5a"
PROSPECTS_FLD_AGENT_NAME = "fldHF7XOz0FPm3Xvt"
PROSPECTS_FLD_AGENT_PHONE = "fldgJ8KEX7mHJOHKo"
PROSPECTS_FLD_CAN_WE_SUBDIVIDE = "fldI2ajLguqVuUxcv"


# ──────────────────────────────────────────────────────────────────────────────
# LEADS TABLE FIELD IDS (common fields)
# ──────────────────────────────────────────────────────────────────────────────

LEADS_FLD_NAME = "fldLeadName"
LEADS_FLD_PHONE = "fldLeadPhone"
LEADS_FLD_EMAIL = "fldLeadEmail"
LEADS_FLD_COUNTY = "fldLeadCounty"
LEADS_FLD_STATE = "fldLeadState"
LEADS_FLD_ACREAGE = "fldLeadAcreage"
LEADS_FLD_APN = "fldLeadAPN"
LEADS_FLD_STATUS = "fldLeadStatus"
LEADS_FLD_SOURCE = "fldLeadSource"
LEADS_FLD_REF_ID = "fldLeadRefID"
LEADS_FLD_NOTES = "fldLeadNotes"
LEADS_FLD_DATE_RECEIVED = "fldLeadDateReceived"
LEADS_FLD_MAILER_LINK = "fldLeadMailerLink"


# ──────────────────────────────────────────────────────────────────────────────
# MAILERS TABLE FIELD IDS (common fields)
# ──────────────────────────────────────────────────────────────────────────────

MAILERS_FLD_DATE_SENT = "fldMailerDateSent"
MAILERS_FLD_COUNTY = "fldMailerCounty"
MAILERS_FLD_STATE = "fldMailerState"
MAILERS_FLD_ACRES = "fldMailerAcres"
MAILERS_FLD_STATUS = "fldMailerStatus"
MAILERS_FLD_DRIVE_LINK = "fldMailerDriveLink"
MAILERS_FLD_LAND_TYPE = "fldMailerLandType"
MAILERS_FLD_REFERENCE = "fldMailerReference"
MAILERS_FLD_QUANTITY = "fldMailerQuantity"
MAILERS_FLD_PRICE = "fldMailerPrice"
MAILERS_FLD_POSTAGE_TOTAL = "fldMailerPostageTotal"
MAILERS_FLD_LEADS = "fldMailerLeads"


# ──────────────────────────────────────────────────────────────────────────────
# CLIENT CLASS
# ──────────────────────────────────────────────────────────────────────────────

class AirtableClient:
    """
    Airtable API client with support for all 3 BH Land Group tables.
    Tries pyairtable first, falls back to requests.
    """

    def __init__(self, api_key: Optional[str] = None):
        self.api_key = api_key or os.environ.get('AIRTABLE_API_KEY') or os.environ.get('AIRTABLE_PAT')
        if not self.api_key:
            raise ValueError(
                "Airtable API key required. Set AIRTABLE_API_KEY or AIRTABLE_PAT environment variable."
            )

        self._pyairtable_api = None
        self._use_pyairtable = False

        try:
            from pyairtable import Api
            self._pyairtable_api = Api(self.api_key)
            self._use_pyairtable = True
        except ImportError:
            pass

    def _get_table(self, table_id: str):
        """Get a pyairtable Table object."""
        if self._pyairtable_api:
            return self._pyairtable_api.table(BASE_ID, table_id)
        return None

    def _api_url(self, table_id: str, record_id: Optional[str] = None) -> str:
        """Build Airtable REST API URL."""
        url = f"https://api.airtable.com/v0/{BASE_ID}/{table_id}"
        if record_id:
            url += f"/{record_id}"
        return url

    def _headers(self) -> Dict[str, str]:
        """Build request headers."""
        return {
            'Authorization': f'Bearer {self.api_key}',
            'Content-Type': 'application/json',
        }

    # ──────────────────────────────────────────────────────────────────────────
    # CRUD OPERATIONS
    # ──────────────────────────────────────────────────────────────────────────

    def get_record(self, table_id: str, record_id: str) -> Optional[Dict]:
        """
        Fetch a single record by ID.

        Args:
            table_id: Airtable table ID (use LEADS_TABLE, PROSPECTS_TABLE, or MAILERS_TABLE)
            record_id: Record ID (starts with 'rec')

        Returns:
            Record dict with 'id' and 'fields', or None on error.
        """
        if self._use_pyairtable:
            try:
                table = self._get_table(table_id)
                return table.get(record_id)
            except Exception as e:
                print(f"Error fetching record {record_id}: {e}")
                return None

        import requests
        url = self._api_url(table_id, record_id)
        response = requests.get(url, headers=self._headers())
        if response.status_code == 200:
            return response.json()
        print(f"Error fetching record {record_id}: {response.status_code} {response.text}")
        return None

    def update_record(self, table_id: str, record_id: str, fields: Dict[str, Any]) -> bool:
        """
        Update fields on an existing record.

        Args:
            table_id: Airtable table ID
            record_id: Record ID to update
            fields: Dict of field names/IDs to values

        Returns:
            True on success, False on failure.
        """
        if self._use_pyairtable:
            try:
                table = self._get_table(table_id)
                table.update(record_id, fields)
                return True
            except Exception as e:
                print(f"Error updating record {record_id}: {e}")
                return False

        import requests
        url = self._api_url(table_id, record_id)
        payload = {'fields': fields}
        response = requests.patch(url, headers=self._headers(), json=payload)
        if response.status_code == 200:
            return True
        print(f"Error updating record {record_id}: {response.status_code} {response.text}")
        return False

    def create_record(self, table_id: str, fields: Dict[str, Any]) -> Optional[str]:
        """
        Create a new record.

        Args:
            table_id: Airtable table ID
            fields: Dict of field names/IDs to values

        Returns:
            Record ID on success, None on failure.
        """
        if self._use_pyairtable:
            try:
                table = self._get_table(table_id)
                record = table.create(fields)
                return record['id']
            except Exception as e:
                print(f"Error creating record: {e}")
                return None

        import requests
        url = self._api_url(table_id)
        payload = {'fields': fields}
        response = requests.post(url, headers=self._headers(), json=payload)
        if response.status_code == 200:
            return response.json().get('id')
        print(f"Error creating record: {response.status_code} {response.text}")
        return None

    def check_duplicate(
        self, table_id: str, field_name: str, value: str,
        additional_filters: Optional[Dict[str, str]] = None
    ) -> bool:
        """
        Check if a record with the given field value already exists.

        Args:
            table_id: Airtable table ID
            field_name: Field name to check
            value: Value to search for
            additional_filters: Optional dict of additional field=value filters

        Returns:
            True if duplicate exists, False otherwise.
        """
        formula_parts = [f"{{{field_name}}}='{value}'"]
        if additional_filters:
            for k, v in additional_filters.items():
                formula_parts.append(f"{{{k}}}='{v}'")

        if len(formula_parts) > 1:
            formula = "AND(" + ", ".join(formula_parts) + ")"
        else:
            formula = formula_parts[0]

        if self._use_pyairtable:
            try:
                table = self._get_table(table_id)
                records = table.all(formula=formula)
                return len(records) > 0
            except Exception as e:
                print(f"Error checking duplicate: {e}")
                return False

        import requests
        url = self._api_url(table_id)
        params = {'filterByFormula': formula, 'maxRecords': 1}
        response = requests.get(url, headers=self._headers(), params=params)
        if response.status_code == 200:
            records = response.json().get('records', [])
            return len(records) > 0
        print(f"Error checking duplicate: {response.status_code} {response.text}")
        return False

    def list_records(
        self, table_id: str,
        formula: Optional[str] = None,
        fields: Optional[List[str]] = None,
        max_records: Optional[int] = None,
        sort: Optional[List[Dict[str, str]]] = None
    ) -> List[Dict]:
        """
        List records from a table with optional filtering and sorting.

        Args:
            table_id: Airtable table ID
            formula: Optional Airtable formula string
            fields: Optional list of field names to return
            max_records: Optional maximum number of records
            sort: Optional list of sort dicts, e.g. [{"field": "Name", "direction": "asc"}]

        Returns:
            List of record dicts with 'id' and 'fields'.
        """
        if self._use_pyairtable:
            try:
                table = self._get_table(table_id)
                kwargs = {}
                if formula:
                    kwargs['formula'] = formula
                if fields:
                    kwargs['fields'] = fields
                if max_records:
                    kwargs['max_records'] = max_records
                if sort:
                    sort_list = []
                    for s in sort:
                        sort_list.append(s.get('field', ''))
                    kwargs['sort'] = sort_list
                return table.all(**kwargs)
            except Exception as e:
                print(f"Error listing records: {e}")
                return []

        import requests
        all_records = []
        offset = None

        while True:
            params = {}
            if formula:
                params['filterByFormula'] = formula
            if fields:
                for i, f in enumerate(fields):
                    params[f'fields[{i}]'] = f
            if max_records:
                params['maxRecords'] = max_records
            if sort:
                for i, s in enumerate(sort):
                    params[f'sort[{i}][field]'] = s.get('field', '')
                    params[f'sort[{i}][direction]'] = s.get('direction', 'asc')
            if offset:
                params['offset'] = offset

            response = requests.get(
                self._api_url(table_id),
                headers=self._headers(),
                params=params
            )

            if response.status_code != 200:
                print(f"Error listing records: {response.status_code} {response.text}")
                break

            data = response.json()
            all_records.extend(data.get('records', []))

            offset = data.get('offset')
            if not offset:
                break

            if max_records and len(all_records) >= max_records:
                break

        return all_records[:max_records] if max_records else all_records

    # ──────────────────────────────────────────────────────────────────────────
    # CONVENIENCE METHODS
    # ──────────────────────────────────────────────────────────────────────────

    def get_lead(self, record_id: str) -> Optional[Dict]:
        """Get a lead record by ID."""
        return self.get_record(LEADS_TABLE, record_id)

    def get_prospect(self, record_id: str) -> Optional[Dict]:
        """Get a prospect record by ID."""
        return self.get_record(PROSPECTS_TABLE, record_id)

    def get_mailer(self, record_id: str) -> Optional[Dict]:
        """Get a mailer record by ID."""
        return self.get_record(MAILERS_TABLE, record_id)

    def update_prospect_stage(self, record_id: str, stage: str) -> bool:
        """Update a prospect's Stage field."""
        return self.update_record(PROSPECTS_TABLE, record_id, {'Stage': stage})

    def update_prospect_notes(self, record_id: str, notes: str) -> bool:
        """Update a prospect's Notes field."""
        return self.update_record(PROSPECTS_TABLE, record_id, {'Notes': notes})

    def create_lead(self, fields: Dict[str, Any]) -> Optional[str]:
        """Create a new lead record."""
        return self.create_record(LEADS_TABLE, fields)

    def create_prospect(self, fields: Dict[str, Any]) -> Optional[str]:
        """Create a new prospect record."""
        return self.create_record(PROSPECTS_TABLE, fields)

    def create_mailer(self, fields: Dict[str, Any]) -> Optional[str]:
        """Create a new mailer record."""
        return self.create_record(MAILERS_TABLE, fields)

    def list_prospects_by_county(self, county: str, state: str) -> List[Dict]:
        """List all prospects in a given county/state."""
        formula = f"AND({{County}}='{county}', {{State}}='{state}')"
        return self.list_records(PROSPECTS_TABLE, formula=formula)

    def list_active_mailers(self) -> List[Dict]:
        """List all mailers with Status = 'Mail Sent'."""
        formula = "{Status}='Mail Sent'"
        return self.list_records(MAILERS_TABLE, formula=formula)

    def check_mailer_duplicate(self, county: str, state: str, acres: str) -> bool:
        """Check if a mailer already exists for this county/state/acres combo."""
        return self.check_duplicate(
            MAILERS_TABLE, 'County', county,
            additional_filters={'State': state, 'Acres': acres}
        )


# ──────────────────────────────────────────────────────────────────────────────
# MODULE-LEVEL CONVENIENCE
# ──────────────────────────────────────────────────────────────────────────────

def get_client() -> AirtableClient:
    """Get a configured AirtableClient instance."""
    return AirtableClient()


# Allow direct testing
if __name__ == '__main__':
    client = get_client()
    print("AirtableClient initialized successfully.")
    print(f"  Base: {BASE_ID}")
    print(f"  Using pyairtable: {client._use_pyairtable}")
    print(f"  Tables: Leads={LEADS_TABLE}, Prospects={PROSPECTS_TABLE}, Mailers={MAILERS_TABLE}")
