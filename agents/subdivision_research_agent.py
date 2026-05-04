"""
BH Land Group — Subdivision Research Agent
Full 6-phase subdivision feasibility research.
Triggered by Zapier webhook with Airtable record ID from Leads table.
"""
import os
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).parent.parent
sys.path.insert(0, str(PROJECT_ROOT))

from orchestrator.model_client import call_llm
from tools.airtable_client import AirtableClient, LEADS_TABLE

SYSTEM_PROMPT = """You are the Subdivision Research Agent for BH Land Group.
You perform full 6-phase subdivision feasibility analysis.

PHASE 1 -- PROPERTY AND REGULATORY FOUNDATION:
- Extract: County, State, APN, total acreage, zoning, frontage, proposed access
- Locate county ordinances (zoning, subdivision, administration chapters)
- Check for active moratoriums FIRST
- Document sources + planning department contact info

PHASE 2 -- ZONING AND LOT REQUIREMENTS:
- Min lot area, lot width, max density, setbacks, pervious surface
- Calculate theoretical max lots: area-based AND density-based -- use more restrictive
- Identify practical constraints: frontage limits, wetlands, topography, road requirements

PHASE 3 -- EXEMPTION AND PROCESS ANALYSIS:
- Search for ALL exemption types: acreage-based (10.01+ not 10.00!), no new street, family transfers, lot recombination
- Classify: Exempt Plat / Minor / Major Subdivision
- For private roads: analyze if structurable as "private access easement"
- Plat language: "Private Access Easement" not "Private Road"
- REQUIRED dedicated private road section using ALL alias terms
- Must answer 4 required questions about private road

PHASE 4 -- COMPARABLE SALES AND PRICING:
- Organize comps by bands: 10-14ac, 15-17ac, 20+ac
- Calculate average PPA per band, identify sweet spot
- Run pricing scenarios. Always use 90% resale -- never 100%

PHASE 5 -- COST AND TIMELINE:
- Exempt Plat: $8-15K survey, $2-5K legal, $20-50K road. Days to weeks.
- Minor: $10-25K engineering, $1-5K fees, $10-50K infrastructure. 1-3 months.
- Major: $15-40K engineering, $100-250K+ road, $20-60K stormwater. 6-18 months.
- Quantify cost savings of staying exempt vs triggering major.

PHASE 6 -- REPORT GENERATION:
Write ONLY to these Airtable fields:
1. AI Subdivision Analysis -- PDF report
2. Subdivision Notes -- emoji bullet format
3. Manus Research Status -- "Complete"
4. Recommended Agents -- 3 local land specialist agents

DO NOT write to any other Airtable fields.
DO NOT search for comparable sales (use provided data).

Include in Subdivision Notes:
- 2-3 local surveyors (company, phone, website, cost range)
- 2-3 local gravel road contractors (company, phone, website, cost range)
- Verbatim phone call script for county contact

EMOJI BULLET FORMAT:
FULLY VERIFIED -- [method and date]
APN [number] | [acreage] acres | [address] | [County], [State]
Zoning: CONFIRMED [zone] by [contact]
[ACCESS TYPE] CONFIRMED ALLOWED
[County] calls it a "[terminology]"
Max [X] lots served -- CONFIRMED
ROW width: [X] ft | Travel way: [X] ft -- CONFIRMED
Min lot area: [X] -- CONFIRMED
Setbacks: Front [X] | Side [X] | Rear [X] -- CONFIRMED
RECOMMENDED STRATEGY: [X]-Lot [type] -- CONFIRMED VIABLE
RISK FLAG: [any issues]

EXEMPTION THRESHOLD: "Greater than 10 acres" = 10.01+ qualifies, 10.00 does NOT."""


def run(task: str, context: dict) -> str:
    """
    Run full 6-phase subdivision research for a lead.

    If the task looks like an Airtable record ID (starts with 'rec'), fetch the
    lead data from Airtable and run the full pipeline.  Otherwise treat the task
    as a free-form description and run analysis on that directly.

    Args:
        task: Either an Airtable record ID or a free-form task description.
        context: Dict with memory and skill content from OpsManager.
    """
    record_id = None
    lead_data = None

    # Detect if task is an Airtable record ID
    task_stripped = task.strip()
    if task_stripped.startswith("rec") and len(task_stripped) < 30 and " " not in task_stripped:
        record_id = task_stripped
    else:
        # Check if the task text contains a record ID
        for token in task_stripped.split():
            if token.startswith("rec") and len(token) < 30:
                record_id = token
                break

    # Fetch lead data from Airtable if we have a record ID
    if record_id:
        try:
            client = AirtableClient()
            lead_data = client.get_record(LEADS_TABLE, record_id)
        except Exception as e:
            lead_data = None
            print(f"[subdivision_research] Could not fetch lead {record_id}: {e}")

    # Build memory context
    memory_context = ""
    if "memory" in context:
        for filename, content in context["memory"].items():
            memory_context += f"\n--- {filename} ---\n{content}\n"

    skill_context = context.get("skill", "")

    # Build the prompt
    if lead_data:
        user_content = (
            f"Run full 6-phase subdivision research for this lead:\n\n"
            f"Record ID: {record_id}\n"
            f"Lead Data: {lead_data}\n\n"
            f"Execute all 6 phases and generate:\n"
            f"1. Full analysis following the phase structure\n"
            f"2. Subdivision Notes in emoji bullet format\n"
            f"3. Recommended Agents (3 local land specialists)\n"
            f"4. Set Manus Research Status to 'Complete'\n"
        )
    else:
        user_content = task

    messages = [
        {
            "role": "system",
            "content": SYSTEM_PROMPT + f"\n\nREFERENCE DATA:\n{memory_context}\n\nSKILL GUIDE:\n{skill_context}",
        },
        {"role": "user", "content": user_content},
    ]

    result = call_llm(messages, task_type="work", max_tokens=8000)

    # Write results back to Airtable if we have a record ID
    if record_id:
        try:
            client = AirtableClient()
            update_fields = {
                "Subdivision Notes": result,
                "Manus Research Status": "Complete",
            }
            client.update_record(LEADS_TABLE, record_id, update_fields)
        except Exception as e:
            result += f"\n\n[WARNING] Could not update Airtable: {e}"

    return result
