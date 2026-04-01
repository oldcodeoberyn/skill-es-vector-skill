#!/usr/bin/env python3
"""Delete documents by ID or by query."""
import sys, os
sys.path.insert(0, os.path.dirname(__file__))
from common import *

def main():
    p = base_parser("Delete documents")
    p.add_argument("--ids", default=None, help="Comma-separated document IDs to delete")
    p.add_argument("--query", default=None,
                   help="Delete-by-query as JSON (e.g. '{\"match_all\":{}}')")
    p.add_argument("--refresh", default="false", help="Refresh after delete")
    args = p.parse_args()

    if not args.index:
        fail("--index is required")

    es = create_client(args)

    if args.ids:
        id_list = [x.strip() for x in args.ids.split(",") if x.strip()]
        deleted = 0
        for doc_id in id_list:
            try:
                resp = es.delete(index=args.index, id=doc_id, refresh=args.refresh)
                if resp.get("result") == "deleted":
                    deleted += 1
            except Exception:
                pass  # doc not found, skip
        success_output("delete_document", index=args.index, mode="by_id",
                       requested=len(id_list), deleted=deleted)

    elif args.query:
        query_body = json.loads(args.query)
        resp = es.delete_by_query(index=args.index, body={"query": query_body},
                                  refresh=(args.refresh != "false"))
        success_output("delete_document", index=args.index, mode="by_query",
                       deleted=resp.get("deleted", 0))

    else:
        fail("Provide --ids or --query")

run(main)
