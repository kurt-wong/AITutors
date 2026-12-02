"""Command line access to the canonical knowledge layer."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from .builder import build, check
from .contracts import validate_learning_binding, validate_material_binding
from .query import CanonicalStore


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="knowledge_canonical")
    parser.add_argument("--root", default=None, help="directory holding manifest.json")
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("build")
    sub.add_parser("check")
    sub.add_parser("stats")
    sub.add_parser("validate")
    node = sub.add_parser("node")
    node.add_argument("node_id")
    children = sub.add_parser("children")
    children.add_argument("node_id")
    parents = sub.add_parser("parents")
    parents.add_argument("node_id")
    relations = sub.add_parser("relations")
    relations.add_argument("node_id")
    relations.add_argument("--type", default=None)
    evidence = sub.add_parser("evidence")
    evidence.add_argument("relation_id")
    resolve = sub.add_parser("resolve")
    resolve.add_argument("name")
    resolve.add_argument("--subject", default=None)
    question = sub.add_parser("question")
    question.add_argument("question_id")
    question.add_argument("--revision", default=None)
    contents = sub.add_parser("contents")
    contents.add_argument("node_id")
    contents.add_argument("--tier", default=None)
    sub.add_parser("prerequisites")

    args = parser.parse_args(argv)
    root = Path(args.root) if args.root else None
    if args.command == "build":
        result = build(root)
        print(json.dumps(result, ensure_ascii=False, indent=2))
        return 0
    if args.command == "check":
        result = check(root)
        print(json.dumps(result, ensure_ascii=False, indent=2))
        return 0 if result.get("match") else 1
    store = CanonicalStore(root)
    if args.command == "stats":
        payload = store.stats()
    elif args.command == "validate":
        payload = store.validate()
        print(json.dumps(payload, ensure_ascii=False, indent=2))
        return 0 if payload["ok"] else 1
    elif args.command == "node":
        payload = store.get_node(args.node_id)
    elif args.command == "children":
        payload = store.children(args.node_id)
    elif args.command == "parents":
        payload = store.parents(args.node_id)
    elif args.command == "relations":
        payload = store.relations(args.node_id, args.type)
    elif args.command == "evidence":
        payload = store.relation_evidence(args.relation_id)
    elif args.command == "resolve":
        payload = store.resolve_name(args.name, args.subject)
    elif args.command == "question":
        payload = store.question_nodes(args.question_id, args.revision)
    elif args.command == "contents":
        payload = store.contents_for_node(args.node_id, args.tier)
    elif args.command == "prerequisites":
        payload = store.prerequisite_edges()
    else:  # pragma: no cover
        parser.error("unknown command")
        return 2
    print(json.dumps(payload, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
