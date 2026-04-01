#!/usr/bin/env python3
"""Delete an Elasticsearch index."""
import sys, os
sys.path.insert(0, os.path.dirname(__file__))
from common import *

def main():
    p = base_parser("Delete an ES index")
    args = p.parse_args()

    if not args.index:
        fail("--index is required")

    es = create_client(args)

    if not es.indices.exists(index=args.index):
        fail(f"Index '{args.index}' does not exist")

    es.indices.delete(index=args.index)
    success_output("delete_index", index=args.index)

run(main)
