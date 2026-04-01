#!/usr/bin/env python3
"""Get documents by ID(s)."""
import sys, os
sys.path.insert(0, os.path.dirname(__file__))
from common import *

def main():
    p = base_parser("Get documents by ID")
    p.add_argument("--ids", required=True, help="Comma-separated document IDs")
    p.add_argument("--source", default=None,
                   help="Comma-separated source fields to return (default: all)")
    args = p.parse_args()

    if not args.index:
        fail("--index is required")

    es = create_client(args)
    id_list = [x.strip() for x in args.ids.split(",") if x.strip()]

    if not id_list:
        fail("No IDs provided")

    if len(id_list) == 1:
        kwargs = {"index": args.index, "id": id_list[0]}
        if args.source:
            kwargs["_source"] = args.source.split(",")
        try:
            resp = es.get(**kwargs)
            success_output("get_document",
                           index=args.index,
                           found=True,
                           id=resp["_id"],
                           source=resp["_source"])
        except Exception as e:
            if "not_found" in str(type(e).__name__).lower():
                success_output("get_document", index=args.index, found=False, id=id_list[0])
            raise

    # Multi-get
    docs = []
    for doc_id in id_list:
        docs.append({"_index": args.index, "_id": doc_id})

    mget_source = args.source.split(",") if args.source else True
    resp = es.mget(index=args.index, body={"docs": [{"_id": d["_id"], "_source": mget_source} for d in docs]})

    results = []
    for doc in resp["docs"]:
        results.append({
            "id": doc["_id"],
            "found": doc["found"],
            "source": doc.get("_source", {})
        })

    success_output("get_document", index=args.index, count=len(results), documents=results)

run(main)
