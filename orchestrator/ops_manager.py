"""
BH Land Group — Operations Manager
Main orchestrator: routes tasks, loads memory lazily, delegates to sub-agents.
Runs morning briefing on startup.
"""
import os
import sys
import importlib
from pathlib import Path

# Add project root to path
PROJECT_ROOT = Path(__file__).parent.parent
sys.path.insert(0, str(PROJECT_ROOT))

from orchestrator.router import route_task, AGENT_REGISTRY
from orchestrator.model_client import call_llm

MEMORY_DIR = PROJECT_ROOT / "memory"
SKILLS_DIR = PROJECT_ROOT / "skills"


class OpsManager:
    """Main orchestrator for BH Land Group operations."""

    def __init__(self):
        self.memory_cache = {}
        self.memory_index = self._load_memory_index()

    def _load_memory_index(self) -> dict:
        """Load memory index for lazy loading."""
        index_path = MEMORY_DIR / "index.md"
        index = {}
        if index_path.exists():
            content = index_path.read_text()
            for line in content.splitlines():
                line = line.strip()
                if line.startswith("- "):
                    parts = line[2:].split(":", 1)
                    if len(parts) == 2:
                        filename = parts[0].strip().replace("[", "").replace("]", "")
                        description = parts[1].strip()
                        index[filename] = description
        return index

    def load_memory(self, filename: str) -> str:
        """Lazy-load a memory file."""
        if filename in self.memory_cache:
            return self.memory_cache[filename]

        filepath = MEMORY_DIR / filename
        if filepath.exists():
            content = filepath.read_text()
            self.memory_cache[filename] = content
            return content
        return ""

    def load_skill(self, skill_name: str) -> str:
        """Load a skill file."""
        filepath = SKILLS_DIR / f"{skill_name}.md"
        if filepath.exists():
            return filepath.read_text()
        return ""

    def get_context_for_agent(self, agent_name: str) -> dict:
        """Build context dict for a sub-agent based on its needs."""
        context = {}

        # Map agents to their required memory files
        memory_map = {
            "scrappy_scout": ["bh_context.md", "deal_criteria.md", "hard_filters.md"],
            "land_id": ["bh_context.md", "hard_filters.md"],
            "comp": ["deal_criteria.md", "sop_comp.md"],
            "county_rules": ["county_rules.md", "exemption_strategies.md", "state_rules.md", "subdivision_logic.md"],
            "subdivision_research": ["county_rules.md", "exemption_strategies.md", "subdivision_logic.md", "airtable_schema.md", "state_rules.md"],
            "verdict": ["deal_criteria.md", "hard_filters.md"],
            "airtable_push": ["airtable_schema.md"],
            "deal_calculator": ["deal_criteria.md"],
            "agent_outreach": ["agent_framework.md"],
            "market_selector": ["market_selection.md", "andrew_strategy.md", "county_rules.md", "subdivision_logic.md"],
            "contract": ["bh_context.md"],
            "fb_post": ["andrew_strategy.md"],
            "morning_briefing": ["airtable_schema.md", "deal_criteria.md"],
            "land_pricing": ["land_pricing_schema.md"],
            "airtable_bulk_import": ["mailers_schema.md", "airtable_schema.md"],
        }

        # Map agents to their skill files
        skill_map = {
            "scrappy_scout": "scrappy_search",
            "land_id": "land_id_check",
            "comp": "property_comping",
            "county_rules": "county_research",
            "subdivision_research": "subdivision_research",
            "verdict": "deal_math",
            "deal_calculator": "deal_math",
            "agent_outreach": "agent_pitch",
            "contract": "purchase_agreement",
            "fb_post": "fb_group_posting",
            "morning_briefing": "morning_briefing",
            "land_pricing": "land_pricing_sms",
            "airtable_bulk_import": "airtable_bulk_import",
            "market_selector": "market_selection",
        }

        # Load relevant memory
        if agent_name in memory_map:
            context["memory"] = {}
            for mem_file in memory_map[agent_name]:
                content = self.load_memory(mem_file)
                if content:
                    context["memory"][mem_file] = content

        # Load relevant skill
        if agent_name in skill_map:
            skill_content = self.load_skill(skill_map[agent_name])
            if skill_content:
                context["skill"] = skill_content

        return context

    async def run_agent(self, agent_name: str, task: str) -> str:
        """Run a sub-agent with task and context."""
        context = self.get_context_for_agent(agent_name)

        # Dynamically import the agent module
        try:
            # We use a wrapper to run the potentially synchronous agent in a thread
            import asyncio
            module = importlib.import_module(f"agents.{agent_name}_agent")
            
            # If the agent has an async run, use it, otherwise run in executor
            if asyncio.iscoroutinefunction(module.run):
                result = await module.run(task, context)
            else:
                loop = asyncio.get_running_loop()
                result = await loop.run_in_executor(None, module.run, task, context)
            
            return result
        except ModuleNotFoundError:
            return f"[ERROR] Agent module 'agents.{agent_name}_agent' not found."
        except Exception as e:
            return f"[ERROR] Agent '{agent_name}' failed: {str(e)}"

    async def handle_task(self, task: str) -> str:
        """Route and execute a task through the appropriate agent(s)."""
        print(f"\n[ops_manager] Routing task: {task[:80]}...")

        agents = route_task(task)
        print(f"[ops_manager] Routed to: {', '.join(agents)}")

        if agents == ["ops_manager"]:
            return await self._handle_directly(task)

        import asyncio
        tasks = [self.run_agent(agent_name, task) for agent_name in agents]
        agent_results = await asyncio.gather(*tasks)

        results = []
        for agent_name, result in zip(agents, agent_results):
            results.append(f"=== {agent_name} ===\n{result}")

        return "\n\n".join(results)

    async def _handle_directly(self, task: str) -> str:
        """Handle tasks that don't map to a specific agent."""
        context = self.load_memory("bh_context.md")

        response = call_llm(
            messages=[
                {"role": "system", "content": f"You are the BH Land Group operations manager. Context:\n{context}"},
                {"role": "user", "content": task},
            ],
            task_type="work",
        )
        return response

    async def morning_briefing(self) -> str:
        """Run morning briefing on startup."""
        print("\n" + "=" * 50)
        print("BH LAND GROUP — OPERATIONS MANAGER")
        print("=" * 50)
        print("Running morning briefing...\n")

        result = await self.run_agent("morning_briefing", "Generate today's morning briefing")
        print(result)
        return result

    async def interactive_loop(self):
        """Main interactive loop."""
        await self.morning_briefing()

        print("\n" + "=" * 50)
        print("Ready for tasks. Type 'quit' to exit.")
        print("=" * 50 + "\n")

        import asyncio
        loop = asyncio.get_running_loop()

        while True:
            try:
                # Use executor for input to avoid blocking the event loop
                task = await loop.run_in_executor(None, input, "Aaron > ")
                task = task.strip()
                
                if not task:
                    continue
                if task.lower() in ("quit", "exit", "q"):
                    print("Shutting down. Good hunting.")
                    break

                result = await self.handle_task(task)
                print(f"\n{result}\n")

            except KeyboardInterrupt:
                print("\nShutting down. Good hunting.")
                break
            except Exception as e:
                print(f"\n[ERROR] {str(e)}\n")


async def async_main():
    manager = OpsManager()

    if len(sys.argv) > 1:
        # Single task mode
        task = " ".join(sys.argv[1:])
        result = await manager.handle_task(task)
        print(result)
    else:
        # Interactive mode with morning briefing
        await manager.interactive_loop()


def main():
    import asyncio
    try:
        asyncio.run(async_main())
    except KeyboardInterrupt:
        pass


if __name__ == "__main__":
    main()
