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
---

# Skill Router

RAG-based dynamic skill filtering via Elasticsearch semantic_text.

Intercepts messages, does semantic search on skill descriptions,
and dynamically filters to only top-K relevant skills.
