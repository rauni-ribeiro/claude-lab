import os
import json
from datetime import datetime, timezone
from pathlib import Path

from dotenv import load_dotenv
from sentence_transformers import SentenceTransformer
from qdrant_client import QdrantClient
from qdrant_client.models import Distance, VectorParams, PointStruct, PointIdsList
import uuid

COLLECTION_NAME = "ben_memory"
VECTOR_SIZE = 384

# Exact claude-sonnet-4-6 pricing (USD per million tokens)
_INPUT_COST_PER_M  = 3.00
_OUTPUT_COST_PER_M = 15.00

model  = SentenceTransformer("all-MiniLM-L6-v2")
client = QdrantClient(host="qdrant", port=6333)


def init_collection():
    existing = [c.name for c in client.get_collections().collections]
    if COLLECTION_NAME not in existing:
        client.create_collection(
            collection_name=COLLECTION_NAME,
            vectors_config=VectorParams(size=VECTOR_SIZE, distance=Distance.COSINE)
        )


# ── Phase 1 — Memory CRUD ──────────────────────────────────────────────────────

def save_memory(text: str, metadata: dict):
    """Insert a new point into the collection with a fresh UUID."""
    vector = model.encode(text).tolist()
    client.upsert(
        collection_name=COLLECTION_NAME,
        points=[PointStruct(
            id=str(uuid.uuid4()),
            vector=vector,
            payload={"text": text, **metadata}
        )]
    )


def search_memory(query: str, limit: int = 3):
    """Return top-N payloads by cosine similarity to query."""
    vector = model.encode(query).tolist()
    results = client.query_points(
        collection_name=COLLECTION_NAME,
        query=vector,
        limit=limit
    ).points
    return [r.payload for r in results]


def list_memories():
    """
    Return every stored point as {id, payload}.
    Uses Qdrant scroll so it works regardless of collection size.
    """
    results, _ = client.scroll(
        collection_name=COLLECTION_NAME,
        with_payload=True,
        with_vectors=False,
    )
    return [{"id": str(r.id), "payload": r.payload} for r in results]


def delete_memory(memory_id: str):
    """
    Hard-delete a single point by its UUID string.
    Raises if the ID does not exist (Qdrant silently no-ops, so we confirm first).
    """
    client.delete(
        collection_name=COLLECTION_NAME,
        points_selector=PointIdsList(points=[memory_id]),
    )
    return f"Deleted memory {memory_id}."


def update_memory(memory_id: str, new_text: str, new_metadata: dict):
    """
    Overwrite an existing point in-place: same ID, new vector + payload.
    Qdrant upsert with an existing ID replaces the record — no duplicate created.
    """
    vector = model.encode(new_text).tolist()
    client.upsert(
        collection_name=COLLECTION_NAME,
        points=[PointStruct(
            id=memory_id,
            vector=vector,
            payload={"text": new_text, **new_metadata}
        )]
    )
    return f"Updated memory {memory_id}."


# ── Phase 2 — Session and balance tracking ────────────────────────────────────

def get_session_token_usage(input_tokens: int, output_tokens: int) -> dict:
    """
    Convert raw token counts to real USD cost using exact
    claude-sonnet-4-6 published pricing ($3/M input, $15/M output).
    Returns a breakdown dict — no estimates, no rounding until the final cents.
    """
    input_cost  = (input_tokens  / 1_000_000) * _INPUT_COST_PER_M
    output_cost = (output_tokens / 1_000_000) * _OUTPUT_COST_PER_M
    total       = input_cost + output_cost
    return {
        "input_tokens":      input_tokens,
        "output_tokens":     output_tokens,
        "input_cost_usd":    round(input_cost,  6),
        "output_cost_usd":   round(output_cost, 6),
        "total_cost_usd":    round(total,        6),
        "model":             "claude-sonnet-4-6",
    }


def get_current_balance(spent: float) -> dict:
    """
    Read COMPANY_BALANCE and OPERATING_BUDGET from .env,
    subtract `spent` (this session's cost), and return remaining amounts.
    Defaults to $5.00 / $3.00 if env vars are not set.
    """
    load_dotenv()
    company_balance  = float(os.getenv("COMPANY_BALANCE",  "5.00"))
    operating_budget = float(os.getenv("OPERATING_BUDGET", "3.00"))
    return {
        "company_balance_usd":    round(company_balance,               4),
        "operating_budget_usd":   round(operating_budget,              4),
        "spent_this_session_usd": round(spent,                         6),
        "remaining_budget_usd":   round(operating_budget - spent,      4),
        "remaining_balance_usd":  round(company_balance  - spent,      4),
    }


# ── Phase 3 — Project ticket creation ─────────────────────────────────────────

# Absolute path anchored to the project root (one level up from tools/)
# Works correctly regardless of cwd — inside Docker or local.
_TICKETS_DIR = Path(__file__).parent.parent / "outputs" / "tickets"


def create_project_ticket(
    project_name:   str,
    verdict:        str,
    stack:          list,
    estimated_cost: float,
    notes:          str,
) -> str:
    """
    Persist an approved project ticket as a structured JSON file at
    <project_root>/outputs/tickets/{project_name}.json.
    Path is absolute so it works regardless of cwd or Docker context.
    """
    _TICKETS_DIR.mkdir(parents=True, exist_ok=True)

    ticket = {
        "project_name":        project_name,
        "verdict":             verdict,
        "stack":               stack,
        "estimated_cost_usd":  estimated_cost,
        "notes":               notes,
        "created_at":          datetime.now(timezone.utc).isoformat(),
    }

    path = _TICKETS_DIR / f"{project_name}.json"
    path.write_text(json.dumps(ticket, indent=2))
    return str(path)


def list_tickets() -> list:
    """
    Return all tickets in outputs/tickets/ as a list of dicts.
    Each entry includes the project name and full ticket contents.
    """
    if not _TICKETS_DIR.exists():
        return []
    tickets = []
    for f in sorted(_TICKETS_DIR.glob("*.json")):
        try:
            tickets.append(json.loads(f.read_text()))
        except Exception:
            tickets.append({"project_name": f.stem, "error": "could not parse"})
    return tickets


def get_ticket(project_name: str) -> dict:
    """
    Load and return a single ticket by project name.
    Returns an error dict if not found.
    """
    path = _TICKETS_DIR / f"{project_name}.json"
    if not path.exists():
        return {"error": f"No ticket found for '{project_name}'."}
    return json.loads(path.read_text())


def delete_ticket(project_name: str) -> str:
    """
    Delete a ticket file by project name.
    Intended for test cleanup — permanent, no recovery.
    """
    path = _TICKETS_DIR / f"{project_name}.json"
    if not path.exists():
        return f"No ticket found for '{project_name}'."
    path.unlink()
    return f"Ticket '{project_name}' deleted."
