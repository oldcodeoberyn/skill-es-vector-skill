#!/usr/bin/env python3
"""
Index a document with text content.
Elasticsearch's semantic_text field automatically generates embeddings.

Supports:
  - Direct text via --content
  - JSON document via --document (must include the semantic field)
  - Bulk from file via --bulk-file (newline-delimited JSON)
"""
import sys, os
sys.path.insert(0, os.path.dirname(__file__))
from common import *

def main():
    p = base_parser("Index a document with semantic_text")
    p.add_argument("--id", default=None, help="Document ID (auto-generated if omitted)")
    p.add_argument("--content", default=None, help="Text content for the semantic field")
    p.add_argument("--field", default=DEFAULT_SEMANTIC_FIELD,
                   help=f"Semantic field name (default: {DEFAULT_SEMANTIC_FIELD})")
    p.add_argument("--document", default=None,
                   help="Full document JSON string (overrides --content)")
    p.add_argument("--bulk-file", default=None,
                   help="Bulk index from newline-delimited JSON file. Each line: {\"_id\":\"...\",\"field\":\"text\"}")
    p.add_argument("--refresh", default="false",
                   help="Refresh index after write (true/false/wait_for, default: false)")
    args = p.parse_args()

    if not args.index:
        fail("--index is required")

    es = create_client(args)

    # ── Bulk mode ──────────────────────────────────────────────────────────
    if args.bulk_file:
        if not os.path.exists(args.bulk_file):
            fail(f"Bulk file not found: {args.bulk_file}")

        actions = []
        with open(args.bulk_file, "r", encoding="utf-8") as f:
            for line_no, line in enumerate(f, 1):
                line = line.strip()
                if not line:
                    continue
                try:
                    doc = json.loads(line)
                except json.JSONDecodeError:
                    fail(f"Invalid JSON at line {line_no} in {args.bulk_file}")

                doc_id = doc.pop("_id", None)
                action = {"_index": args.index}
                if doc_id:
                    action["_id"] = doc_id
                actions.append(action)
                actions.append(doc)

        if not actions:
            fail("Bulk file is empty")

        # Use helpers.bulk
        from elasticsearch.helpers import bulk as es_bulk
        indexed, errors = es_bulk(es, actions, refresh=(args.refresh != "false"))

        success_output("index_document", mode="bulk",
                       indexed=indexed, errors=len(errors) if errors else 0)

    # ── Single document mode ───────────────────────────────────────────────
    if args.document:
        body = json.loads(args.document)
    elif args.content:
        body = {args.field: args.content}
    else:
        fail("Provide --content, --document, or --bulk-file")

    kwargs = {"index": args.index, "body": body, "refresh": args.refresh}
    if args.id:
        kwargs["id"] = args.id

    resp = es.index(**kwargs)
    success_output("index_document",
                   index=args.index,
                   id=resp["_id"],
                   result=resp.get("result"))

run(main)
