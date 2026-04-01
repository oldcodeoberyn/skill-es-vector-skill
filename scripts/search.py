#!/usr/bin/env python3
"""
Semantic search using Elasticsearch's semantic_text field.

With semantic_text, you simply pass a text query —
Elasticsearch automatically generates embeddings and performs vector similarity search.
No manual vector handling needed.
"""
import sys, os
sys.path.insert(0, os.path.dirname(__file__))
from common import *

def main():
    p = base_parser("Semantic search using semantic_text")
    p.add_argument("--query", required=True, help="Text query for semantic search")
    p.add_argument("--field", default=DEFAULT_SEMANTIC_FIELD,
                   help=f"Semantic field to search (default: {DEFAULT_SEMANTIC_FIELD})")
    p.add_argument("--top-k", type=int, default=5, help="Number of results (default: 5)")
    p.add_argument("--filter", default=None,
                   help="Metadata filter as JSON (e.g. '{\"term\":{\"category\":\"AI\"}}')")
    p.add_argument("--min-score", type=float, default=None,
                   help="Minimum relevance score threshold")
    p.add_argument("--source", default=None,
                   help="Comma-separated source fields to return")
    p.add_argument("--highlight", action="store_true",
                   help="Highlight matched text")
    args = p.parse_args()

    if not args.index:
        fail("--index is required")

    es = create_client(args)

    # Build semantic query
    semantic_query = {
        "semantic": {
            "field": args.field,
            "query": args.query
        }
    }

    # Wrap in bool + filter if needed
    if args.filter:
        query_body = {
            "bool": {
                "must": [semantic_query],
                "filter": [json.loads(args.filter)]
            }
        }
    else:
        query_body = semantic_query

    body = {"query": query_body, "size": args.top_k}

    # Add highlighting
    if args.highlight:
        body["highlight"] = {
            "fields": {args.field: {}}
        }

    # Source fields
    if args.source:
        body["_source"] = args.source.split(",")

    resp = es.search(index=args.index, body=body)
    hits = resp["hits"]

    results = []
    for hit in hits["hits"]:
        item = {
            "id": hit["_id"],
            "score": round(hit["_score"], 6)
        }
        if "_source" in hit:
            item["source"] = hit["_source"]
        if "highlight" in hit:
            item["highlight"] = hit["highlight"]
        if args.min_score and hit["_score"] < args.min_score:
            continue
        results.append(item)

    total = hits["total"]["value"] if isinstance(hits["total"], dict) else hits["total"]

    success_output("semantic_search",
                   index=args.index,
                   query=args.query,
                   field=args.field,
                   top_k=args.top_k,
                   total_hits=total,
                   results=results)

run(main)
