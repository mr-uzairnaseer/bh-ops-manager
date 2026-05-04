"""
BH Land Group — Airtable Push Agent
Formats and pushes lead data to Airtable ON-MARKET Prospects table.
"""
import json
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).parent.parent
sys.path.insert(0, str(PROJECT_ROOT))

from orchestrator.model_client import call_llm
from tools.airtable_client import (
    AirtableClient,
    PROSPECTS_TABLE,
    PROSPECTS_FLD_PROSPECT,
    PROSPECTS_FLD_FIT_SCORE,
    PROSPECTS_FLD_MARKET,
    PROSPECTS_FLD_STATE,
    PROSPECTS_FLD_COUNTY,
    PROSPECTS_FLD_ASKING_PRICE,
    PROSPECTS_FLD_ACREAGE,
    PROSPECTS_FLD_ASKING_DOLLAR_PER_ACRE,
    PROSPECTS_FLD_LISTING_TITLE,
    PROSPECTS_FLD_LISTING_URL,
    PROSPECTS_FLD_SOURCE_SITE,
    PROSPECTS_FLD_STATUS,
    PROSPECTS_FLD_ADDRESS_LOCATION,
    PROSPECTS_FLD_ROAD_TYPE_ACCESS,
    PROSPECTS_FLD_ROAD_FRONTAGE,
    PROSPECTS_FLD_SUBDIVIDE_THESIS,
    PROSPECTS_FLD_WHY_IT_FITS,
    PROSPECTS_FLD_RED_FLAGS,
    PROSPECTS_FLD_NEXT_STEP,
    PROSPECTS_FLD_STAGE,
    PROSPECTS_FLD_DATE_FOUND,
    PROSPECTS_FLD_AGENT_NAME,
    PROSPECTS_FLD_AGENT_PHONE,
)

# Map of human-readable field names to Airtable field IDs
FIELD_MAP = {
    "prospect": PROSPECTS_FLD_PROSPECT,
    "fit_score": PROSPECTS_FLD_FIT_SCORE,
    "market": PROSPECTS_FLD_MARKET,
    "state": PROSPECTS_FLD_STATE,
    "county": PROSPECTS_FLD_COUNTY,
    "asking_price": PROSPECTS_FLD_ASKING_PRICE,
    "acreage": PROSPECTS_FLD_ACREAGE,
    "asking_ppa": PROSPECTS_FLD_ASKING_DOLLAR_PER_ACRE,
    "listing_title": PROSPECTS_FLD_LISTING_TITLE,
    "listing_url": PROSPECTS_FLD_LISTING_URL,
    "source_site": PROSPECTS_FLD_SOURCE_SITE,
    "status": PROSPECTS_FLD_STATUS,
    "address": PROSPECTS_FLD_ADDRESS_LOCATION,
    "road_type": PROSPECTS_FLD_ROAD_TYPE_ACCESS,
    "road_frontage": PROSPECTS_FLD_ROAD_FRONTAGE,
    "subdivide_thesis": PROSPECTS_FLD_SUBDIVIDE_THESIS,
    "why_it_fits": PROSPECTS_FLD_WHY_IT_FITS,
    "red_flags": PROSPECTS_FLD_RED_FLAGS,
    "next_step": PROSPECTS_FLD_NEXT_STEP,
    "stage": PROSPECTS_FLD_STAGE,
    "date_found": PROSPECTS_FLD_DATE_FOUND,
    "agent_name": PROSPECTS_FLD_AGENT_NAME,
    "agent_phone": PROSPECTS_FLD_AGENT_PHONE,
}

EXTRACTION_PROMPT = """You are a data extraction assistant for BH Land Group.

Given analysis data about a land prospect, extract structured fields for Airtable.

RULES:
1. Format Prospect as "City ST -- County Acreage" (e.g., "Shelbyville IN -- Shelby 22ac")
2. Stage: "Hot - Call Now" for Strong Buy, "Review " (with trailing space) for others
3. Status: always "Active"
4. Fit Score: 1-10 integer
5. Source Site: one of Zillow, LandWatch, Land.com, Realtor.com, Redfin, Other
6. Date Found: YYYY-MM-DD format
7. Asking Price and Acreage: numbers only (no $ or commas)

Return ONLY valid JSON with these keys (omit any you cannot determine):
{
  "prospect": "City ST -- County Acreage",
  "fit_score": 8,
  "market": "Metro Name",
  "state": "XX",
  "county": "County Name",
  "asking_price": 150000,
  "acreage": 22.5,
  "asking_ppa": 6667,
  "listing_title": "Title from listing",
  "listing_url": "https://...",
  "source_site": "Zillow",
  "status": "Active",
  "address": "Full address or location",
  "road_type": "Public paved / Private gravel / etc",
  "road_frontage": "Yes",
  "subdivide_thesis": "Split into X lots of Y acres each",
  "why_it_fits": "Brief explanation",
  "red_flags": "Any concerns or None",
  "next_step": "Recommended action",
  "stage": "Hot - Call Now",
  "date_found": "YYYY-MM-DD",
  "agent_name": "Agent Name",
  "agent_phone": "555-123-4567"
}"""


def _extract_fields(task: str) -> dict:
    """Use LLM to extract structured fields from analysis text."""
    messages = [
        {"role": "system", "content": EXTRACTION_PROMPT},
        {"role": "user", "content": f"Extract Airtable fields from this analysis:\n\n{task}"},
    ]

    raw = call_llm(messages, task_type="work", max_tokens=2048)

    # Parse JSON from LLM response (handle markdown code blocks)
    text = raw.strip()
    if text.startswith("```"):
        lines = text.split("\n")
        # Remove first and last lines (```json and ```)
        lines = [line for line in lines if not line.strip().startswith("```")]
        text = "\n".join(lines)

    return json.loads(text)


def _map_to_field_ids(extracted: dict) -> dict:
    """Convert human-readable keys to Airtable field IDs."""
    mapped = {}
    for key, value in extracted.items():
        if key in FIELD_MAP and value is not None:
            mapped[FIELD_MAP[key]] = value
    return mapped


def run(task: str, context: dict) -> str:
    """Format and push data to Airtable."""
    results = []

    # Step 1: Extract structured fields
    try:
        extracted = _extract_fields(task)
        results.append(f"Extracted {len(extracted)} fields from analysis.")
    except (json.JSONDecodeError, Exception) as e:
        return f"[ERROR] Could not extract structured data: {e}\n\nRaw task:\n{task[:500]}"

    # Step 2: Check for duplicates
    address = extracted.get("address", "")
    if not address:
        return "[ERROR] No address found in extracted data. Cannot push to Airtable."

    try:
        client = AirtableClient()
    except ValueError as e:
        return f"[ERROR] Airtable client initialization failed: {e}"

    is_duplicate = client.check_duplicate(PROSPECTS_TABLE, "Address / Location", address)
    if is_duplicate:
        results.append(f"DUPLICATE FOUND: '{address}' already exists in Prospects. Skipping.")
        return "\n".join(results)

    # Step 3: Map fields and push
    mapped_fields = _map_to_field_ids(extracted)
    if not mapped_fields:
        return "[ERROR] No valid fields to push after mapping."

    record_id = client.create_record(PROSPECTS_TABLE, mapped_fields)
    if record_id:
        results.append(f"SUCCESS: Created prospect record {record_id}")
        results.append(f"  Prospect: {extracted.get('prospect', 'N/A')}")
        results.append(f"  Stage: {extracted.get('stage', 'N/A')}")
        results.append(f"  Address: {address}")
    else:
        results.append("[ERROR] Failed to create Airtable record. Check API key and field IDs.")

    return "\n".join(results)
