"""Produce QKM-0.2: rule-based knowledge mapping for all 169 published QCore questions.

Usage (from this directory):
    python build_qkm_0_2.py --limit 2
    python build_qkm_0_2.py                 # full, resumable
    python build_qkm_0_2.py --validate-only
"""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
from pathlib import Path

import requests

HERE = Path(__file__).resolve().parent
KI_ROOT = HERE.parent
KC_ROOT = KI_ROOT / "Knowledge Canonical"
for _path in (KI_ROOT, KC_ROOT):
    if str(_path) not in sys.path:
        sys.path.insert(0, str(_path))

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
from knowledge_intelligence.validation import validate_mappings  # noqa: E402

ASSET_VERSION = "QKM-0.2"
RULEBOOK_VERSION = "QKM-0.2"
PROMPT_VERSION = "QKMP-0.2"
MODEL = "qwythos-9b:latest"
QCORE_API = "http://127.0.0.1:8811"
QCORE_MAPPING = Path(
    r"D:\Project\AITutors\Question Core\data\knowledge_map\question_knowledge_v1.jsonl"
)
BASELINE = Path(
    r"D:\Project\AITutors\Preprocessing\knowledge_foundation\v0.1_usable"
)
SYSTEM_PROMPT = (
    "You are a strict curriculum knowledge mapper for AITutors. Follow the "
    "rulebook exactly. Map a question only to the provided candidate nodes. "
    "Primary is the directly assessed core knowledge; do not force coverage. "
    "Return one JSON object and nothing else."
)

OUTPUT_SCHEMA = """
Return JSON with exactly these fields:
{
  "question_id": "string",
  "revision_id": "string",
  "status": "rule_accepted|no_match|needs_review|invalid",
  "mappings": [
    {
      "node_id": "one of CANDIDATES",
      "role": "primary|secondary|supporting",
      "reason": "why this node is used in the core solving process",
      "evidence_quote": "verbatim text from QUESTION",
      "confidence_level": "high|medium|low",
      "rule_ids": ["QKM-3.1", "..."]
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


def block_text(block: dict) -> str:
    kind = block.get("kind")
    if kind == "text":
        return str(block.get("text") or "")
    if kind == "table":
        cells = block.get("cells") or []
        return " | ".join(str(cell.get("content") or "") for cell in cells)
    if kind == "image":
        return f"[图片 {block.get('asset_id')}]"
    return ""


def detail_text(detail: dict) -> str:
    parts: list[str] = []
    content = detail.get("content") or {}
    for material in content.get("materials") or []:
        text = " ".join(block_text(b) for b in material.get("blocks") or [])
        if text.strip():
            parts.append("[材料] " + text.strip())
    for body in content.get("bodies") or []:
        number = body.get("printed_number")
        parts.append(f"[小问 {number if number is not None else body.get('local_id')}]")
        stem = " ".join(block_text(b) for b in body.get("stem_blocks") or [])
        if stem.strip():
            parts.append(stem.strip())
        for option in body.get("options") or []:
            body_text = " ".join(block_text(b) for b in option.get("blocks") or [])
            if body_text.strip():
                parts.append(f"{option.get('label')}. {body_text.strip()}")
    answers = detail.get("answers") or []
    if answers:
        parts.append("[答案] " + json.dumps(answers, ensure_ascii=False)[:2500])
    explanation = detail.get("explanation_blocks") or []
    if explanation:
        parts.append("[解析] " + " ".join(block_text(b) for b in explanation)[:2500])
    return "\n".join(parts)


def load_node_defs() -> dict[str, dict]:
    nodes = {}
    for path in (BASELINE / "knowledge_nodes").glob("*.jsonl"):
        with path.open(encoding="utf-8") as fh:
            for line in fh:
                if not line.strip():
                    continue
                row = json.loads(line)
                nodes[row["node_id"]] = row
    return nodes


def load_mapping_rows() -> dict[str, dict]:
    rows = {}
    if QCORE_MAPPING.is_file():
        for row in read_jsonl(QCORE_MAPPING):
            rows[str(row.get("question_id"))] = row
    return rows


def fetch_questions() -> list[dict]:
    session = requests.Session()
    session.trust_env = False
    # The Student API paginates before the published filter, so a page can be
    # shorter than ``limit`` while later pages still contain new questions.
    # Deduplicate a bounded set of overlapping offsets instead of trusting the
    # first short page.
    listing: dict[str, dict] = {}
    empty = 0
    for offset in range(0, 501, 25):
        response = session.get(
            f"{QCORE_API}/student/questions", params={"limit": 100, "offset": offset}, timeout=30
        )
        response.raise_for_status()
        batch = response.json().get("questions", [])
        if not batch:
            empty += 1
            if empty >= 2:
                break
            continue
        for item in batch:
            listing[str(item["question_id"])] = item
    if len(listing) != 169:
        raise RuntimeError(f"expected 169 published questions from Student API, got {len(listing)}")
    details = []
    for item in listing.values():
        response = session.get(
            f"{QCORE_API}/student/questions/{item['question_id']}", timeout=30
        )
        response.raise_for_status()
        details.append(response.json())
    return details


def candidate_nodes(
    detail: dict,
    subject: str,
    nodes: list[dict],
    legacy_node_ids: list[str],
    limit: int = 15,
) -> list[dict]:
    text = normalize(detail_text(detail))
    scored: list[tuple[float, dict]] = []
    for node in nodes:
        names = [node.get("canonical_name", "")] + list(node.get("aliases") or [])
        score = 0.0
        for name in names:
            key = normalize(name)
            if len(key) < 2:
                continue
            if key in text:
                score += max(1, len(key))
        if node["node_id"] in legacy_node_ids:
            score += 1000
        if score:
            scored.append((score, node))
    scored.sort(key=lambda item: (-item[0], item[1]["node_id"]))
    picked = [node for _, node in scored[:limit]]
    for node_id in legacy_node_ids:
        row = next((node for _, node in scored if node["node_id"] == node_id), None)
        if row is not None and row not in picked:
            picked.append(row)
    # Last-resort fallback: character bigram overlap for questions with no lexical hit.
    if len(picked) < 6:
        text_bigrams = {text[index : index + 2] for index in range(max(0, len(text) - 1))}
        fallback = []
        for node in nodes:
            key = normalize(node.get("canonical_name", ""))
            grams = {key[index : index + 2] for index in range(max(0, len(key) - 1))}
            overlap = len(grams & text_bigrams)
            if overlap:
                fallback.append((overlap, node))
        fallback.sort(key=lambda item: (-item[0], item[1]["node_id"]))
        for _, node in fallback[:limit]:
            if node not in picked:
                picked.append(node)
    return picked[:limit]


def candidate_block(candidates: list[dict]) -> str:
    lines = []
    for node in candidates:
        lines.append(
            f"- {node['node_id']} | {node.get('canonical_name')} | type={node.get('node_type')} | "
            f"chapter={node.get('chapter_name')} | definition={(node.get('description') or '')[:200]} | "
            f"scope={(node.get('scope') or '')[:140]}"
        )
    return "\n".join(lines)


def build_prompt(rulebook: dict, detail: dict, text: str, candidates: list[dict]) -> str:
    return f"""{rulebook_text(rulebook)}

QUESTION (QCore current published revision):
question_id: {detail['question_id']}
revision_id: {detail['revision_id']}
question_type: {detail.get('question_type')}

{text[:7000]}

CANDIDATE KNOWLEDGE NODES (choose only from this list):
{candidate_block(candidates)}

TASK:
Map the question to at most 3 knowledge nodes. Keep reason <= 120 characters.
evidence_quote must be copied character-for-character from the QUESTION text
(no paraphrase, no LaTeX/subscript changes); prefer a short exact phrase
(<= 200 characters). Primary is the directly assessed
core knowledge (default one; at most two with separate justification).
Secondary is explicitly involved but not the main target. Supporting is a
necessary tool/method/background. Do not map by keyword alone. If no candidate
matches, return status=no_match with empty mappings. If ambiguous, return
needs_review. Evidence quote must be verbatim from the QUESTION text above.

{OUTPUT_SCHEMA}"""


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--limit", type=int, default=0)
    parser.add_argument("--force", action="store_true")
    parser.add_argument("--validate-only", action="store_true")
    parser.add_argument("--model", default=MODEL)
    args = parser.parse_args()

    out_dir = HERE / "v0.2"
    raw_dir = out_dir / "raw"
    raw_dir.mkdir(parents=True, exist_ok=True)
    rulebook = read_json(HERE / "rulebooks" / "QKM-RULEBOOK-0.2.json")
    rulebook_md = HERE / "rulebooks" / "QKM-RULEBOOK-0.2.md"
    rulebook_hash = sha256_file(HERE / "rulebooks" / "QKM-RULEBOOK-0.2.json")
    node_defs = load_node_defs()
    node_index = {
        node_id: {
            "node_id": node_id,
            "subject": row.get("subject"),
            "canonical_name": row.get("canonical_name"),
            "node_type": row.get("node_type"),
            "chapter_name": row.get("chapter_name"),
            "description": row.get("description"),
            "scope": row.get("scope"),
        }
        for node_id, row in node_defs.items()
    }
    nodes_by_subject: dict[str, list[dict]] = {}
    for node_id, row in node_defs.items():
        nodes_by_subject.setdefault(str(row.get("subject")), []).append(node_index[node_id])
    mapping_rows = load_mapping_rows()

    inputs_path = out_dir / "inputs.jsonl"
    if args.validate_only and inputs_path.is_file():
        inputs = read_jsonl(inputs_path)
    else:
        details = fetch_questions()
        inputs = []
        for detail in details:
            qid = str(detail["question_id"])
            legacy = mapping_rows.get(qid, {})
            subject = str(legacy.get("subject") or "")
            if not subject:
                raise RuntimeError(f"no subject for question {qid}")
            legacy_ids = [str(m.get("node_id")) for m in (legacy.get("mappings") or [])]
            candidates = candidate_nodes(
                detail, subject, nodes_by_subject.get(subject, []), legacy_ids
            )
            text = detail_text(detail)
            snapshot = {"detail": detail, "candidate_node_ids": [n["node_id"] for n in candidates]}
            inputs.append(
                {
                    "question_id": qid,
                    "revision_id": str(detail["revision_id"]),
                    "subject": subject,
                    "question_type": str(detail.get("question_type") or ""),
                    "input_sha256": sha256_json(snapshot),
                    "text": text,
                    "candidate_node_ids": [n["node_id"] for n in candidates],
                    "candidates": candidates,
                    "legacy_status": legacy.get("status"),
                    "legacy_node_ids": legacy_ids,
                }
            )
        inputs.sort(key=lambda row: row["question_id"])
        write_jsonl(inputs_path, inputs)
    inputs_by_id = {row["question_id"]: row for row in inputs}

    raw_path = raw_dir / "mappings_raw.jsonl"
    existing = {} if args.force else ({row["question_id"]: row for row in read_jsonl(raw_path)} if raw_path.is_file() else {})

    if not args.validate_only:
        client = OllamaClient(model=args.model, num_predict=1500, timeout=900)
        digest = client.digest()
        print(f"model={args.model} digest={digest} questions={len(inputs)} existing={len(existing)}")
        pending = [row for row in inputs if row["question_id"] not in existing]
        if args.limit:
            pending = pending[: args.limit]
        for index, item in enumerate(pending, start=1):
            prompt = build_prompt(
                rulebook,
                {
                    "question_id": item["question_id"],
                    "revision_id": item["revision_id"],
                    "question_type": item.get("question_type", ""),
                },
                item["text"],
                item["candidates"],
            )
            try:
                parsed, raw, meta = client.generate_json(
                    prompt, system=SYSTEM_PROMPT, num_predict=1500
                )
            except Exception as exc:  # noqa: BLE001
                print(f"[{index}/{len(pending)}] {item['question_id']} ERROR {exc}")
                continue
            parsed["question_id"] = item["question_id"]
            parsed["revision_id"] = item["revision_id"]
            existing[item["question_id"]] = {
                "question_id": item["question_id"],
                "input_sha256": item["input_sha256"],
                "prompt_sha256": hashlib.sha256(prompt.encode("utf-8")).hexdigest(),
                "parsed": parsed,
                "raw": raw,
                "meta": meta,
            }
            write_jsonl(raw_path, [existing[key] for key in sorted(existing)])
            print(f"[{index}/{len(pending)}] {item['question_id']} -> {parsed.get('status')} mappings={len(parsed.get('mappings') or [])}")

    raw_rows = read_jsonl(raw_path) if raw_path.is_file() else []
    outputs = []
    for row in raw_rows:
        parsed = dict(row["parsed"])
        parsed["input_sha256"] = row["input_sha256"]
        outputs.append(parsed)
    validation = validate_mappings(inputs, outputs, node_index)
    results_path = out_dir / "results.jsonl"
    result_hash = write_jsonl(results_path, validation["outputs"])
    validation_path = out_dir / "validation.json"
    write_json(
        validation_path,
        {
            "ok": validation["ok"],
            "errors": validation["errors"],
            "statuses": validation["statuses"],
            "roles": validation["roles"],
            "accepted_questions": validation["accepted_questions"],
            "mapped_questions": validation["mapped_questions"],
            "no_match": validation["no_match"],
            "needs_review": validation["needs_review"],
            "invalid": validation["invalid"],
            "missing_outputs": validation["missing_outputs"],
        },
    )
    model_meta = raw_rows[0]["meta"] if raw_rows else {}
    metadata = asset_metadata(
        asset_type="question_mapping",
        asset_version=ASSET_VERSION,
        input_asset_versions={"knowledge_canonical": "KFC-0.1", "qcore_mapping": "km-v1-lexical-20261130"},
        input_hashes={
            "knowledge_canonical_manifest": sha256_file(KI_ROOT / "Knowledge Canonical" / "manifest.json"),
            "knowledge_foundation_manifest": sha256_file(BASELINE / "manifest.json"),
            "qcore_mapping": sha256_file(QCORE_MAPPING),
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
            "statuses": validation["statuses"],
            "roles": validation["roles"],
            "accepted_questions": validation["accepted_questions"],
            "mapped_questions": validation["mapped_questions"],
            "no_match": validation["no_match"],
            "needs_review": validation["needs_review"],
            "invalid": validation["invalid"],
            "files": {
                "inputs": {"path": str(inputs_path), "sha256": sha256_file(inputs_path)},
                "raw": (
                    {"path": str(raw_path), "sha256": sha256_file(raw_path)}
                    if raw_path.is_file()
                    else {"path": str(raw_path), "sha256": ""}
                ),
                "results": {"path": str(results_path), "sha256": result_hash},
                "validation": {"path": str(validation_path), "sha256": sha256_file(validation_path)},
                "rulebook_md": {"path": str(rulebook_md), "sha256": sha256_file(rulebook_md)},
            },
        },
    )
    write_json(out_dir / "manifest.json", metadata)
    print(json.dumps({k: metadata[k] for k in ("validation_status", "acceptance_status")}, ensure_ascii=False))
    print(json.dumps(validation["statuses"], ensure_ascii=False))
    print("errors", len(validation["errors"]))
    return 0 if validation["ok"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
