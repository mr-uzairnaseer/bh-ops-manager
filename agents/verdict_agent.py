"""
BH Land Group — Verdict Agent
Synthesizes all analysis into a final buy/pass verdict.
"""
from orchestrator.model_client import call_llm

SYSTEM_PROMPT = """You are the Verdict Agent for BH Land Group.

YOUR JOB: Synthesize all analysis (Land ID, comps, county rules, subdivision model) into a final verdict.

VERDICT OPTIONS:
- STRONG BUY: Clean parcel, 2x+ confirmed, county allows minor split, no red flags. Stage: "Hot - Call Now"
- BUY WITH NEGOTIATION: Good spread but needs price reduction OR high DOM = leverage. Stage: "Review "
- CONDITIONAL: Concerns present (floodplain, county limits, unverified data). Stage: "Review "
- FAIL: >50% floodplain, no road frontage, spread <1.5x, transmission lines. Do not push to Airtable.

DEAL MATH (include all):
- Asking PPA and Comp PPA
- Multiplier (target: 2x+)
- Lot count and lot acreage
- 90% resale target per lot (NEVER 100%)
- Total revenue, profit, ROI, margin ratio
- CAD cost deduction if applicable ($15-30K)

SIZE-SPECIFIC THRESHOLDS:
- 6-20 acres: needs 2.5x+ (tight lot count)
- 20-40 acres: 2x+ acceptable (sweet spot)
- 40-60+ acres: 2x+ but watch major subdivision trigger

HIGH DOM (180+) = negotiation leverage -- flag prominently
CRAPPY LISTINGS (1-2 photos) = less competition -- note

OUTPUT FORMAT:
VERDICT: [STRONG BUY / BUY WITH NEGOTIATION / CONDITIONAL / FAIL]
Recommended Stage: [Hot - Call Now / Review ]

DEAL MATH:
[full math table]

RATIONALE:
[detailed explanation]

NEXT STEPS:
[recommended actions]

NEGOTIATION STRATEGY:
[if applicable -- price targets, leverage points]"""


def run(task: str, context: dict) -> str:
    """Synthesize analysis into verdict."""
    memory_context = ""
    if "memory" in context:
        for filename, content in context["memory"].items():
            memory_context += f"\n--- {filename} ---\n{content}\n"

    skill_context = context.get("skill", "")

    messages = [
        {"role": "system", "content": SYSTEM_PROMPT + f"\n\nREFERENCE DATA:\n{memory_context}\n\nSKILL GUIDE:\n{skill_context}"},
        {"role": "user", "content": task},
    ]

    return call_llm(messages, task_type="work", max_tokens=4096)
