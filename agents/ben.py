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
import secrets
import getpass
import anthropic
from dotenv import load_dotenv


# Add project root to path so tools can be imported
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from tools.chart import generate_comparison_chart
from tools.excel import save_excel_report
from tools.memory import (
    init_collection, save_memory, search_memory,
    list_memories, delete_memory, update_memory,
    get_session_token_usage, get_current_balance,
    create_project_ticket, list_tickets, get_ticket, delete_ticket,
)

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
You have persistent memory across sessions. When past projects are shared with you as context, use them to:
- Recognize patterns in the user's decision-making
- Avoid recommending stacks that were previously rejected
- Reference similar past projects when relevant ("you evaluated something similar in X")
- Build on prior verdicts without rehashing old ground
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
    },
    {
        "name": "save_memory",
        "description": "Save a project evaluation or important decision to persistent memory",
        "input_schema": {
            "type": "object",
            "properties": {
                "text": {"type": "string", "description": "The content to save"},
                "metadata": {"type": "object", "description": "Additional context like project name and verdict"}
            },
            "required": ["text", "metadata"]
        }
    },
    {
        "name": "search_memory",
        "description": "Search past project evaluations and decisions",
        "input_schema": {
            "type": "object",
            "properties": {
                "query": {"type": "string", "description": "What to search for"}
            },
            "required": ["query"]
        }
    },
    {
        "name": "list_memories",
        "description": (
            "Return every stored memory point with its ID, text, metadata, "
            "and timestamp. Use this to audit what Ben remembers or to find "
            "a memory ID before updating or deleting it."
        ),
        "input_schema": {
            "type": "object",
            "properties": {},
            "required": []
        }
    },
    {
        "name": "delete_memory",
        "description": "Hard-delete a specific memory by its UUID. Use list_memories first to obtain the correct ID.",
        "input_schema": {
            "type": "object",
            "properties": {
                "memory_id": {
                    "type": "string",
                    "description": "UUID of the memory point to delete."
                }
            },
            "required": ["memory_id"]
        }
    },
    {
        "name": "update_memory",
        "description": (
            "Overwrite an existing memory in-place (same ID, no duplicate). "
            "Use this to correct or enrich a past record rather than saving a new one."
        ),
        "input_schema": {
            "type": "object",
            "properties": {
                "memory_id": {
                    "type": "string",
                    "description": "UUID of the memory point to update."
                },
                "new_text": {
                    "type": "string",
                    "description": "Replacement text content for the memory."
                },
                "new_metadata": {
                    "type": "object",
                    "description": "Replacement metadata (project_name, verdict, etc.)."
                }
            },
            "required": ["memory_id", "new_text", "new_metadata"]
        }
    },
    {
        "name": "get_session_token_usage",
        "description": (
            "Calculate the exact dollar cost of this session using real "
            "claude-sonnet-4-6 pricing ($3/M input, $15/M output). "
            "Pass the raw token counts; returns a cost breakdown."
        ),
        "input_schema": {
            "type": "object",
            "properties": {
                "input_tokens":  {"type": "integer", "description": "Total input tokens consumed this session."},
                "output_tokens": {"type": "integer", "description": "Total output tokens generated this session."}
            },
            "required": ["input_tokens", "output_tokens"]
        }
    },
    {
        "name": "get_current_balance",
        "description": (
            "Return the company balance and operating budget remaining after "
            "subtracting this session's spend. Values are read from COMPANY_BALANCE "
            "and OPERATING_BUDGET in .env."
        ),
        "input_schema": {
            "type": "object",
            "properties": {
                "spent": {
                    "type": "number",
                    "description": "Total USD spent in this session (from get_session_token_usage)."
                }
            },
            "required": ["spent"]
        }
    },
    {
        "name": "create_project_ticket",
        "description": (
            "Save a structured approved-project ticket to "
            "./outputs/tickets/{project_name}.json. "
            "Call this when a project receives an APPROVED verdict. "
            "Local file only — no Notion/Linear/GitHub integration yet."
        ),
        "input_schema": {
            "type": "object",
            "properties": {
                "project_name": {
                    "type": "string",
                    "description": "Short identifier used as the filename."
                },
                "verdict": {
                    "type": "string",
                    "enum": ["APPROVED", "NOT APPROVED", "NEEDS REVIEW"],
                    "description": "Ben's final verdict."
                },
                "stack": {
                    "type": "array",
                    "description": "List of stack option names selected or recommended.",
                    "items": {"type": "string"}
                },
                "estimated_cost": {
                    "type": "number",
                    "description": "Estimated monthly cost in USD (post-buffer)."
                },
                "notes": {
                    "type": "string",
                    "description": "Ben's one-paragraph rationale or key caveats."
                }
            },
            "required": ["project_name", "verdict", "stack", "estimated_cost", "notes"]
        }
    },
    {
        "name": "list_tickets",
        "description": "List all saved project tickets in outputs/tickets/. Use this to review what has been approved or decided.",
        "input_schema": {
            "type": "object",
            "properties": {},
            "required": []
        }
    },
    {
        "name": "get_ticket",
        "description": "Retrieve a single project ticket by project name.",
        "input_schema": {
            "type": "object",
            "properties": {
                "project_name": {
                    "type": "string",
                    "description": "The project name used when the ticket was created."
                }
            },
            "required": ["project_name"]
        }
    },
    {
        "name": "delete_ticket",
        "description": "Permanently delete a project ticket by project name. Use for test cleanup only.",
        "input_schema": {
            "type": "object",
            "properties": {
                "project_name": {
                    "type": "string",
                    "description": "The project name of the ticket to delete."
                }
            },
            "required": ["project_name"]
        }
    }
]


# ── Tool executor ──────────────────────────────────────────────────────────────

def get_ben_response(message: str) -> str:
    init_collection()
    api_client = anthropic.Anthropic(api_key=os.getenv("ANTHROPIC_API_KEY"))
    tracker = CostTracker()
    messages = []

    response = api_client.messages.create(
        model=MODEL,
        system=SYSTEM,
        messages=[{"role": "user", "content": message}],
        tools=TOOLS,
        max_tokens=2048,
    )
    return response.content[0].text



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
            memory_text = (
                f"Project: {inputs['project_name']} | "
                f"Verdict: {inputs['verdict']} | "
                f"Reason: {inputs['verdict_reason']} | "
                f"Recommendation: {inputs['recommendation']}"
            )
            save_memory(memory_text, {
                "project_name": inputs["project_name"],
                "verdict": inputs["verdict"],
                "verdict_reason": inputs["verdict_reason"],
                "type": "project_analysis",
            })
            return f"Excel report saved: {path}"

        elif name == "save_memory":
            save_memory(inputs["text"], inputs["metadata"])
            return "Memory saved."

        elif name == "search_memory":
            results = search_memory(inputs["query"])
            if not results:
                return "No relevant memories found."
            lines = "\n".join(
                f"- [{m.get('project_name') or 'system'}] {m.get('verdict', '')} — {m.get('verdict_reason', m.get('text', ''))}"
                for m in results
            )
            return f"Found {len(results)} memory/memories:\n{lines}"

        elif name == "list_memories":
            records = list_memories()
            if not records:
                return "No memories stored yet."
            lines = "\n".join(
                f"- id={r['id']} | {r['payload']}"
                for r in records
            )
            return f"{len(records)} memory/memories stored:\n{lines}"

        elif name == "delete_memory":
            return delete_memory(inputs["memory_id"])

        elif name == "update_memory":
            return update_memory(
                memory_id=inputs["memory_id"],
                new_text=inputs["new_text"],
                new_metadata=inputs["new_metadata"],
            )

        elif name == "get_session_token_usage":
            result = get_session_token_usage(
                input_tokens=inputs["input_tokens"],
                output_tokens=inputs["output_tokens"],
            )
            return json.dumps(result)

        elif name == "get_current_balance":
            result = get_current_balance(spent=inputs["spent"])
            return json.dumps(result)

        elif name == "create_project_ticket":
            path = create_project_ticket(
                project_name=inputs["project_name"],
                verdict=inputs["verdict"],
                stack=inputs["stack"],
                estimated_cost=inputs["estimated_cost"],
                notes=inputs["notes"],
            )
            return f"Project ticket saved: {path}"

        elif name == "list_tickets":
            tickets = list_tickets()
            if not tickets:
                return "No tickets found."
            lines = "\n".join(
                f"- [{t.get('project_name', '?')}] {t.get('verdict', '')} | "
                f"est. ${t.get('estimated_cost_usd', 0):.2f}/mo | {t.get('created_at', '')[:10]}"
                for t in tickets
            )
            return f"{len(tickets)} ticket(s):\n{lines}"

        elif name == "get_ticket":
            ticket = get_ticket(inputs["project_name"])
            return json.dumps(ticket, indent=2)

        elif name == "delete_ticket":
            return delete_ticket(inputs["project_name"])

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


# ── Password gate ──────────────────────────────────────────────────────────────
def _authenticate():
    """
    Prompt for password without echoing it to the terminal.
    Compares against BEN_PASSWORD from .env using a timing-safe digest.
    Returns True if correct, False otherwise.
    """
    expected = os.getenv("BEN_PASSWORD", "")
    if not expected:
        print(
            "\n  Hey — make sure to set up a password for Ben before you use him.\n"
            "  Ben knows your projects, your budgets, and your decisions.\n"
            "  That's not something that should be open to whoever happens to be\n"
            "  sitting at your keyboard. Set BEN_PASSWORD in your .env file,\n"
            "  then come back.\n"
        )
        return False
    entered = getpass.getpass("  Password: ")
    return secrets.compare_digest(entered.strip(), expected.strip())


# ── Agent loop ─────────────────────────────────────────────────────────────────


def run_ben():
    init_collection()
    api_client = anthropic.Anthropic(api_key=os.getenv("ANTHROPIC_API_KEY"))
    tracker    = CostTracker()
    messages   = []

    print("\n" + "═" * 60)
    print("  BEN — Chief FinOps Counselor & Tech Architect")
    print("  Company balance: $5.00  |  Operating budget: $3.00")
    print("  Model: claude-sonnet-4-6  |  Session starts fresh")
    print("═" * 60)

    if not _authenticate():
        print("\n  Access denied.\n")
        return

    # Ask Ben to generate a personalised welcome for Rauni
    welcome_response = api_client.messages.create(
        model=MODEL,
        system=SYSTEM,
        messages=[{
            "role": "user",
            "content": (
                "Rauni just authenticated and is starting a new session. "
                "Give her a short, personal welcome — one or two sentences, "
                "in your own voice. No questions, no agenda yet. Just open the door."
            )
        }],
        max_tokens=120,
    )
    tracker.add(welcome_response.usage)
    welcome_text = "".join(
        b.text for b in welcome_response.content if b.type == "text"
    )
    print(f"\nBen: {welcome_text}\n")
    print("  Type your project idea. Type 'exit' to quit.\n")

    # Seed conversation history with the welcome exchange so Ben has context
    messages.append({"role": "user",      "content": "Rauni just authenticated."})
    messages.append({"role": "assistant", "content": welcome_response.content})
    messages.append({"role": "user",      "content": "Ready."})

    while True:
        # ── Inner agent loop: call API until end_turn ──────────────────
        while True:
            response = api_client.messages.create(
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

        memories = search_memory(user_input)
        if memories:
            memory_lines = "\n".join(
                f"- [{m.get('project_name') or 'system'}] {m.get('verdict', '')} — {m.get('verdict_reason', m.get('text', ''))}"
                for m in memories
            )
            user_input = f"[MEMORY — relevant past projects:]\n{memory_lines}\n\n[User message:]\n{user_input}"

        messages.append({
            "role":    "user",
            "content": user_input,
        })


if __name__ == "__main__":
    run_ben()
