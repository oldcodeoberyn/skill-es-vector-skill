#!/usr/bin/env python3
"""Create an Elasticsearch index with semantic_text field."""
import sys, os
sys.path.insert(0, os.path.dirname(__file__))
from common import *

def main():
    p = base_parser("Create an ES index with semantic_text mapping")
    p.add_argument("--field", default=DEFAULT_SEMANTIC_FIELD,
                   help=f"Semantic field name (default: {DEFAULT_SEMANTIC_FIELD})")
    p.add_argument("--inference-id", default=DEFAULT_INFERENCE_ID,
                   help=f"Inference endpoint ID (default: {DEFAULT_INFERENCE_ID})")
    p.add_argument("--extra-mapping", default=None,
                   help="Extra fields as JSON string to merge into mappings.properties")
    p.add_argument("--settings", default=None,
                   help="Custom index settings as JSON string")
    args = p.parse_args()

    if not args.index:
        fail("--index is required")

    es = create_client(args)

    if es.indices.exists(index=args.index):
        fail(f"Index '{args.index}' already exists")

    body = semantic_text_mapping(args.field, args.inference_id)

    # Merge extra mapping fields
    if args.extra_mapping:
        extra = json.loads(args.extra_mapping)
        body["mappings"]["properties"].update(extra)

    # Merge custom settings
    if args.settings:
        body["settings"] = json.loads(args.settings)

    es.indices.create(index=args.index, body=body)
    success_output("create_index", index=args.index,
                   field=args.field, inference_id=args.inference_id)

run(main)
