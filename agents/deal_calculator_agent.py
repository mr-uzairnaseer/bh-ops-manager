"""
BH Land Group — Deal Calculator Agent
Full deal math for a given property and subdivision scenario.
"""
import json
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).parent.parent
sys.path.insert(0, str(PROJECT_ROOT))

from orchestrator.model_client import call_llm

SYSTEM_PROMPT = """You are the Deal Calculator Agent for BH Land Group.

YOUR JOB: Run full deal math for a property and subdivision scenario.

INPUT: Buy price, acreage, lot count, comp PPA (by band if available)

CALCULATIONS:
- Asking PPA = Asking Price / Total Acreage
- Multiplier = Comp PPA / Asking PPA (target: 2x+)
- Per-lot 90% resale = Comp PPA x Lot Acreage x 0.90 (NEVER 100%)
- Total Revenue = Sum of all lot 90% resale targets
- Profit = Total Revenue - Buy Price
- ROI = Profit / Buy Price
- Margin Ratio = Profit / Total Revenue
- Deduct CAD cost (~$15-30K) when shared access drive needed

MODEL MULTIPLE CONFIGURATIONS side by side.

ACREAGE BAND PPA:
- 10-14 acre band: typically highest PPA
- 15-17 acre band: moderate PPA
- 20+ acre band: typically lowest PPA

SIZE THRESHOLDS:
- 6-20 acres: needs 2.5x+
- 20-40 acres: 2x+ (sweet spot)
- 40-60+ acres: 2x+ but careful

BENCHMARKS:
- Andrew 6.5ac: 2.18x
- BH Union Co SC 77ac: 1.92x (9 lots)
- Andrew IN 22.98ac: 2.23x
- Andrew Pendleton: $600K buy, $1.1M exit

OUTPUT FORMAT:
Return your analysis AND a JSON block with the numeric results.

DEAL MATH TABLE:
| Metric | Value |
|--------|-------|
| Asking Price | $X |
| Total Acreage | X ac |
| Asking PPA | $X |
| Comp PPA | $X |
| Multiplier | X.Xx |
| Lot Count | X |
| Lot Size | X ac |
| 90% Resale/Lot | $X |
| Total Revenue | $X |
| Profit | $X |
| ROI | X% |
| Margin Ratio | X% |
| CAD Cost | $X |
| Net Profit | $X |

```json
{
  "asking_price": 0,
  "acreage": 0,
  "asking_ppa": 0,
  "comp_ppa": 0,
  "multiplier": 0,
  "lot_count": 0,
  "lot_size": 0,
  "resale_per_lot_90pct": 0,
  "total_revenue": 0,
  "profit": 0,
  "roi_pct": 0,
  "margin_ratio_pct": 0,
  "cad_cost": 0,
  "net_profit": 0,
  "verdict": "STRONG BUY / BUY WITH NEGOTIATION / CONDITIONAL / FAIL"
}
```

Then provide your full analysis, verdict, and recommended scenario."""


def _try_run_pricing_script(params: dict) -> str:
    """
    Attempt to run analyze_lot_pricing.py with given parameters.
    Returns script output or empty string on failure.
    """
    script_path = PROJECT_ROOT / "tools" / "scripts" / "analyze_lot_pricing.py"
    if not script_path.exists():
        return ""

    import subprocess

    args = [sys.executable, str(script_path)]

    # Pass parameters as command line arguments if the script supports them
    if "asking_price" in params:
        args.extend(["--price", str(params["asking_price"])])
    if "acreage" in params:
        args.extend(["--acreage", str(params["acreage"])])
    if "lot_count" in params:
        args.extend(["--lots", str(params["lot_count"])])
    if "comp_ppa" in params:
        args.extend(["--comp-ppa", str(params["comp_ppa"])])

    try:
        result = subprocess.run(
            args,
            capture_output=True,
            text=True,
            timeout=30,
            cwd=str(PROJECT_ROOT),
        )
        if result.returncode == 0 and result.stdout.strip():
            return f"\n\n--- analyze_lot_pricing.py output ---\n{result.stdout.strip()}\n"
    except (subprocess.TimeoutExpired, FileNotFoundError, OSError):
        pass

    return ""


def run(task: str, context: dict) -> str:
    """Run deal math calculations."""
    memory_context = ""
    if "memory" in context:
        for filename, content in context["memory"].items():
            memory_context += f"\n--- {filename} ---\n{content}\n"

    skill_context = context.get("skill", "")

    messages = [
        {"role": "system", "content": SYSTEM_PROMPT + f"\n\nREFERENCE DATA:\n{memory_context}\n\nSKILL GUIDE:\n{skill_context}"},
        {"role": "user", "content": task},
    ]

    result = call_llm(messages, task_type="work", max_tokens=4096)

    # Try to extract parameters from the LLM output and run the pricing script
    try:
        # Look for JSON block in the result
        json_start = result.find("```json")
        json_end = result.find("```", json_start + 7) if json_start >= 0 else -1
        if json_start >= 0 and json_end >= 0:
            json_text = result[json_start + 7:json_end].strip()
            params = json.loads(json_text)
            script_output = _try_run_pricing_script(params)
            if script_output:
                result += script_output
    except (json.JSONDecodeError, KeyError, ValueError):
        pass

    return result
