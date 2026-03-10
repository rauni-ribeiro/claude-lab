# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Goal

Learning project for building AI agents — progressively exploring tool use, multi-turn conversations, agent loops, and multi-agent patterns using the Anthropic SDK.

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

## Rules

- Always load API keys from `.env`, never hardcode them
- Each agent or experiment lives in its own file under `agents/`
- Keep tools in `tools/` and import them into agents
- Prefer simple, readable code over clever abstractions — this is a learning repo
- Use `claude-opus-4-6` unless there's a reason to use a smaller model
- Explain every file you create and why it exists
- Tell me what each command does before running it  
- If I ask why, always answer before moving on