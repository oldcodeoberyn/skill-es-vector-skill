---
name: skill-router
description: "RAG-based skill router: semantic search to filter skills, reducing token usage by 90%+"
metadata:
  {
    "openclaw":
      {
        "emoji": "🔗",
        "events": ["message:received"],
        "requires": { "bins": ["python3"], "env": ["ES_URL"] },
      },
  }

# Skill Router

RAG-based dynamic skill filtering via Elasticsearch semantic_text.

Intercepts messages, does semantic search on skill descriptions,
and dynamically injects top-K relevant skill definitions into the
message content so the agent sees fresh skills every turn.

## How it works

1. On `message:received`, queries ES `openclaw-skills` index with the user's message
2. Finds the top-K most semantically relevant skills
3. Reads each skill's SKILL.md file from local directories
4. Builds a `<available_skills>` XML block with full content
5. Prepends it to `event.context.content` so the agent sees it in context
6. Also updates `openclaw.json` for future sessions

## Environment Variables

- `ES_URL` — Elasticsearch endpoint (required)
- `ES_USER` / `ES_PASSWORD` — Basic auth
- `ES_API_KEY` — API key auth (alternative to basic)
- `SKILL_ROUTER_TOP_K` — Number of skills to return (default: 5)
- `SKILL_ROUTER_MIN_SCORE` — Minimum relevance score (default: 0.5)
- `SKILL_ROUTER_AGENT` — Agent ID to update, or `*` for all (default: `*`)
- `SKILL_ROUTER_ALWAYS_INCLUDE` — Comma-separated skill names to always include
