#!/usr/bin/env python3
"""Get index mapping and settings."""
import sys, os
sys.path.insert(0, os.path.dirname(__file__))
from common import *

def main():
    p = base_parser("Get ES index info")
    args = p.parse_args()

    if not args.index:
        fail("--index is required")

    es = create_client(args)

    if not es.indices.exists(index=args.index):
        fail(f"Index '{args.index}' does not exist")

    mapping = es.indices.get_mapping(index=args.index)
    settings = es.indices.get_settings(index=args.index)
    stats = es.indices.stats(index=args.index)

    idx_info = mapping.get(args.index, {})
    idx_settings = settings.get(args.index, {}).get("settings", {})
    idx_stats = stats.get("indices", {}).get(args.index, {})

    success_output("get_index",
                   index=args.index,
                   mappings=idx_info.get("mappings", {}),
                   settings=idx_settings,
                   docs_count=idx_stats.get("total", {}).get("docs", {}).get("count"),
                   size=idx_stats.get("total", {}).get("store", {}).get("size_in_bytes"))

run(main)
