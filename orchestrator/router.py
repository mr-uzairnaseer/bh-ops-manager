"""
BH Land Group — Task Router
Uses Haiku for fast classification of user requests to the correct agent.
"""
from orchestrator.model_client import call_llm

AGENT_REGISTRY = {
    "scrappy_scout": "Search on-market listing platforms for land deals",
    "land_id": "Verify parcel characteristics using Land ID",
    "comp": "Pull sold comps and calculate PPA spread",
    "county_rules": "Research subdivision ordinances for a county",
    "subdivision_research": "Full 6-phase subdivision feasibility analysis",
    "verdict": "Synthesize analysis into buy/pass verdict",
    "airtable_push": "Push prospect data to Airtable",
    "deal_calculator": "Run full deal math for a property",
    "agent_outreach": "Generate agent call scripts",
    "market_selector": "Research and rank counties using Land Portal data, score spreads for Strategy A and B, metro-circle discovery, find new markets",
    "contract": "Draft purchase agreements",
    "fb_post": "Generate Facebook group posts",
    "morning_briefing": "Daily startup summary",
    "land_pricing": "Run SMS or V6 pricing pipeline",
    "airtable_bulk_import": "Bulk import mailer records to Airtable",
}

ROUTING_PROMPT = """You are a task router for BH Land Group's operations system.
Given a user request, determine which agent(s) should handle it.

Available agents:
{agents}

Rules:
- Return ONLY the agent name(s), comma-separated if multiple needed
- If the task requires sequential agents, list them in order
- If no agent fits, return "ops_manager" for direct handling
- Be precise: "search for land" = scrappy_scout, "check a parcel" = land_id, etc.

User request: {task}

Agent(s):"""


def route_task(task: str) -> list:
    """Classify a task and return the ordered list of agents to invoke."""
    agents_desc = "\n".join(f"- {name}: {desc}" for name, desc in AGENT_REGISTRY.items())

    prompt = ROUTING_PROMPT.format(agents=agents_desc, task=task)

    result = call_llm(
        messages=[{"role": "user", "content": prompt}],
        task_type="route",
        max_tokens=200,
    )

    agent_names = [name.strip() for name in result.strip().split(",")]
    valid_names = [name for name in agent_names if name in AGENT_REGISTRY or name == "ops_manager"]

    return valid_names if valid_names else ["ops_manager"]


def get_agent_description(agent_name: str) -> str:
    """Get the description for a given agent."""
    return AGENT_REGISTRY.get(agent_name, "Unknown agent")
