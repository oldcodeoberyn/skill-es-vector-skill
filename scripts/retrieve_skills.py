#!/usr/bin/env python3
"""
retrieve_skills.py — Semantic search for relevant skills using Elasticsearch.

No external embedding API needed — ES semantic_text handles it.

Usage:
  python3 retrieve_skills.py "user query" [--top-k=5] [--json]
  python3 retrieve_skills.py "how to check weather" --top-k 3 --json
"""
import os
import sys
import json
import argparse

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "."))
from common import create_client

DEFAULT_INDEX = "openclaw-skills"
SEMANTIC_FIELD = "content"
DISTANCE_THRESHOLD = 2.0  # ES semantic scores are different from cosine distance


def retrieve(es, query: str, index: str, field: str, top_k: int,
             min_score: float = 0.0) -> list[dict]:
    """Search for relevant skills via semantic_text."""
    body = {
        "query": {
            "semantic": {
                "field": field,
                "query": query
            }
        },
        "size": top_k,
        "_source": ["name", "description"]
    }

    resp = es.search(index=index, body=body)
    results = []

    for hit in resp["hits"]["hits"]:
        score = hit["_score"]
        if score < min_score:
            continue
        source = hit["_source"]
        results.append({
            "name": source.get("name", hit["_id"]),
            "description": source.get("description", ""),
            "score": round(score, 6)
        })

    return results


def main():
    p = argparse.ArgumentParser(description="Retrieve relevant skills via semantic search")
    p.add_argument("query", help="User query text")
    p.add_argument("--url", default=os.environ.get("ES_URL", "http://localhost:9200"))
    p.add_argument("--api-key", default=os.environ.get("ES_API_KEY", ""))
    p.add_argument("--user", default=os.environ.get("ES_USER", ""))
    p.add_argument("--password", default=os.environ.get("ES_PASSWORD", ""))
    p.add_argument("--index", default=DEFAULT_INDEX)
    p.add_argument("--field", default=SEMANTIC_FIELD)
    p.add_argument("--top-k", type=int, default=5)
    p.add_argument("--min-score", type=float, default=0.0,
                   help="Minimum relevance score threshold")
    p.add_argument("--json", action="store_true", help="Output as JSON array")
    p.add_argument("--names-only", action="store_true", help="Output only skill names")
    args = p.parse_args()

    class Args:
        pass
    a = Args()
    a.url = args.url
    a.api_key = args.api_key
    a.user = args.user
    a.password = args.password

    es = create_client(a)

    results = retrieve(es, args.query, args.index, args.field, args.top_k, args.min_score)

    if args.json:
        print(json.dumps(results, ensure_ascii=False))
    elif args.names_only:
        names = [r["name"] for r in results]
        print(",".join(names))
    else:
        if not results:
            print(f"No relevant skills found (min_score={args.min_score})")
        else:
            for r in results:
                desc = f" — {r['description'][:60]}" if r['description'] else ""
                print(f"  {r['name']:<30} score={r['score']:.4f}{desc}")


main()
