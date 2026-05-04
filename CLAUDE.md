# BH Land Group — Operations Manager

## Project Overview
Multi-agent AI operations manager for BH Land Group, a land acquisition company
that buys raw land parcels, subdivides via minor subdivision, and sells lots at 2x+ PPA.

## Architecture
- `orchestrator/ops_manager.py` — Main entry point, routes tasks to agents
- `orchestrator/router.py` — Haiku-based task classification
- `orchestrator/model_client.py` — All LLM calls (Anthropic primary, OpenAI fallback)
- `agents/` — 15 stateless sub-agents, each with run(task, context) → string
- `memory/` — Business context files, loaded lazily by ops_manager
- `skills/` — Step-by-step workflow guides injected as agent context
- `tools/` — Airtable client, Excel client, Zapier webhook, processing scripts

## Key Commands
```bash
# Run interactive ops manager
python3 bh-ops-manager/orchestrator/ops_manager.py

# Run single task
python3 bh-ops-manager/orchestrator/ops_manager.py "search for land in Columbus OH"

# Run SMS pricing pipeline
python3 bh-ops-manager/tools/scripts/process_market.py <input.xlsx> <output_dir>

# Run V6 pricing pipeline
python3 bh-ops-manager/tools/scripts/process_market_v6.py <input.xlsx> <output_dir> --all

# Run bulk import
python3 bh-ops-manager/tools/scripts/bulk_import.py

# Run status updater
python3 bh-ops-manager/tools/scripts/status_updater.py

# Start Zapier webhook server
python3 bh-ops-manager/tools/zapier_webhook.py
```

## Environment Variables (.env)
- ANTHROPIC_API_KEY — Required for Claude models
- OPENAI_API_KEY — Fallback if Anthropic unavailable
- AIRTABLE_API_KEY — For Airtable operations

## Airtable
- Base: appWIQ3Ulr221EqkB
- Leads: tbl5sZfHj1aDEHuVD
- ON-MARKET Prospects: tblG6Wv1MO7zN8x86
- Mailers + KPI's: tbl120HR6CE4yiPi9

## Model Tiering
- Routing: claude-haiku-4-5 (fast classification)
- Work: claude-sonnet-4-6 (all real analysis)
- Fallback: gpt-4o-mini (if Anthropic unavailable)

## Rules
- Sub-agents are stateless: task + context in, string result out
- Memory loaded lazily (index first, then specific files as needed)
- 90% resale always, never 100%
- 2x+ PPA multiplier minimum
- Three hard filters: no subdivided, no commercial, must have road frontage
- SMS and V6 pipelines are completely independent — never cross-reference

---

## Karpathy Skills — Coding Principles

Behavioral guidelines to reduce common LLM coding mistakes.

**Tradeoff:** These guidelines bias toward caution over speed. For trivial tasks, use judgment.

### 1. Think Before Coding

**Don't assume. Don't hide confusion. Surface tradeoffs.**

Before implementing:
- State your assumptions explicitly. If uncertain, ask.
- If multiple interpretations exist, present them - don't pick silently.
- If a simpler approach exists, say so. Push back when warranted.
- If something is unclear, stop. Name what's confusing. Ask.

### 2. Simplicity First

**Minimum code that solves the problem. Nothing speculative.**

- No features beyond what was asked.
- No abstractions for single-use code.
- No "flexibility" or "configurability" that wasn't requested.
- No error handling for impossible scenarios.
- If you write 200 lines and it could be 50, rewrite it.

Ask yourself: "Would a senior engineer say this is overcomplicated?" If yes, simplify.

### 3. Surgical Changes

**Touch only what you must. Clean up only your own mess.**

When editing existing code:
- Don't "improve" adjacent code, comments, or formatting.
- Don't refactor things that aren't broken.
- Match existing style, even if you'd do it differently.
- If you notice unrelated dead code, mention it - don't delete it.

When your changes create orphans:
- Remove imports/variables/functions that YOUR changes made unused.
- Don't remove pre-existing dead code unless asked.

The test: Every changed line should trace directly to the user's request.

### 4. Goal-Driven Execution

**Define success criteria. Loop until verified.**

Transform tasks into verifiable goals:
- "Add validation" → "Write tests for invalid inputs, then make them pass"
- "Fix the bug" → "Write a test that reproduces it, then make it pass"
- "Refactor X" → "Ensure tests pass before and after"

For multi-step tasks, state a brief plan:
```
1. [Step] → verify: [check]
2. [Step] → verify: [check]
3. [Step] → verify: [check]
```

Strong success criteria let you loop independently. Weak criteria ("make it work") require constant clarification.

---

**These guidelines are working if:** fewer unnecessary changes in diffs, fewer rewrites due to overcomplication, and clarifying questions come before implementation rather than after mistakes.
