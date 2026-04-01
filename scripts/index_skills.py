#!/usr/bin/env python3
"""
index_skills.py — Scan all SKILL.md files and index them into Elasticsearch.

With semantic_text, ES handles embedding automatically — no external API needed.

Usage:
  python3 index_skills.py [--skill-dirs /path/to/skills,/path/to/more] [--index openclaw-skills]

Run this after installing new skills to update the index.
"""
import os
import sys
import re
import json
import pathlib
import argparse

try:
    import yaml
except ImportError:
    print(json.dumps({"success": False, "error": "pyyaml not installed. Run: pip3 install pyyaml"}))
    sys.exit(1)

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "."))
from common import create_client, success_output, fail, handle_error

# ── Default skill scan directories ──────────────────────────────────────────────
def _discover_skill_dirs() -> list[str]:
    """Auto-discover ALL directories that may contain skills."""
    openclaw_root = pathlib.Path.home() / ".openclaw"
    dirs: list[str] = []
    seen: set[str] = set()

    def _add(path: pathlib.Path):
        if path.is_dir():
            real = str(path.resolve())
            if real not in seen:
                dirs.append(str(path))
                seen.add(real)

    # 1. ~/.openclaw/skills — global skills
    _add(openclaw_root / "skills")

    # 2. ~/.openclaw/workspace*/skills — all agent workspaces
    for ws in sorted(openclaw_root.glob("workspace*")):
        _add(ws / "skills")

    # 3. ~/.openclaw/extensions
    _add(openclaw_root / "extensions")

    # 4. OpenClaw bundled skills (pnpm global install)
    pnpm_base = pathlib.Path.home() / ".local/share/pnpm/global/5/.pnpm"
    if pnpm_base.exists():
        for pkg in pnpm_base.glob("openclaw@*/node_modules/openclaw"):
            _add(pkg / "skills")
            _add(pkg / "dist" / "extensions")

    return dirs


DEFAULT_SKILL_DIRS = _discover_skill_dirs()

DEFAULT_INDEX = "openclaw-skills"
SEMANTIC_FIELD = "content"


def collect_skills(directories: list[str]) -> list[dict]:
    """Scan directories for SKILL.md files, extract name + description."""
    skills = []
    seen_names = set()

    for base_dir in directories:
        base = pathlib.Path(base_dir)
        if not base.exists():
            continue
        for skill_md in sorted(base.rglob("SKILL.md")):
            name = skill_md.parent.name
            if name in seen_names:
                continue
            seen_names.add(name)

            content = skill_md.read_text(encoding="utf-8", errors="replace")
            description = ""
            if content.startswith("---"):
                end = content.find("---", 3)
                if end != -1:
                    try:
                        meta = yaml.safe_load(content[3:end])
                        description = (meta.get("description", "") or "").strip()
                    except Exception:
                        pass

            # Combine name + description for better semantic matching
            text = f"{name}: {description}" if description else name
            skills.append({
                "name": name,
                "description": description,
                "path": str(skill_md),
                SEMANTIC_FIELD: text
            })

    return skills


def main():
    p = argparse.ArgumentParser(description="Index SKILL.md files into Elasticsearch")
    p.add_argument("--url", default=os.environ.get("ES_URL", "http://localhost:9200"))
    p.add_argument("--api-key", default=os.environ.get("ES_API_KEY", ""))
    p.add_argument("--user", default=os.environ.get("ES_USER", ""))
    p.add_argument("--password", default=os.environ.get("ES_PASSWORD", ""))
    p.add_argument("--index", default=DEFAULT_INDEX, help="Index name")
    p.add_argument("--field", default=SEMANTIC_FIELD, help="Semantic field name")
    p.add_argument("--inference-id", default=".jina-embeddings-v5-text-small")
    p.add_argument("--skill-dirs", default=None,
                   help=f"Comma-separated skill directories (default: {','.join(DEFAULT_SKILL_DIRS[:2])})")
    p.add_argument("--recreate", action="store_true",
                   help="Delete and recreate the index before indexing")
    args = p.parse_args()

    # Parse args to common format
    class Args:
        pass
    a = Args()
    a.url = args.url
    a.api_key = args.api_key
    a.user = args.user
    a.password = args.password

    es = create_client(a)

    # Collect skills
    dirs = args.skill_dirs.split(",") if args.skill_dirs else DEFAULT_SKILL_DIRS
    skills = collect_skills(dirs)

    if not skills:
        fail("No SKILL.md files found in any directory")

    print(f"Found {len(skills)} skills", file=sys.stderr)

    # Create/recreate index
    if args.recreate and es.indices.exists(index=args.index):
        es.indices.delete(index=args.index)
        print(f"Deleted existing index: {args.index}", file=sys.stderr)

    if not es.indices.exists(index=args.index):
        mapping = {
            "mappings": {
                "properties": {
                    args.field: {
                        "type": "semantic_text",
                        "inference_id": args.inference_id
                    },
                    "name": {"type": "keyword"},
                    "description": {"type": "text"},
                    "path": {"type": "keyword"}
                }
            }
        }
        es.indices.create(index=args.index, body=mapping)
        print(f"Created index: {args.index}", file=sys.stderr)

    # Index all skills (bulk)
    from elasticsearch.helpers import bulk as es_bulk

    actions = []
    for sk in skills:
        actions.append({
            "_index": args.index,
            "_id": sk["name"],
            "_source": {
                args.field: sk[args.field],
                "name": sk["name"],
                "description": sk["description"],
                "path": sk["path"]
            }
        })

    indexed, errors = es_bulk(es, actions, refresh=True)
    err_count = len(errors) if errors else 0

    print(json.dumps({
        "success": True,
        "action": "index_skills",
        "index": args.index,
        "skills_found": len(skills),
        "indexed": indexed,
        "errors": err_count
    }, ensure_ascii=False, indent=2))

main()
