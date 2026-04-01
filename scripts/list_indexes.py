#!/usr/bin/env python3
"""List Elasticsearch indices, optionally filtered by pattern."""
import sys, os
sys.path.insert(0, os.path.dirname(__file__))
from common import *

def main():
    p = base_parser("List ES indices")
    p.add_argument("--pattern", default="*",
                   help="Index name pattern (default: *)")
    p.add_argument("--prefix", default=None,
                   help="Filter indices by prefix (convenience alias)")
    args = p.parse_args()

    es = create_client(args)

    pattern = f"{args.prefix}*" if args.prefix else args.pattern

    # Use cat API for clean index listing
    resp = es.cat.indices(index=pattern, format="json", h="index,docs.count,store.size,status")

    indices = []
    for idx in resp:
        indices.append({
            "index": idx.get("index"),
            "docs_count": idx.get("docs.count"),
            "size": idx.get("store.size"),
            "status": idx.get("status")
        })

    success_output("list_indexes", pattern=pattern, count=len(indices), indices=indices)

run(main)
