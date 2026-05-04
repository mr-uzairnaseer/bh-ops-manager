# Morning Briefing Skill

## What to Pull on Startup
1. **Hot Prospects** — All records with Stage = "Hot - Call Now" from ON-MARKET Prospects table
2. **New Prospects** — Records with Date Found in last 24 hours
3. **High Priority Flags:**
   - DOM > 180 days (motivated seller)
   - Photos: 1-2 only (less competition)
   - Alert field not empty (special attention)
   - PRICE ERROR or COMING SOON signals

## Ranking for Agent Calls
Sort today's call list by:
1. Fit Score (highest first, 8-10)
2. DOM (highest = most motivated)
3. Multiplier estimate (highest spread)
4. Market tier (Tier 1 first)

## Terminal Output Format
```
═══════════════════════════════════════════
BH LAND GROUP — MORNING BRIEFING
[Date]
═══════════════════════════════════════════

HOT PROSPECTS — CALL TODAY
───────────────────────────────────────────
1. [City, ST] — [County] [Acreage]ac
   Price: $[X] ($[PPA]/ac) | Fit: [X]/10
   Agent: [name] [phone]
   DOM: [X] | Photos: [X] | [flags]
   URL: [listing link]
───────────────────────────────────────────
2. [next property...]

NEW LEADS (Last 24h): [count]
TOTAL ACTIVE PROSPECTS: [count]
TODAY'S MARKET FOCUS: [tier 1 market name]

ALERTS:
- [any alert field content]
═══════════════════════════════════════════
```
