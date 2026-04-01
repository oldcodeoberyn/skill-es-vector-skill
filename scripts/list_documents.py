#!/usr/bin/env python3
"""List documents in an index."""
import sys, os
sys.path.insert(0, os.path.dirname(__file__))
from common import *

def main():
    p = base_parser("List documents in an index")
    p.add_argument("--max-results", type=int, default=10, help="Max documents to return")
    p.add_argument("--source", default=None,
                   help="Comma-separated source fields (default: all, use 'false' to suppress)")
    p.add_argument("--query", default=None,
                   help="Filter query as JSON (default: match_all)")
    p.add_argument("--sort", default=None,
                   help="Sort field:field:direction, e.g. '@timestamp:desc'")
    args = p.parse_args()

    if not args.index:
        fail("--index is required")

    es = create_client(args)

    body = {}
    if args.query:
        body["query"] = json.loads(args.query)
    else:
        body["query"] = {"match_all": {}}

    if args.sort:
        parts = args.sort.split(":")
        sort_field = parts[0]
        sort_dir = parts[1] if len(parts) > 1 else "asc"
        body["sort"] = [{sort_field: {"order": sort_dir}}]

    if args.source == "false":
        body["_source"] = False
    elif args.source:
        body["_source"] = args.source.split(",")

    body["size"] = args.max_results
    resp = es.search(index=args.index, body=body)
    hits = resp["hits"]

    docs = []
    for hit in hits["hits"]:
        doc = {"id": hit["_id"], "score": hit["_score"]}
        if "_source" in hit:
            doc["source"] = hit["_source"]
        docs.append(doc)

    success_output("list_documents",
                   index=args.index,
                   total=hits["total"]["value"] if isinstance(hits["total"], dict) else hits["total"],
                   count=len(docs),
                   documents=docs)

run(main)
