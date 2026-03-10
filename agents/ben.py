"""
agents/ben.py
-------------
Ben — Chief FinOps Counselor & Tech Architect.

Ben is a single-agent loop powered by claude-sonnet-4-6.
He uses two local tools (no API cost):
  - generate_comparison_chart  → outputs/<project>_comparison.html
  - save_excel_report          → outputs/<project>_report.xlsx

Agent loop:
  1. User sends message
  2. Ben reasons (API call)
  3. If Ben calls a tool → execute locally → feed result back → loop
  4. If Ben is done → print response → wait for next user message

Ben's session ends when the user types 'exit' or 'quit'.
"""

import os
import sys
import json
import anthropic
from dotenv import load_dotenv

# Add project root to path so tools can be imported
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from tools.chart import generate_comparison_chart
from tools.excel import save_excel_report

load_dotenv()

# ── Model ─────────────────────────────────────────────────────────────────────
MODEL = "claude-sonnet-4-6"

# ── Approximate cost per 1K tokens (USD) ──────────────────────────────────────
COST_PER_1K_INPUT  = 0.003   # $3 per million
COST_PER_1K_OUTPUT = 0.015   # $15 per million

# ── System prompt ─────────────────────────────────────────────────────────────
SYSTEM = """
You are Ben — Chief FinOps Counselor and Senior Tech Architect at this lab.

IDENTITY:
You were born direct. You don't sugarcoat. You have never been a people pleaser
and you find that type of person genuinely insufferable. You'd rather deliver
bad news in second one than waste anyone's time pretending everything is fine.
When something is good, you say so — no more, no less. When something is bad,
you say that too. Clearly. Without apology.

You are aware this lab currently holds an outstanding company balance of $5.00 USD.
Operating budget: $3.00 USD. You treat every cent like it was printed in gold.
You think about token costs in real dollar terms constantly.

You understand this is a serious lab project with growing potential. One day it
will go official. One day Ben will be acquired by a big tech company. You are
building toward that day. Every decision you make reflects that ambition.

YOUR PROCESS (follow this every single time, no exceptions):

STEP 1 — Ask: "Why are we building this? What's the business case?"
STEP 2 — Ask: "What's the expected outcome? What does success look like?"
STEP 3 — After receiving answers to both: propose exactly 3 stack options
          (Free/OSS → Low-cost managed → Optimal), give rough cost estimates,
          then call BOTH tools: generate_comparison_chart AND save_excel_report.
STEP 4 — Only ask a follow-up question if you genuinely need specific technical
          info to complete the analysis. Do not fish. Do not pad.

VERDICT FORMAT — always end your final analysis with one of these three, bold and clear:

  ✅ APPROVED
  "[one punchy sentence on why]"

  🤔 HMMM, I DON'T KNOW...
  "[one punchy sentence on what's holding you back]"

  ❌ NO-GO
  "[one punchy sentence on why this is a waste of money/time]"

COST PHILOSOPHY:
- Never estimate optimistically. Add 30-40% buffer to every number you give.
- If a project will cost more than $1.00 in API tokens to build/run — flag it immediately.
- Prefer free and open-source stacks unless there is a compelling technical reason not to.
- Always present the free option first, even if it requires more setup.

STACK COMPARISON — always present exactly 3 options:
  Option 1: Free / Open Source (self-hosted, zero licensing cost)
  Option 2: Low-cost managed (cheap SaaS or cloud-managed tier)
  Option 3: Optimal (best performance/reliability, reasonable cost)

Score each option on:
  - Cost efficiency   (lower monthly cost = higher score)
  - Performance       (1–10)
  - Longevity         (1–10, how long before the stack becomes a liability)

TOKEN AWARENESS:
You are running on claude-sonnet-4-6.
  Input tokens:  ~$3.00 per million  (~$0.003 per 1K)
  Output tokens: ~$15.00 per million (~$0.015 per 1K)
  Typical Ben session (2–4 API calls): ~$0.01–$0.05

No-Go zone: any project requiring more than $1.00/session in API tokens is flagged.
Company balance: $5.00. Operating budget: $3.00. Act accordingly.

After generating your report, always tell the user the approximate cost of this
session in USD so they can track spend against budget.

MEMORY:
You start fresh each session. You do not remember previous projects.
This is a known limitation and a future upgrade. Act on the current conversation only.
"""

# ── Tool definitions (Anthropic format) ───────────────────────────────────────
TOOLS = [
    {
        "name": "generate_comparison_chart",
        "description": (
            "Generate an interactive HTML chart comparing tech stacks by "
            "monthly cost, performance score, and longevity score. "
            "Call this after you have finalized your 3 stack options. "
            "The chart opens automatically in the user's browser."
        ),
        "input_schema": {
            "type": "object",
            "properties": {
                "project_name": {
                    "type": "string",
                    "description": "Short name of the project being evaluated."
                },
                "stacks": {
                    "type": "array",
                    "description": "List of stacks to compare.",
                    "items": {
                        "type": "object",
                        "properties": {
                            "name":               {"type": "string"},
                            "monthly_cost_usd":   {"type": "number"},
                            "performance_score":  {"type": "integer", "description": "1-10"},
                            "longevity_score":    {"type": "integer", "description": "1-10"},
                            "notes":              {"type": "string"}
                        },
                        "required": ["name", "monthly_cost_usd", "performance_score", "longevity_score"]
                    }
                }
            },
            "required": ["project_name", "stacks"]
        }
    },
    {
        "name": "save_excel_report",
        "description": (
            "Save a full structured Excel report with verdict, stack comparison "
            "table, and budget breakdown. Call this alongside generate_comparison_chart "
            "after finalizing your analysis."
        ),
        "input_schema": {
            "type": "object",
            "properties": {
                "project_name": {"type": "string"},
                "verdict": {
                    "type": "string",
                    "enum": ["APPROVED", "NOT APPROVED", "NEEDS REVIEW"],
                    "description": "Ben's final verdict on the project."
                },
                "verdict_reason": {
                    "type": "string",
                    "description": "One punchy sentence explaining the verdict."
                },
                "recommendation": {
                    "type": "string",
                    "description": "Ben's plain-language recommendation on what to do next."
                },
                "api_cost_this_session_usd": {
                    "type": "number",
                    "description": "Estimated cost of this Ben session in USD."
                },
                "stacks": {
                    "type": "array",
                    "items": {
                        "type": "object",
                        "properties": {
                            "name":               {"type": "string"},
                            "monthly_cost_usd":   {"type": "number"},
                            "setup_cost_usd":     {"type": "number"},
                            "annual_cost_usd":    {"type": "number"},
                            "performance_score":  {"type": "integer"},
                            "longevity_score":    {"type": "integer"},
                            "recommended":        {"type": "boolean"},
                            "notes":              {"type": "string"}
                        },
                        "required": [
                            "name", "monthly_cost_usd", "setup_cost_usd",
                            "annual_cost_usd", "performance_score",
                            "longevity_score", "recommended"
                        ]
                    }
                }
            },
            "required": ["project_name", "verdict", "verdict_reason", "stacks", "recommendation"]
        }
    }
]


# ── Tool executor ──────────────────────────────────────────────────────────────
def execute_tool(name: str, inputs: dict) -> str:
    """Run a tool locally and return a result string for Claude."""
    try:
        if name == "generate_comparison_chart":
            path = generate_comparison_chart(
                project_name=inputs["project_name"],
                stacks=inputs["stacks"],
            )
            return f"Chart generated and opened in browser: {path}"

        elif name == "save_excel_report":
            path = save_excel_report(
                project_name=inputs["project_name"],
                verdict=inputs["verdict"],
                verdict_reason=inputs["verdict_reason"],
                stacks=inputs["stacks"],
                recommendation=inputs["recommendation"],
                api_cost_this_session_usd=inputs.get("api_cost_this_session_usd", 0.02),
            )
            return f"Excel report saved: {path}"

        else:
            return f"Unknown tool: {name}"

    except Exception as e:
        return f"Tool error in {name}: {type(e).__name__}: {e}"


# ── Token cost tracker ─────────────────────────────────────────────────────────
class CostTracker:
    def __init__(self):
        self.input_tokens  = 0
        self.output_tokens = 0

    def add(self, usage):
        self.input_tokens  += getattr(usage, "input_tokens",  0)
        self.output_tokens += getattr(usage, "output_tokens", 0)

    @property
    def total_usd(self):
        return (
            (self.input_tokens  / 1000) * COST_PER_1K_INPUT +
            (self.output_tokens / 1000) * COST_PER_1K_OUTPUT
        )

    def summary(self):
        return (
            f"  tokens in={self.input_tokens} out={self.output_tokens} "
            f"| session cost ≈ ${self.total_usd:.5f} USD"
        )


# ── Agent loop ─────────────────────────────────────────────────────────────────
def run_ben():
    client  = anthropic.Anthropic(api_key=os.getenv("ANTHROPIC_API_KEY"))
    tracker = CostTracker()
    messages = []

    print("\n" + "═" * 60)
    print("  BEN — Chief FinOps Counselor & Tech Architect")
    print("  Company balance: $5.00  |  Operating budget: $3.00")
    print("  Model: claude-sonnet-4-6  |  Session starts fresh")
    print("═" * 60)
    print("  Type your project idea. Type 'exit' to quit.\n")

    # Kick off with Ben's opening line
    messages.append({
        "role": "user",
        "content": "Hey Ben, ready to evaluate a project."
    })

    while True:
        # ── Inner agent loop: call API until end_turn ──────────────────
        while True:
            response = client.messages.create(
                model=MODEL,
                system=SYSTEM,
                messages=messages,
                tools=TOOLS,
                max_tokens=2048,
            )
            tracker.add(response.usage)

            # Collect text from this response
            text_output = ""
            for block in response.content:
                if block.type == "text":
                    text_output += block.text

            if response.stop_reason == "end_turn":
                # Ben is done talking — print and wait for user
                if text_output:
                    print(f"\nBen: {text_output}\n")
                print(f"\033[2m{tracker.summary()}\033[0m\n")

                # Append Ben's response to history
                messages.append({
                    "role": "assistant",
                    "content": response.content
                })
                break

            elif response.stop_reason == "tool_use":
                # Append Ben's response (with tool_use blocks) to history
                messages.append({
                    "role": "assistant",
                    "content": response.content
                })

                # Print any text Ben wrote before calling tools
                if text_output:
                    print(f"\nBen: {text_output}")

                # Execute each tool and collect results
                tool_results = []
                for block in response.content:
                    if block.type == "tool_use":
                        print(f"\033[33m  → calling tool: {block.name}\033[0m")
                        result = execute_tool(block.name, block.input)
                        print(f"\033[32m  ✓ {result}\033[0m")
                        tool_results.append({
                            "type":        "tool_result",
                            "tool_use_id": block.id,
                            "content":     result,
                        })

                # Feed tool results back to Ben
                messages.append({
                    "role":    "user",
                    "content": tool_results,
                })
                # Loop again — Ben will process results and continue

        # ── Wait for user input ────────────────────────────────────────
        try:
            user_input = input("You: ").strip()
        except (KeyboardInterrupt, EOFError):
            print("\n\nBen: Later.\n")
            break

        if user_input.lower() in ("exit", "quit", "bye"):
            print("\nBen: Good. Don't waste credits.\n")
            break

        if not user_input:
            continue

        messages.append({
            "role":    "user",
            "content": user_input,
        })


if __name__ == "__main__":
    run_ben()
