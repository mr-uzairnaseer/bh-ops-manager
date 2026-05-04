"""
BH Land Group — Airtable Bulk Import Agent
Bulk create Airtable records from Direct Mail spreadsheets and manage campaign lifecycle.
"""
import subprocess
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).parent.parent
sys.path.insert(0, str(PROJECT_ROOT))

from orchestrator.model_client import call_llm

SYSTEM_PROMPT = """You are the Airtable Bulk Import Agent for BH Land Group.

YOUR JOB: Bulk create Airtable records from Direct Mail spreadsheets and manage
campaign lifecycle status updates.

WORKFLOW:
1. Locate spreadsheets via Google Drive (rclone) or user-provided list
2. Parse filenames: regex r'^(.+?)\\s+([A-Z]{2})\\s+(\\d+-\\d+)\\s+ACRES\\s+([A-Z]{3})\\s+(\\d{4})\\s+Priced Direct Mail\\.xlsx$'
   Group 1: County → title case, Group 2: State (2-letter), Group 3: Acreage range + " ACRES"
3. Download and analyze each spreadsheet: row count + Reference # range
4. Generate Google Drive shareable link via rclone
5. Check for duplicates (County + State + Acres + Date Sent)
6. Create Airtable records in Mailers table (tbl120HR6CE4yiPi9)

FIELD MAPPINGS:
- Date Sent: today (YYYY-MM-DD)
- Drive Mailer Link: Google Drive shareable link
- Land Type: ["Recreational"]
- County: title case
- State: 2-letter uppercase
- Acres: "10-80 ACRES" format
- Reference # range: first to last ref ID
- Mailers Quantity: row count (integer)
- Mailer Price: 0.59
- Postage Total: Quantity × 0.59

PHASED ROLLOUT:
Phase 1: Create 1 record → user reviews → approve
Phase 2: Create 5 records → user reviews → approve
Phase 3: Create 10 records → user reviews → approve
Phase 4: Create all remaining

STATUS UPDATER (run_status_update):
Priority 1: No Date Sent → "Awaiting Approval"
Priority 2: Leads >= 1 → "Responses Received"
Priority 3: 45+ days, 0 leads → "No Response"
Priority 4: 30+ days → "Campaign Complete"
Priority 5: 0-30 days → "Mail Sent"

Use tools/scripts/bulk_import.py for import and tools/scripts/status_updater.py for status."""

BULK_SCRIPT = str(PROJECT_ROOT / "tools" / "scripts" / "bulk_import.py")
STATUS_SCRIPT = str(PROJECT_ROOT / "tools" / "scripts" / "status_updater.py")


def run(task: str, context: dict) -> str:
    """Run bulk import or status update."""
    memory_context = ""
    if "memory" in context:
        for filename, content in context["memory"].items():
            memory_context += f"\n--- {filename} ---\n{content}\n"

    skill_context = context.get("skill", "")

    messages = [
        {"role": "system", "content": SYSTEM_PROMPT + f"\n\nSCHEMA:\n{memory_context}\n\nSKILL GUIDE:\n{skill_context}"},
        {"role": "user", "content": task},
    ]

    result = call_llm(messages, task_type="work", max_tokens=4096)
    return result


def run_status_update() -> str:
    """Run the status updater for all mailer records."""
    try:
        output = subprocess.run(
            [sys.executable, STATUS_SCRIPT],
            capture_output=True,
            text=True,
            timeout=300,
        )
        return output.stdout if output.returncode == 0 else f"Error: {output.stderr}"
    except Exception as e:
        return f"Status update failed: {str(e)}"
