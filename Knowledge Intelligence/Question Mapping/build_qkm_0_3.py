"""Build QKM-0.3: anchored-evidence re-review of 24 needs_review + 1 no_match."""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
KI_ROOT = HERE.parent
KC_ROOT = KI_ROOT / "Knowledge Canonical"
for _path in (KI_ROOT, KC_ROOT):
    if str(_path) not in sys.path:
        sys.path.insert(0, str(_path))

from knowledge_intelligence.anchors import anchor_digest, extract_anchors, quote_from_anchor  # noqa: E402
from knowledge_intelligence.anchored import validate_qkm_v03  # noqa: E402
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

ASSET_VERSION = "QKM-0.3"
RULEBOOK_VERSION = "QKM-0.2"
PROMPT_VERSION = "QKMP-0.3"
MODEL = "qwythos-9b:latest"
V02 = HERE / "v0.2"
OUT = HERE / "v0.3"
BASELINE = Path(r"D:\Project\AITutors\Preprocessing\knowledge_foundation\v0.1_usable")

STEP1_SYSTEM = (
    "You are a verbatim evidence selector. You never write evidence text. "
    "Select only anchor ids from the provided list. Return one JSON object."
)
STEP2_SYSTEM = (
    "You are a strict curriculum knowledge mapper. Follow the rulebook exactly. "
    "Use only selected anchors as evidence and return one JSON object."
)
STEP1_SCHEMA = 'Return JSON only: {"anchor_ids":["A1","A2"],"reason":"<=80 chars"}'
STEP2_SCHEMA = """
Return JSON:
{
  "question_id": "string",
  "revision_id": "string",
  "status": "rule_accepted|no_match|needs_review|invalid",
  "mappings": [
    {
      "node_id": "one of CANDIDATES",
      "role": "primary|secondary|supporting",
      "reason": "why this node is used in the core solving process",
      "evidence_anchor_ids": ["A1"],
      "confidence_level": "high|medium|low",
      "rule_ids": ["QKM-..."]
    }
  ],
  "reason": "status explanation",
  "abstain": false
}
""".strip()


def normalize(value: str) -> str:
    text = (value or "").strip().lower()
    text = re.sub(r"[\s\u3000]+", "", text)
    text = re.sub(r"[，。；：、（）()【】\[\]“”\"'·,.;:!?！？]", "", text)
    return text


def rulebook_text(rulebook: dict) -> str:
    lines = [f"Rulebook {rulebook['rulebook_version']} (fixed):"]
    for rule in rulebook["rules"]:
        lines.append(f"- {rule['id']} {rule['title']}: {rule['text']}")
    return "\n".join(lines)


def load_nodes() -> tuple[dict[str, dict], dict[str, list[dict]]]:
    nodes = {}
    for path in (BASELINE / "knowledge_nodes").glob("*.jsonl"):
        for line in path.open(encoding="utf-8"):
            if not line.strip():
                continue
            row = json.loads(line)
            nodes[row["node_id"]] = row
    by_subject: dict[str, list[dict]] = {}
    for node_id, row in nodes.items():
        by_subject.setdefault(str(row.get("subject")), []).append(
            {
                "node_id": node_id,
                "subject": row.get("subject"),
                "canonical_name": row.get("canonical_name"),
                "node_type": row.get("node_type"),
                "chapter_name": row.get("chapter_name"),
                "description": row.get("description"),
                "scope": row.get("scope"),
                "aliases": row.get("aliases") or [],
            }
        )
    return nodes, by_subject


def _substantive_anchor(text: str) -> bool:
    """Reject pure section markers and answer-JSON metadata."""
    stripped = (text or "").strip()
    if len(stripped) < 6:
        return False
    if re.fullmatch(r"\[[^\]]{1,30}\]", stripped):
        return False
    if re.search(
        r'"(answer_type|answer_value|answer_display|statements|slot_bindings|grading_rule|accepted_alternatives)"\s*:',
        stripped,
    ):
        return False
    if stripped.startswith("{") and stripped.endswith("}"):
        return False
    return True


def build_targets() -> list[dict]:
    results = read_jsonl(V02 / "results.jsonl")
    inputs = {row["question_id"]: row for row in read_jsonl(V02 / "inputs.jsonl")}
    raw = {row["question_id"]: row for row in read_jsonl(V02 / "raw/mappings_raw.jsonl")}
    nodes, by_subject = load_nodes()
    targets = []
    for row in results:
        if row["status"] not in {"needs_review", "no_match"}:
            continue
        qid = row["question_id"]
        source = inputs[qid]
        text = source["text"]
        anchors = [anchor for anchor in extract_anchors(text) if _substantive_anchor(anchor["text"])]
        candidates = []
        seen = set()

        def add(node: dict):
            if node["node_id"] not in seen:
                seen.add(node["node_id"])
                candidates.append(node)

        for node_id in source["candidate_node_ids"]:
            if node_id in nodes and nodes[node_id].get("subject") == source["subject"]:
                add(
                    {
                        "node_id": node_id,
                        "canonical_name": nodes[node_id].get("canonical_name"),
                        "node_type": nodes[node_id].get("node_type"),
                        "chapter_name": nodes[node_id].get("chapter_name"),
                        "description": nodes[node_id].get("description"),
                        "scope": nodes[node_id].get("scope"),
                    }
                )
        prior_nodes = [
            str(mapping.get("node_id"))
            for mapping in (raw.get(qid, {}).get("parsed") or {}).get("mappings") or []
        ]
        for node_id in prior_nodes:
            if node_id in nodes and nodes[node_id].get("subject") == source["subject"]:
                add(
                    {
                        "node_id": node_id,
                        "canonical_name": nodes[node_id].get("canonical_name"),
                        "node_type": nodes[node_id].get("node_type"),
                        "chapter_name": nodes[node_id].get("chapter_name"),
                        "description": nodes[node_id].get("description"),
                        "scope": nodes[node_id].get("scope"),
                    }
                )
        norm_text = normalize(text)
        scored = []
        for node in by_subject.get(source["subject"], []):
            names = [node.get("canonical_name") or ""] + list(node.get("aliases") or [])
            score = 0
            for name in names:
                key = normalize(name)
                if len(key) >= 3 and key in norm_text:
                    score += len(key)
            if score:
                scored.append((score, node))
        scored.sort(key=lambda item: (-item[0], item[1]["node_id"]))
        for _, node in scored[:20]:
            add(node)
        candidates = candidates[:25]
        target = {
            "question_id": qid,
            "revision_id": source["revision_id"],
            "subject": source["subject"],
            "question_type": source.get("question_type"),
            "prior_status": row["status"],
            "text": text,
            "input_sha256": source["input_sha256"],
            "anchors": anchors,
            "candidate_node_ids": [node["node_id"] for node in candidates],
            "candidates": candidates,
        }
        targets.append(target)
    targets.sort(key=lambda row: row["question_id"])
    return targets


def candidates_block(candidates: list[dict]) -> str:
    lines = []
    for node in candidates:
        lines.append(
            f"- {node['node_id']} | {node.get('canonical_name')} | type={node.get('node_type')} | "
            f"chapter={node.get('chapter_name')} | definition={(node.get('description') or '')[:190]} | "
            f"scope={(node.get('scope') or '')[:120]}"
        )
    return "\n".join(lines)


def step1_prompt(target: dict) -> str:
    lines = "\n".join(
        f"[{anchor['anchor_id']}] {anchor['text']}" for anchor in target["anchors"]
    )
    return f"""Select up to 8 verbatim anchor ids that show what knowledge the QUESTION assesses.
Do not map nodes yet. Do not write any quote yourself; only choose anchor ids.
If no anchor is relevant, return an empty list.

QUESTION TYPE: {target.get('question_type')}

ANCHORS:
{lines or '(none)'}

{STEP1_SCHEMA}"""


def step2_prompt(rulebook: dict, target: dict, selected: list[dict]) -> str:
    lines = "\n".join(f"[{anchor['anchor_id']}] {anchor['text']}" for anchor in selected)
    return f"""{rulebook_text(rulebook)}

QUESTION:
question_id: {target['question_id']}
revision_id: {target['revision_id']}
type: {target.get('question_type')}

FULL TEXT (context only):
{target['text'][:6000]}

SELECTED VERBATIM EVIDENCE:
{lines}

CANDIDATE NODES (choose only from this list):
{candidates_block(target['candidates'])}

TASK:
Map the question to at most 3 nodes. Primary is directly assessed; Secondary is
explicitly involved; Supporting is necessary tool/method/background. Every mapping
must cite evidence_anchor_ids from SELECTED VERBATIM EVIDENCE. If no candidate
fits the core assessment, return no_match. If ambiguous, needs_review.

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
    targets = build_targets()
    nodes, _ = load_nodes()
    rulebook = read_json(HERE / "rulebooks" / "QKM-RULEBOOK-0.2.json")
    inputs_path = OUT / "inputs.jsonl"
    write_jsonl(inputs_path, targets)

    step1 = {} if args.force else ({row["question_id"]: row for row in read_jsonl(step1_path)} if step1_path.is_file() else {})
    step2 = {} if args.force else ({row["question_id"]: row for row in read_jsonl(step2_path)} if step2_path.is_file() else {})
    if not args.validate_only:
        client = OllamaClient(model=args.model, num_predict=800, timeout=600)
        pending = [target for target in targets if target["question_id"] not in step2]
        if args.limit:
            pending = pending[: args.limit]
        print(f"model={args.model} digest={client.digest()} targets={len(targets)} pending={len(pending)}")
        for index, target in enumerate(pending, start=1):
            qid = target["question_id"]
            if qid not in step1:
                try:
                    parsed, raw, meta = client.generate_json(
                        step1_prompt(target), system=STEP1_SYSTEM, num_predict=900
                    )
                except Exception as exc:  # noqa: BLE001
                    parsed, raw, meta = (
                        {"anchor_ids": [], "reason": f"step1_failed: {exc}"},
                        "",
                        {"model": args.model, "error": str(exc)},
                    )
                step1[qid] = {
                    "question_id": qid,
                    "input_sha256": target["input_sha256"],
                    "parsed": parsed,
                    "raw": raw,
                    "meta": meta,
                }
                write_jsonl(step1_path, [step1[key] for key in sorted(step1)])
            selected_ids = [str(x) for x in (step1[qid]["parsed"].get("anchor_ids") or [])]
            selected = [anchor for anchor in target["anchors"] if anchor["anchor_id"] in selected_ids]
            print(f"[{index}/{len(pending)}] {qid} anchors={selected_ids}")
            if not selected:
                step2[qid] = {
                    "question_id": qid,
                    "input_sha256": target["input_sha256"],
                    "parsed": {
                        "question_id": qid,
                        "revision_id": target["revision_id"],
                        "status": "needs_review",
                        "mappings": [],
                        "reason": "no verbatim anchor selected by evidence step",
                        "abstain": True,
                    },
                    "raw": "",
                    "meta": {},
                }
                write_jsonl(step2_path, [step2[key] for key in sorted(step2)])
                continue
            try:
                parsed, raw, meta = client.generate_json(
                    step2_prompt(rulebook, target, selected), system=STEP2_SYSTEM, num_predict=800
                )
            except Exception as exc:  # noqa: BLE001
                parsed, raw, meta = (
                    {
                        "question_id": qid,
                        "revision_id": target["revision_id"],
                        "status": "needs_review",
                        "mappings": [],
                        "reason": f"step2_failed: {exc}",
                        "abstain": True,
                    },
                    "",
                    {"model": args.model, "error": str(exc)},
                )
            parsed["question_id"] = qid
            parsed["revision_id"] = target["revision_id"]
            step2[qid] = {
                "question_id": qid,
                "input_sha256": target["input_sha256"],
                "parsed": parsed,
                "raw": raw,
                "meta": meta,
            }
            write_jsonl(step2_path, [step2[key] for key in sorted(step2)])
            print(f"    -> {parsed.get('status')} mappings={len(parsed.get('mappings') or [])}")

    step2_rows = read_jsonl(step2_path) if step2_path.is_file() else []
    outputs = []
    for row in step2_rows:
        parsed = dict(row["parsed"])
        parsed["input_sha256"] = row["input_sha256"]
        outputs.append(parsed)
    validation = validate_qkm_v03(targets, outputs, nodes)
    results_path = OUT / "results.jsonl"
    result_hash = write_jsonl(results_path, validation["outputs"])
    validation_path = OUT / "validation.json"
    write_json(
        validation_path,
        {
            "errors": validation["errors"],
            "statuses": validation["statuses"],
            "roles": validation["roles"],
            "accepted_questions": validation["accepted_questions"],
            "mapped_questions": validation["mapped_questions"],
            "no_match": validation["no_match"],
            "needs_review": validation["needs_review"],
            "invalid": validation["invalid"],
            "all_anchored": validation["all_anchored"],
        },
    )
    model_meta = next((row["meta"] for row in step2_rows if row.get("meta")), {})
    metadata = asset_metadata(
        asset_type="question_mapping",
        asset_version=ASSET_VERSION,
        input_asset_versions={"knowledge_canonical": "KFC-0.1", "question_mapping": "QKM-0.2"},
        input_hashes={
            "knowledge_canonical_manifest": sha256_file(KC_ROOT / "manifest.json"),
            "qkm_0_2_inputs": sha256_file(V02 / "inputs.jsonl"),
            "qkm_0_2_results": sha256_file(V02 / "results.jsonl"),
            "qkm_0_2_manifest": sha256_file(V02 / "manifest.json"),
            "qkm_0_2_rulebook": sha256_file(HERE / "rulebooks" / "QKM-RULEBOOK-0.2.json"),
        },
        output_hash=result_hash,
        validation_status="passed" if (not validation["errors"] and validation["all_anchored"]) else "failed",
        acceptance_status="rule_accepted" if not validation["errors"] and validation["all_anchored"] else "needs_review",
        rulebook_version=RULEBOOK_VERSION,
        rulebook_hash=sha256_file(HERE / "rulebooks" / "QKM-RULEBOOK-0.2.json"),
        prompt_version=PROMPT_VERSION,
        prompt_hash=sha256_json({"step1": STEP1_SYSTEM + STEP1_SCHEMA, "step2": STEP2_SYSTEM + STEP2_SCHEMA}),
        model_provider="ollama",
        model_name=args.model,
        model_version=model_meta.get("digest") or "",
        extra={
            "target_records": len(targets),
            "processed_records": len(validation["outputs"]),
            "statuses": validation["statuses"],
            "roles": validation["roles"],
            "accepted_questions": validation["accepted_questions"],
            "mapped_questions": validation["mapped_questions"],
            "no_match": validation["no_match"],
            "needs_review": validation["needs_review"],
            "invalid": validation["invalid"],
            "all_anchored": validation["all_anchored"],
            "files": {
                "inputs": {"path": str(inputs_path), "sha256": sha256_file(inputs_path)},
                "step1": {"path": str(step1_path), "sha256": sha256_file(step1_path)},
                "step2": {"path": str(step2_path), "sha256": sha256_file(step2_path)},
                "results": {"path": str(results_path), "sha256": result_hash},
                "validation": {"path": str(validation_path), "sha256": sha256_file(validation_path)},
            },
        },
    )
    write_json(OUT / "manifest.json", metadata)
    print(json.dumps({"validation": metadata["validation_status"], "statuses": validation["statuses"]}, ensure_ascii=False))
    return 0 if metadata["validation_status"] == "passed" else 1


if __name__ == "__main__":
    raise SystemExit(main())
