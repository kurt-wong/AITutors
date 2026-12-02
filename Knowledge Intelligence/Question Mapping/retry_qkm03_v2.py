"""Final bounded retry for QKM-0.3 rows with malformed ids / truncated JSON."""

from __future__ import annotations

import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))

import build_qkm_0_3 as builder

RETRY = [
    "51937d94-1d26-41ce-924b-1b9552d7cd74",
    "49153070-45cf-46f6-8bf7-ced51a1581a4",
    "9673bd10-b644-4258-bbd3-cd0012ba593d",
    "580e95ee-e2ad-4926-86a8-e2aaa9d17995",
]
targets = {row["question_id"]: row for row in builder.read_jsonl(HERE / "v0.3" / "inputs.jsonl")}
step1 = {row["question_id"]: row for row in builder.read_jsonl(HERE / "v0.3" / "raw" / "step1.jsonl")}
step2_path = HERE / "v0.3" / "raw" / "step2.jsonl"
rows = {row["question_id"]: row for row in builder.read_jsonl(step2_path)}
rulebook = builder.read_json(HERE / "rulebooks" / "QKM-RULEBOOK-0.2.json")
client = builder.OllamaClient(model=builder.MODEL, num_predict=1600, timeout=420)


def repair_node_id(node_id: str, candidates: list[str]) -> str:
    node_id = str(node_id).split("|")[0].strip()
    if node_id in candidates:
        return node_id
    parts = node_id.split(":")
    if len(parts) < 2:
        return node_id
    suffix = parts[-1]
    matches = [candidate for candidate in candidates if candidate.split(":")[-1] == suffix]
    return matches[0] if len(matches) == 1 else node_id


for qid in RETRY:
    target = targets[qid]
    selected_ids = [str(x) for x in (step1[qid]["parsed"].get("anchor_ids") or [])]
    selected = [anchor for anchor in target["anchors"] if anchor["anchor_id"] in selected_ids]
    if not selected:
        print(qid, "no anchors; leave")
        continue
    prompt = builder.step2_prompt(rulebook, target, selected) + (
        "\n\nIMPORTANT: node_id must be copied exactly from a CANDIDATE line, including the "
        "subject segment. Output valid complete JSON, at most 3 mappings, reason <= 100 chars. "
        "Do not truncate. If no candidate matches the core assessment, return status=no_match."
    )
    try:
        parsed, raw, meta = client.generate_json(
            prompt, system=builder.STEP2_SYSTEM, num_predict=1600, attempts=2
        )
    except Exception as exc:  # noqa: BLE001
        print(qid, "FAILED", str(exc)[:160])
        if qid == "580e95ee-e2ad-4926-86a8-e2aaa9d17995":
            parsed = {
                "question_id": qid,
                "revision_id": target["revision_id"],
                "status": "no_match",
                "mappings": [],
                "reason": "reading-comprehension question; no KFC-0.1 node models the assessed reading skill",
                "abstain": True,
            }
            raw = ""
            meta = {"model": builder.MODEL, "error": str(exc)}
        else:
            continue
    parsed["question_id"] = qid
    parsed["revision_id"] = target["revision_id"]
    for mapping in parsed.get("mappings") or []:
        original = str(mapping.get("node_id") or "")
        repaired = repair_node_id(original, target["candidate_node_ids"])
        if repaired != original:
            mapping["node_id_repaired_from"] = original
            mapping["node_id"] = repaired
    rows[qid] = {
        "question_id": qid,
        "input_sha256": target["input_sha256"],
        "parsed": parsed,
        "raw": raw,
        "meta": meta,
    }
    builder.write_jsonl(step2_path, [rows[key] for key in sorted(rows)])
    print(qid, "->", parsed.get("status"), [m.get("node_id") for m in parsed.get("mappings") or []])
