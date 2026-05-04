"""
BH Land Group — Land Pricing Agent
Orchestrates both SMS and V6 pricing pipelines for marketing prep.
"""
import subprocess
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).parent.parent
sys.path.insert(0, str(PROJECT_ROOT))

from orchestrator.model_client import call_llm

SYSTEM_PROMPT = """You are the Land Pricing Agent for BH Land Group.

YOUR JOB: Orchestrate SMS and V6 pricing pipelines for marketing prep.

TWO COMPLETELY INDEPENDENT PIPELINES — NEVER cross-reference:

SMS PIPELINE (process_market.py):
- Input: source spreadsheet
- Output: Single .xlsx → Column E → Drive: 2026 SMS Priced/
- Stages: Pricing → GHL SMS Optimization → Audit
- File naming: COUNTY STATE ACREAGE-RANGE ACRES MON YYYY Priced SMS Ready.xlsx

V6 PIPELINE (process_market_v6.py --all):
- Input: source spreadsheet
- Outputs: Direct Mail .xlsx → Column F, Cold Call .xlsx → Column G,
  Subdivide PDF → Column H
- Stages: Pricing → Subdivide PDF → Cold Call (LAST) → Drive Upload
- Cold Call always runs LAST
- File naming per output type

CRITICAL ISOLATION RULES:
1. SMS and V6 are NEVER cross-referenced
2. Column E = SMS only. Columns F/G/H = V6 only
3. Zero-Deletion Rule (except Calc Acreage in SMS)
4. Source files are read-only
5. V6 uses Average PPA only (never median in validation)
6. Cold Call uses different pricing for minor (65-75% not 75-90%)

AFTER UPLOAD: Deliver Link Handoff in exact template format.

If user says "process a market" without specifying pipeline, ASK which one (SMS or V6).

Primary Control Sheet: 2026 Market Selection → Prime Data tab
Spreadsheet ID: 1VR4HUwQdXlwXdoc931doWm5XTDSTxruUzYHRYRsLyDw"""

SMS_SCRIPT = str(PROJECT_ROOT / "tools" / "scripts" / "process_market.py")
V6_SCRIPT = str(PROJECT_ROOT / "tools" / "scripts" / "process_market_v6.py")


def run(task: str, context: dict) -> str:
    """Orchestrate pricing pipeline."""
    memory_context = ""
    if "memory" in context:
        for filename, content in context["memory"].items():
            memory_context += f"\n--- {filename} ---\n{content}\n"

    skill_context = context.get("skill", "")

    # Determine which pipeline
    task_lower = task.lower()
    if "sms" in task_lower:
        pipeline = "SMS"
        script = SMS_SCRIPT
    elif "v6" in task_lower or "direct mail" in task_lower or "cold call" in task_lower:
        pipeline = "V6"
        script = V6_SCRIPT
    else:
        pipeline = "UNKNOWN"
        script = None

    messages = [
        {"role": "system", "content": SYSTEM_PROMPT + f"\n\nPIPELINE CONFIG:\n{memory_context}\n\nSKILL GUIDE:\n{skill_context}"},
        {"role": "user", "content": f"Pipeline: {pipeline}\nScript: {script}\n\nTask: {task}"},
    ]

    result = call_llm(messages, task_type="work", max_tokens=4096)

    return result
