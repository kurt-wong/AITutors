"""Build KR-0.3: anchored-evidence re-review of the 18 KR-0.2 needs_review rows."""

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
from knowledge_intelligence.anchors import anchor_digest, extract_anchors, quote_from_anchor  # noqa: E402
from knowledge_intelligence.anchored import validate_kr_v03  # noqa: E402
from knowledge_intelligence.assets import (  # noqa: E402
    asset_metadata,
    read_json,
    read_jsonl,
    sha256_file,
    sha256_json,
    write_json,
    write_jsonl,
)
from knowledge_intelligence.ollama import OllamaClient  # noqa: E402

ASSET_VERSION = "KR-0.3"
RULEBOOK_VERSION = "KR-0.2"
PROMPT_VERSION = "KRP-0.3"
MODEL = "qwythos-9b:latest"
V02 = HERE / "v0.2"
OUT = HERE / "v0.3"

STEP1_SYSTEM = (
    "You are a verbatim evidence selector. You never write evidence text. "
    "Select only anchor ids from the provided list. Return one JSON object."
)
STEP2_SYSTEM = (
    "You are a strict curriculum knowledge judge. Follow the rulebook exactly. "
    "Use only the selected anchors as evidence and return one JSON object."
)

STEP1_SCHEMA = 'Return JSON only: {"anchor_ids":["A1","A2"],"reason":"<=80 chars"}'
STEP2_SCHEMA = """
Return JSON:
{
  "relation_id": "string",
  "decision": "rule_accepted_prerequisite|rule_accepted_related|rule_rejected|needs_review|unresolved",
  "suggested_relation_type": "prerequisite|related|none",
  "direction": "source_is_prerequisite_of_target|reverse_suspected|not_applicable",
  "rule_ids": ["KR-..."],
  "reason": "short evidence-based reason",
  "evidence_anchor_ids": ["A1"],
  "confidence_level": "high|medium|low",
  "abstain": false
}
""".strip()


def rulebook_text(rulebook: dict) -> str:
    lines = [f"Rulebook {rulebook['rulebook_version']} (fixed):"]
    for rule in rulebook["rules"]:
        lines.append(f"- {rule['id']} {rule['title']}: {rule['text']}")
    lines.append("Direction: source -> target means SOURCE is the prerequisite of TARGET.")
    return "\n".join(lines)


def node_block(node: dict) -> str:
    return (
        f"name: {node.get('canonical_name')}\n"
        f"type: {node.get('node_type')}\n"
        f"definition: {(node.get('definition') or '')[:600]}\n"
        f"scope: {(node.get('scope') or '')[:400]}\n"
        f"chapter: {node.get('chapter_name')}"
    )


def build_targets(store: CanonicalStore) -> list[dict]:
    results = read_jsonl(V02 / "results.jsonl")
    raw = {row["relation_id"]: row for row in read_jsonl(V02 / "raw/relations_raw.jsonl")}
    targets = []
    for row in results:
        if row["decision"] != "needs_review":
            continue
        rid = row["relation_id"]
        relation = store.relations[rid]
        evidence = store.relation_evidence(rid)["evidence_refs"]
        anchors = []
        for ref_index, ref in enumerate(evidence):
            for anchor in extract_anchors(str(ref.get("evidence_quote") or "")):
                anchor["page"] = ref.get("page")
                anchor["ref_index"] = ref_index
                anchor["anchor_id"] = f"A{len(anchors) + 1}"
                anchors.append(anchor)
        target = {
            "relation_id": rid,
            "source_node_id": relation["source_node_id"],
            "target_node_id": relation["target_node_id"],
            "evidence_level": relation["evidence_level"],
            "source_node": store.get_node(relation["source_node_id"]),
            "target_node": store.get_node(relation["target_node_id"]),
            "anchors": anchors,
            "prior_status": row["decision"],
            "prior_quote": (raw.get(rid, {}).get("parsed") or {}).get("evidence_quote", ""),
        }
        target["input_sha256"] = sha256_json(
            {
                "relation_id": rid,
                "source": target["source_node"],
                "target": target["target_node"],
                "evidence_level": target["evidence_level"],
                "anchors": anchor_digest(anchors),
            }
        )
        targets.append(target)
    targets.sort(key=lambda row: row["relation_id"])
    return targets


def step1_prompt(target: dict) -> str:
    lines = "\n".join(
        f"[{anchor['anchor_id']}] (page={anchor.get('page')}) {anchor['text']}"
        for anchor in target["anchors"]
    )
    return f"""Select the verbatim anchor ids that directly mention or support a learning dependency between SOURCE and TARGET.
Do not judge prerequisite yet. Do not write any quote yourself. Only choose from the anchors.
If no anchor is relevant, return an empty list.

SOURCE: {target['source_node'].get('canonical_name')}
TARGET: {target['target_node'].get('canonical_name')}

ANCHORS:
{lines or '(none)'}

{STEP1_SCHEMA}"""


def step2_prompt(rulebook: dict, target: dict, selected: list[dict]) -> str:
    lines = "\n".join(
        f"[{anchor['anchor_id']}] {anchor['text']}" for anchor in selected
    )
    return f"""{rulebook_text(rulebook)}

RELATION: {target['relation_id']}
SOURCE NODE:
{node_block(target['source_node'])}

TARGET NODE:
{node_block(target['target_node'])}

SELECTED VERBATIM EVIDENCE:
{lines}

TASK:
Decide whether SOURCE is genuinely a prerequisite of TARGET under the rulebook.
Use only the selected anchors as evidence. Return evidence_anchor_ids as a
subset of the selected ids; never write or alter quote text. If the anchors do
not support the relation, return needs_review/unresolved.

{STEP2_SCHEMA}"""


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--limit", type=int, default=0)
    parser.add_argument("--force", action="store_true")
    parser.add_argument("--validate-only", action="store_true")
    parser.add_argument("--model", default=MODEL)
    args = parser.parse_args()

    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "raw").mkdir(parents=True, exist_ok=True)
    step1_path = OUT / "raw" / "step1.jsonl"
    step2_path = OUT / "raw" / "step2.jsonl"
    store = CanonicalStore(root=KC_ROOT)
    rulebook = read_json(HERE / "rulebooks" / "KR-RULEBOOK-0.2.json")
    targets = build_targets(store)
    target_by_id = {row["relation_id"]: row for row in targets}
    prior_edges = [
        (row["source_node_id"], row["target_node_id"])
        for row in read_jsonl(V02 / "results.jsonl")
        if row["decision"] == "rule_accepted_prerequisite"
    ]

    step1 = {} if args.force else ({row["relation_id"]: row for row in read_jsonl(step1_path)} if step1_path.is_file() else {})
    step2 = {} if args.force else ({row["relation_id"]: row for row in read_jsonl(step2_path)} if step2_path.is_file() else {})
    if not args.validate_only:
        client = OllamaClient(model=args.model, num_predict=400, timeout=600)
        pending = [target for target in targets if target["relation_id"] not in step2]
        if args.limit:
            pending = pending[: args.limit]
        print(f"model={args.model} digest={client.digest()} targets={len(targets)} pending={len(pending)}")
        for index, target in enumerate(pending, start=1):
            rid = target["relation_id"]
            if rid not in step1:
                parsed, raw, meta = client.generate_json(
                    step1_prompt(target), system=STEP1_SYSTEM, num_predict=450
                )
                step1[rid] = {
                    "relation_id": rid,
                    "input_sha256": target["input_sha256"],
                    "parsed": parsed,
                    "raw": raw,
                    "meta": meta,
                }
                write_jsonl(step1_path, [step1[key] for key in sorted(step1)])
            selected_ids = [str(x) for x in (step1[rid]["parsed"].get("anchor_ids") or [])]
            selected = [
                anchor for anchor in target["anchors"] if anchor["anchor_id"] in selected_ids
            ]
            print(f"[{index}/{len(pending)}] {rid} anchors={selected_ids}")
            if not selected:
                step2[rid] = {
                    "relation_id": rid,
                    "input_sha256": target["input_sha256"],
                    "parsed": {
                        "relation_id": rid,
                        "decision": "needs_review",
                        "suggested_relation_type": "none",
                        "direction": "not_applicable",
                        "rule_ids": ["KR-5.3"],
                        "reason": "no verbatim anchor selected by evidence step",
                        "evidence_anchor_ids": [],
                        "confidence_level": "low",
                        "abstain": True,
                    },
                    "raw": "",
                    "meta": {},
                }
                write_jsonl(step2_path, [step2[key] for key in sorted(step2)])
                continue
            parsed, raw, meta = client.generate_json(
                step2_prompt(rulebook, target, selected), system=STEP2_SYSTEM, num_predict=350
            )
            parsed["relation_id"] = rid
            step2[rid] = {
                "relation_id": rid,
                "input_sha256": target["input_sha256"],
                "parsed": parsed,
                "raw": raw,
                "meta": meta,
            }
            write_jsonl(step2_path, [step2[key] for key in sorted(step2)])
            print(f"    -> {parsed.get('decision')}")

    step2_rows = read_jsonl(step2_path) if step2_path.is_file() else []
    outputs = []
    for row in step2_rows:
        parsed = dict(row["parsed"])
        parsed["input_sha256"] = row["input_sha256"]
        outputs.append(parsed)
    node_index = {node_id: store.nodes[node_id] for node_id in store.nodes}
    validation = validate_kr_v03(targets, outputs, node_index, prior_edges)
    results_path = OUT / "results.jsonl"
    result_hash = write_jsonl(results_path, validation["outputs"])
    validation_path = OUT / "validation.json"
    write_json(
        validation_path,
        {
            "errors": validation["errors"],
            "decisions": validation["decisions"],
            "accepted_prerequisites": validation["accepted_prerequisites"],
            "path_eligible": validation["path_eligible"],
            "cycle_edges": validation["cycle_edges"],
            "all_anchored": validation["all_anchored"],
        },
    )
    model_meta = next((row["meta"] for row in step2_rows if row.get("meta")), {})
    metadata = asset_metadata(
        asset_type="knowledge_relations",
        asset_version=ASSET_VERSION,
        input_asset_versions={"knowledge_canonical": "KFC-0.1", "knowledge_relations": "KR-0.2"},
        input_hashes={
            "knowledge_canonical_manifest": sha256_file(KC_ROOT / "manifest.json"),
            "kr_0_2_results": sha256_file(V02 / "results.jsonl"),
            "kr_0_2_manifest": sha256_file(V02 / "manifest.json"),
            "kr_0_2_rulebook": sha256_file(HERE / "rulebooks" / "KR-RULEBOOK-0.2.json"),
        },
        output_hash=result_hash,
        validation_status="passed" if (not validation["errors"] and validation["all_anchored"]) else "failed",
        acceptance_status="rule_accepted" if not validation["errors"] and validation["all_anchored"] else "needs_review",
        rulebook_version=RULEBOOK_VERSION,
        rulebook_hash=sha256_file(HERE / "rulebooks" / "KR-RULEBOOK-0.2.json"),
        prompt_version=PROMPT_VERSION,
        prompt_hash=sha256_json({"step1": STEP1_SYSTEM + STEP1_SCHEMA, "step2": STEP2_SYSTEM + STEP2_SCHEMA}),
        model_provider="ollama",
        model_name=args.model,
        model_version=model_meta.get("digest") or "",
        extra={
            "target_records": len(targets),
            "processed_records": len(validation["outputs"]),
            "decisions": validation["decisions"],
            "accepted_prerequisites": validation["accepted_prerequisites"],
            "path_eligible": validation["path_eligible"],
            "cycle_edges": validation["cycle_edges"],
            "all_anchored": validation["all_anchored"],
            "files": {
                "step1": {"path": str(step1_path), "sha256": sha256_file(step1_path)},
                "step2": {"path": str(step2_path), "sha256": sha256_file(step2_path)},
                "results": {"path": str(results_path), "sha256": result_hash},
                "validation": {"path": str(validation_path), "sha256": sha256_file(validation_path)},
            },
        },
    )
    write_json(OUT / "manifest.json", metadata)
    print(json.dumps({"validation": metadata["validation_status"], "decisions": validation["decisions"]}, ensure_ascii=False))
    return 0 if metadata["validation_status"] == "passed" else 1


if __name__ == "__main__":
    raise SystemExit(main())
