"""
Common utilities for Elasticsearch Vector Skill.

Provides: base_parser, create_client, success_output, fail, handle_error, run
"""

import argparse
import json
import sys
import os
from urllib.parse import urljoin

try:
    from elasticsearch import Elasticsearch
except ImportError:
    print(json.dumps({"success": False, "error": "elasticsearch not installed. Run: pip3 install elasticsearch"}))
    sys.exit(1)


# ── Constants ──────────────────────────────────────────────────────────────────

DEFAULT_SEMANTIC_FIELD = "content"
DEFAULT_INFERENCE_ID = ".jina-embeddings-v5-text-small"


# ── CLI helpers ────────────────────────────────────────────────────────────────

def base_parser(description=""):
    """Create argparse parser with common ES connection arguments."""
    p = argparse.ArgumentParser(description=description)
    p.add_argument("--url", required=False,
                   default=os.environ.get("ES_URL", ""),
                   help="Elasticsearch URL (or env ES_URL)")
    p.add_argument("--api-key", required=False,
                   default=os.environ.get("ES_API_KEY", ""),
                   help="Elasticsearch API key (or env ES_API_KEY)")
    p.add_argument("--user", required=False,
                   default=os.environ.get("ES_USER", ""),
                   help="Elasticsearch username (or env ES_USER)")
    p.add_argument("--password", required=False,
                   default=os.environ.get("ES_PASSWORD", ""),
                   help="Elasticsearch password (or env ES_PASSWORD)")
    p.add_argument("--index", required=False,
                   help="Index name")
    return p


def create_client(args):
    """Create Elasticsearch client from parsed args."""
    kwargs = {}

    if args.url:
        kwargs["hosts"] = [args.url]
    else:
        kwargs["hosts"] = ["http://localhost:9200"]

    if args.api_key:
        kwargs["api_key"] = args.api_key
    elif args.user and args.password:
        kwargs["basic_auth"] = (args.user, args.password)

    return Elasticsearch(**kwargs)


# ── Output helpers ─────────────────────────────────────────────────────────────

def success_output(action, **extra):
    """Print unified success JSON and exit 0."""
    out = {"success": True, "action": action}
    out.update(extra)
    print(json.dumps(out, ensure_ascii=False, indent=2))
    sys.exit(0)


def fail(msg):
    """Print unified error JSON and exit 1."""
    print(json.dumps({"success": False, "error": str(msg)}, ensure_ascii=False))
    sys.exit(1)


def handle_error(e):
    """Handle ES exceptions uniformly."""
    if hasattr(e, "body"):
        fail(f"{type(e).__name__}: {e.body}")
    fail(f"{type(e).__name__}: {e}")


# ── Runner ─────────────────────────────────────────────────────────────────────

def run(main_fn):
    """Wrap main function with error handling."""
    try:
        main_fn()
    except Exception as e:
        handle_error(e)


# ── Semantic mapping builder ───────────────────────────────────────────────────

def semantic_text_mapping(field_name=DEFAULT_SEMANTIC_FIELD,
                          inference_id=DEFAULT_INFERENCE_ID):
    """Return a minimal index mapping with a semantic_text field."""
    return {
        "mappings": {
            "properties": {
                field_name: {
                    "type": "semantic_text",
                    "inference_id": inference_id
                }
            }
        }
    }


# ── Pretty print for human consumption ────────────────────────────────────────

def pp(obj):
    """Pretty-print JSON to stdout."""
    print(json.dumps(obj, ensure_ascii=False, indent=2))
