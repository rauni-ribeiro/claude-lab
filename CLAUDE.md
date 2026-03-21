# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Company

**Saveno Labs** — AI agent lab built on cost-optimization and brutal honesty.
Motto: big ambitions, tiny budget, zero tolerance for waste.

## Products

- **Ben** — FinOps Counselor & Tech Architect agent (`agents/ben.py`)

## Goal

Build production-quality AI agents progressively — exploring tool use, multi-turn conversations, agent loops, and multi-agent patterns using the Anthropic SDK.

## Stack

- Python 3.11+
- `anthropic` — Anthropic SDK for Claude API
- `python-dotenv` — environment variable management
- Model: `claude-opus-4-6` (default)

## Setup

```bash
python -m venv venv
venv\Scripts\activate
pip install -r requirements.txt
```

## Running

```bash
python main.py
```

## Environment

Copy `.env.example` to `.env` and set:

```
ANTHROPIC_API_KEY=sk-...
```

## Working Directory

Always `cd D:\AIlab` at the start of every session before running any commands.

## Rules

- Always load API keys from `.env`, never hardcode them
- Each agent or experiment lives in its own file under `agents/`
- Keep tools in `tools/` and import them into agents
- Prefer simple, readable code over clever abstractions — this is a learning repo
- Ben runs on `claude-sonnet-4-6` — cost-optimized by design. Use Opus only if there's a strong reason
- Always think about token cost before adding API calls — this is Dime Labs, not Big Tech
- Explain every file you create and why it exists
- Tell me what each command does before running it  
- If I ask why, always answer before moving on