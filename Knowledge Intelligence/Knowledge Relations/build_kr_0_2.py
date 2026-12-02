"""Produce KR-0.2: rule-based prerequisite decisions for the 90 KFC-0.1 edges.

Usage (from this directory):
    python build_kr_0_2.py --limit 2          # smoke test
    python build_kr_0_2.py                    # full batch (resumable)
    python build_kr_0_2.py --validate-only    # revalidate existing raw outputs
"""

from __future__ import annotations

import argparse
import hashlib
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
KI_ROOT = HERE.parent
KC_ROOT = KI_ROOT / "Knowledge Canonical"
for _path in (KI_ROOT, KC_ROOT):
    if str(_path) not in sys.path:
        sys.path.insert(0, str(_path))

from knowledge_canonical import CanonicalStore  # noqa: E402
from knowledge_intelligence.assets import (  # noqa: E402
    asset_metadata,
    read_json,
    read_jsonl,
    sha256_file,
    sha256_json,
    utc_now,
    write_json,
    write_jsonl,
)
from knowledge_intelligence.ollama import OllamaClient  # noqa: E402
from knowledge_intelligence.validation import validate_relations  # noqa: E402

ASSET_VERSION = "KR-0.2"
RULEBOOK_VERSION = "KR-0.2"
PROMPT_VERSION = "KRP-0.2"
MODEL = "qwythos-9b:latest"
SYSTEM_PROMPT = (
    "You are a strict curriculum knowledge judge for AITutors. "
    "Follow the rulebook exactly. Judge only whether the SOURCE knowledge is a "
    "learning prerequisite of the TARGET knowledge. Never swap direction. "
    "Return one JSON object and nothing else."
)

OUTPUT_SCHEMA = """
Return JSON with exactly these fields:
{
  "relation_id": "string",
  "decision": "rule_accepted_prerequisite|rule_accepted_related|rule_rejected|needs_review|unresolved",
  "suggested_relation_type": "prerequisite|related|none",
  "direction": "source_is_prerequisite_of_target|reverse_suspected|not_applicable",
  "rule_ids": ["KR-..."],
  "reason": "short evidence-based reason",
  "evidence_quote": "verbatim quote from EVIDENCE (required for accepted decisions)",
  "confidence_level": "high|medium|low",
  "abstain": false
}
""".strip()


def rulebook_text(rulebook: dict) -> str:
    lines = [f"Rulebook {rulebook['rulebook_version']} (fixed):"]
    for rule in rulebook["rules"]:
        lines.append(f"- {rule['id']} {rule['title']}: {rule['text']}")
    lines.append(
        "Direction: source -> target means SOURCE is the prerequisite of TARGET."
    )
    lines.append(
        "Acceptance requires high/medium confidence, verbatim evidence, and no reverse/application/order-only reasoning."
    )
    return "\n".join(lines)


def node_block(node: dict) -> str:
    return (
        f"name: {node.get('canonical_name')}\n"
        f"type: {node.get('node_type')}\n"
        f"definition: {(node.get('definition') or '')[:700]}\n"
        f"scope: {(node.get('scope') or '')[:500]}\n"
        f"chapter: {node.get('chapter_name')}"
    )


def build_prompt(rulebook: dict, relation: dict, source: dict, target: dict, evidence: list[dict]) -> str:
    quotes = "\n".join(
        f"- page={ref.get('page')}: {str(ref.get('evidence_quote') or '')[:500]}"
        for ref in evidence[:4]
    )
    return f"""{rulebook_text(rulebook)}

RELATION INPUT:
relation_id: {relation['relation_id']}
original_type: prerequisite
evidence_level: {relation['evidence_level']}
evidence:
{quotes or '(none)'}

SOURCE NODE:
{node_block(source)}

TARGET NODE:
{node_block(target)}

TASK:
Decide whether SOURCE is genuinely a prerequisite of TARGET under the rulebook.
Reject chapter order, name similarity, co-occurrence, general common sense,
application/reverse direction, and sibling topics. If evidence suggests the
reverse direction, return needs_review with direction reverse_suspected.
If related but not prerequisite, return rule_accepted_related.
Do not force acceptance; unresolved/needs_review is allowed.

{OUTPUT_SCHEMA}"""


def load_inputs(store: CanonicalStore) -> tuple[list[dict], dict[str, dict]]:
    relations = [
        row
        for row in store.relations.values()
        if row["canonical_relation_type"] == "prerequisite"
    ]
    relations.sort(key=lambda row: row["relation_id"])
    inputs = []
    nodes = {}
    for relation in relations:
        for node_id in (relation["source_node_id"], relation["target_node_id"]):
            if node_id not in nodes:
                nodes[node_id] = store.get_node(node_id)
        evidence = store.relation_evidence(relation["relation_id"])["evidence_refs"]
        payload = {
            "relation_id": relation["relation_id"],
            "source_node_id": relation["source_node_id"],
            "target_node_id": relation["target_node_id"],
            "evidence_level": relation["evidence_level"],
            "evidence_refs": evidence,
            "source_node": nodes[relation["source_node_id"]],
            "target_node": nodes[relation["target_node_id"]],
            "kfc_manifest_sha256": store.manifest["baseline"]["manifest_sha256"],
        }
        payload["input_sha256"] = sha256_json(payload)
        inputs.append(payload)
    return inputs, nodes


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--limit", type=int, default=0)
    parser.add_argument("--resume", action="store_true", default=True)
    parser.add_argument("--force", action="store_true")
    parser.add_argument("--validate-only", action="store_true")
    parser.add_argument("--model", default=MODEL)
    args = parser.parse_args()

    out_dir = HERE / "v0.2"
    raw_dir = out_dir / "raw"
    raw_dir.mkdir(parents=True, exist_ok=True)
    store = CanonicalStore(root=KI_ROOT / "Knowledge Canonical")
    rulebook = read_json(HERE / "rulebooks" / "KR-RULEBOOK-0.2.json")
    rulebook_md = HERE / "rulebooks" / "KR-RULEBOOK-0.2.md"
    rulebook_hash = sha256_file(HERE / "rulebooks" / "KR-RULEBOOK-0.2.json")
    inputs, nodes = load_inputs(store)
    inputs_by_id = {row["relation_id"]: row for row in inputs}

    raw_path = raw_dir / "relations_raw.jsonl"
    existing = {} if args.force else {row["relation_id"]: row for row in read_jsonl(raw_path)} if raw_path.is_file() else {}

    if not args.validate_only:
        client = OllamaClient(model=args.model, num_predict=420)
        digest = client.digest()
        print(f"model={args.model} digest={digest} inputs={len(inputs)} existing={len(existing)}")
        pending = [row for row in inputs if row["relation_id"] not in existing]
        if args.limit:
            pending = pending[: args.limit]
        for index, item in enumerate(pending, start=1):
            relation = store.relations[item["relation_id"]]
            evidence = item["evidence_refs"]
            prompt = build_prompt(
                rulebook, relation, item["source_node"], item["target_node"], evidence
            )
            parsed, raw, meta = client.generate_json(
                prompt, system=SYSTEM_PROMPT, num_predict=420
            )
            parsed["relation_id"] = item["relation_id"]
            existing[item["relation_id"]] = {
                "relation_id": item["relation_id"],
                "input_sha256": item["input_sha256"],
                "prompt_sha256": hashlib.sha256(prompt.encode("utf-8")).hexdigest(),
                "parsed": parsed,
                "raw": raw,
                "meta": meta,
            }
            write_jsonl(raw_path, [existing[key] for key in sorted(existing)])
            print(f"[{index}/{len(pending)}] {item['relation_id']} -> {parsed.get('decision')}")

    raw_rows = read_jsonl(raw_path) if raw_path.is_file() else []
    outputs = [row["parsed"] for row in raw_rows]
    validation = validate_relations(inputs, outputs, nodes)
    results_path = out_dir / "results.jsonl"
    result_hash = write_jsonl(results_path, validation["outputs"])
    validation_path = out_dir / "validation.json"
    write_json(
        validation_path,
        {
            "ok": validation["ok"],
            "errors": validation["errors"],
            "decisions": validation["decisions"],
            "accepted_prerequisites": validation["accepted_prerequisites"],
            "path_eligible": validation["path_eligible"],
            "cycle_edges": validation["cycle_edges"],
        },
    )
    model_meta = raw_rows[0]["meta"] if raw_rows else {}
    metadata = asset_metadata(
        asset_type="knowledge_relations",
        asset_version=ASSET_VERSION,
        input_asset_versions={"knowledge_canonical": "KFC-0.1"},
        input_hashes={
            "knowledge_canonical_manifest": sha256_file(
                KI_ROOT / "Knowledge Canonical" / "manifest.json"
            ),
            "knowledge_foundation_manifest": store.manifest["baseline"]["manifest_sha256"],
            "rulebook": rulebook_hash,
        },
        output_hash=result_hash,
        validation_status="passed" if validation["ok"] else "failed",
        acceptance_status="rule_accepted" if validation["ok"] else "needs_review",
        rulebook_version=RULEBOOK_VERSION,
        rulebook_hash=rulebook_hash,
        prompt_version=PROMPT_VERSION,
        prompt_hash=sha256_json({"system": SYSTEM_PROMPT, "schema": OUTPUT_SCHEMA, "rulebook": rulebook_hash}),
        model_provider="ollama",
        model_name=args.model,
        model_version=model_meta.get("digest") or "",
        extra={
            "input_rows": len(inputs),
            "raw_rows": len(raw_rows),
            "result_rows": len(validation["outputs"]),
            "decisions": validation["decisions"],
            "accepted_prerequisites": validation["accepted_prerequisites"],
            "path_eligible": validation["path_eligible"],
            "cycle_edges": validation["cycle_edges"],
            "files": {
                "raw": {"path": str(raw_path), "sha256": sha256_file(raw_path)},
                "results": {"path": str(results_path), "sha256": result_hash},
                "validation": {"path": str(validation_path), "sha256": sha256_file(validation_path)},
                "rulebook_md": {"path": str(rulebook_md), "sha256": sha256_file(rulebook_md)},
            },
        },
    )
    write_json(out_dir / "manifest.json", metadata)
    print(json.dumps({k: metadata[k] for k in ("validation_status", "acceptance_status")}, ensure_ascii=False))
    print(json.dumps(validation["decisions"], ensure_ascii=False))
    print("errors", len(validation["errors"]))
    return 0 if validation["ok"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
