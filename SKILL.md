---
name: es-vector-skill
description: >
  Elasticsearch semantic vector search skill with RAG-based skill routing.
  Part 1: Index management, document CRUD, and semantic search powered by
  semantic_text with managed inference endpoints.
  Part 2: Skill Router hook that intercepts messages, does semantic search
  on skill descriptions, and dynamically filters to only top-K relevant
  skills — reducing token usage by 90%+.
  Use when user asks about vector search, semantic search, RAG, document
  similarity, skill routing optimization, or managing ES semantic indexes.
---

# Elasticsearch Vector Skill + Skill Router

Two capabilities in one skill:
1. **ES Vector CRUD** — manage semantic_text indexes, documents, and search
2. **Skill Router** — RAG-based dynamic skill filtering to slash token costs

## Architecture

```
┌──────────────────────────────────────────────────────────┐
│                    Without Router                         │
│  User Msg → [All 50+ skills injected] → LLM (4800 tok)  │
└──────────────────────────────────────────────────────────┘

┌──────────────────────────────────────────────────────────┐
│                    With Skill Router                      │
│  User Msg                                                │
│    ↓                                                     │
│  [message:received hook] skill-router                     │
│    ↓                                                     │
│  ES semantic search (semantic_text, auto-embedding)       │
│    ↓                                                     │
│  Top-5 skills → write config → SIGUSR1 hot-reload        │
│    ↓                                                     │
│  LLM receives only 5 skills (~108 tok)                   │
│  💰 Token savings: 90%+                                  │
└──────────────────────────────────────────────────────────┘
```

**Key advantage over COS vectors version:**
- No external embedding API (OpenAI/Ollama) — ES handles embedding
- No separate build step — just index documents
- Single ES search call replaces embedding + vector query

---

## Part 1: ES Vector CRUD

### Prerequisites

```bash
pip3 install elasticsearch pyyaml
```

### Connection (env vars or CLI flags)

| Env Variable   | CLI Flag     |
|----------------|-------------|
| `ES_URL`       | `--url`     |
| `ES_API_KEY`   | `--api-key` |
| `ES_USER`      | `--user`    |
| `ES_PASSWORD`  | `--password`|

### Scripts

| Script               | Purpose                              |
|----------------------|--------------------------------------|
| `create_index.py`    | Create index with semantic_text      |
| `delete_index.py`    | Delete index                         |
| `list_indexes.py`    | List indices                         |
| `get_index.py`       | Get index mapping/settings/stats     |
| `index_document.py`  | Index single/bulk documents          |
| `get_document.py`    | Get documents by ID                  |
| `delete_document.py` | Delete by ID or query                |
| `list_documents.py`  | List documents                       |
| `search.py`          | Semantic search                      |
| `index_skills.py`    | Scan & index all SKILL.md files      |
| `retrieve_skills.py` | Find relevant skills for a query     |

All scripts accept `--url`, `--api-key`/`--user`/`--password`, `--index`.

### Quick Start

```bash
export ES_URL="https://your-cluster:9243"
export ES_USER="elastic"
export ES_PASSWORD="xxx"

S="$HOME/.openclaw/workspace/skills/es-vector-skill/scripts"

# Create index
python3 $S/create_index.py --index my-docs

# Index documents
python3 $S/index_document.py --index my-docs --id d1 --content "Elasticsearch is a search engine"

# Semantic search
python3 $S/search.py --index my-docs --query "how does full-text search work" --top-k 3
```

---

## Part 2: Skill Router Setup

### Step 1: Create the skill index

```bash
S="$HOME/.openclaw/workspace/skills/es-vector-skill/scripts"
export ES_URL="https://your-cluster:9243"
export ES_USER="elastic"
export ES_PASSWORD="xxx"

# Create index and index all installed skills
python3 $S/index_skills.py --index openclaw-skills --recreate
```

Output:
```
Found 45 skills
Created index: openclaw-skills
{"success": true, "indexed": 45, "errors": 0}
```

### Step 2: Test retrieval

```bash
python3 $S/retrieve_skills.py "帮我查天气" --top-k 3
# Expected: weather  score=2.14

python3 $S/retrieve_skills.py "查看 GitHub 代码仓库" --top-k 5 --json
# Expected: [{"name": "github", "score": 2.31}, ...]
```

### Step 3: Enable the hook

```bash
# Register hook directory
openclaw plugins install -l ~/.openclaw/workspace/skills/es-vector-skill/hooks/skill-router

# Enable and restart
openclaw hooks enable skill-router
openclaw gateway restart
```

### Step 4: Verify

Send a test message and check logs:
```
[skill-router] Query: "帮我查天气" → Skills: [weather, ...] (scores: weather:2.14)
[skill-router] Sent SIGUSR1 to gateway (PID 12345)
```

### Environment Variables

The hook reads these env vars:

| Variable                       | Default | Description                           |
|-------------------------------|---------|---------------------------------------|
| `ES_URL`                       | —       | Elasticsearch URL (required)          |
| `ES_USER`                      | —       | ES username                           |
| `ES_PASSWORD`                  | —       | ES password                           |
| `ES_API_KEY`                   | —       | ES API key (alternative to user/pass) |
| `SKILL_ROUTER_TOP_K`          | `5`     | Number of skills to keep              |
| `SKILL_ROUTER_MIN_SCORE`      | `0.5`   | Minimum relevance score               |
| `SKILL_ROUTER_AGENT`          | `*`     | Agent ID to filter (`*` = all)        |
| `SKILL_ROUTER_DEBOUNCE_MS`    | `3000`  | Debounce per conversation             |
| `SKILL_ROUTER_ALWAYS_INCLUDE` | —       | Comma-separated skills to never filter|

### How It Works

1. **`message:received` hook** fires before the message reaches the LLM
2. **`retrieve_skills.py`** sends the user's text to ES `semantic_text` search
3. ES auto-embeds the query (using `.jina-embeddings-v5-text-small`) and finds top-K matching skill descriptions
4. **handler.ts** writes the filtered skill list to `openclaw.json → agents.list[].skills`
5. **SIGUSR1** sent to gateway for hot-reload — LLM now only sees the relevant skills

### Re-indexing After Skill Updates

```bash
# Re-scan and update (incremental — existing skills are updated, new ones added)
python3 $S/index_skills.py --index openclaw-skills

# Full rebuild
python3 $S/index_skills.py --index openclaw-skills --recreate
```

---

## Output Format

All scripts output unified JSON:

```json
{"success": true, "action": "...", ...}  // success
{"success": false, "error": "..."}       // failure
```
