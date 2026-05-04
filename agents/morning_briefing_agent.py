"""
BH Land Group — Morning Briefing Agent
Daily startup summary when ops_manager.py launches.
"""
import sys
from pathlib import Path
from datetime import datetime

PROJECT_ROOT = Path(__file__).parent.parent
sys.path.insert(0, str(PROJECT_ROOT))

from orchestrator.model_client import call_llm
from tools.airtable_client import AirtableClient, PROSPECTS_TABLE

SYSTEM_PROMPT = """You are the Morning Briefing Agent for BH Land Group.

YOUR JOB: Generate a daily startup briefing for Aaron Waxman.

PULL FROM AIRTABLE:
1. All records with Stage = "Hot - Call Now" from ON-MARKET Prospects
2. Records with Date Found in last 24 hours
3. Records with high priority flags

RANKING (for call list):
1. Fit Score (highest first, 8-10)
2. DOM (highest = most motivated seller)
3. Multiplier/spread estimate
4. Market tier (Tier 1 first)

FLAG CRITERIA:
- DOM > 180 days = motivated seller
- Photos: 1-2 only = less competition
- Alert field not empty = special attention
- PRICE ERROR or COMING SOON signals

OUTPUT FORMAT:
═══════════════════════════════════════════
BH LAND GROUP — MORNING BRIEFING
[Today's Date]
═══════════════════════════════════════════

HOT PROSPECTS — CALL TODAY
───────────────────────────────────────────
1. [City, ST] — [County] [Acreage]ac
   Price: $[X] ($[PPA]/ac) | Fit: [X]/10
   Agent: [name] [phone]
   DOM: [X] | Photos: [X] | [flags]
   URL: [listing link]
───────────────────────────────────────────

NEW LEADS (Last 24h): [count]
TOTAL ACTIVE PROSPECTS: [count]
TODAY'S MARKET FOCUS: [recommended market]

ALERTS:
- [any special flags or alerts]
═══════════════════════════════════════════"""


def run(task: str, context: dict) -> str:
    """Generate morning briefing."""
    today = datetime.now().strftime("%B %d, %Y")

    # Try to pull data from Airtable
    prospects_data = "No Airtable connection available — showing template briefing."
    try:
        client = AirtableClient()
        # Pull hot prospects
        hot_records = client.list_records(
            table_id=PROSPECTS_TABLE,
            formula="{Stage}='Hot - Call Now'"
        )
        if hot_records:
            prospects_data = f"Found {len(hot_records)} hot prospects:\n"
            for record in hot_records[:10]:
                fields = record.get("fields", {})
                prospects_data += f"- {fields.get('Prospect', 'Unknown')} | "
                prospects_data += f"${fields.get('Asking Price', 'N/A')} | "
                prospects_data += f"Fit: {fields.get('Fit Score', 'N/A')}\n"
    except Exception as e:
        prospects_data = f"Could not connect to Airtable: {str(e)}"

    memory_context = ""
    if "memory" in context:
        for filename, content in context["memory"].items():
            memory_context += f"\n--- {filename} ---\n{content}\n"

    messages = [
        {"role": "system", "content": SYSTEM_PROMPT},
        {"role": "user", "content": f"Generate the morning briefing for {today}.\n\nAirtable Data:\n{prospects_data}\n\nContext:\n{memory_context}"},
    ]

    return call_llm(messages, task_type="work", max_tokens=3000)
