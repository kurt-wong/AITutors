"""Targeted retry with strict anchor/confidence instructions."""

from __future__ import annotations

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))

import build_qkm_0_3 as builder

RETRY = {
    "49153070-45cf-46f6-8bf7-ced51a1581a4",
    "51937d94-1d26-41ce-924b-1b9552d7cd74",
}
targets = {row["question_id"]: row for row in builder.read_jsonl(HERE / "v0.3" / "inputs.jsonl")}
step1 = {row["question_id"]: row for row in builder.read_jsonl(HERE / "v0.3" / "raw" / "step1.jsonl")}
step2_path = HERE / "v0.3" / "raw" / "step2.jsonl"
rows = {row["question_id"]: row for row in builder.read_jsonl(step2_path)}
rulebook = builder.read_json(HERE / "rulebooks" / "QKM-RULEBOOK-0.2.json")
client = builder.OllamaClient(model=builder.MODEL, num_predict=1400, timeout=420)

for qid in sorted(RETRY):
    target = targets[qid]
    selected_ids = [str(x) for x in (step1[qid]["parsed"].get("anchor_ids") or [])]
    selected = [anchor for anchor in target["anchors"] if anchor["anchor_id"] in selected_ids]
    ids = [anchor["anchor_id"] for anchor in selected]
    prompt = builder.step2_prompt(rulebook, target, selected) + (
        f"\n\nSTRICT: evidence_anchor_ids may only use these ids: {ids}. "
        "Node_id must be copied from CANDIDATE including the subject segment. "
        "Use confidence high or medium; if uncertain return needs_review. "
        "At most 3 mappings, reason <= 100 chars, valid complete JSON."
    )
    try:
        parsed, raw, meta = client.generate_json(
            prompt, system=builder.STEP2_SYSTEM, num_predict=1400, attempts=2
        )
    except Exception as exc:  # noqa: BLE001
        print(qid, "FAILED", str(exc)[:140])
        continue
    parsed["question_id"] = qid
    parsed["revision_id"] = target["revision_id"]
    for mapping in parsed.get("mappings") or []:
        original = str(mapping.get("node_id") or "")
        node = original.split("|")[0].strip()
        if node in target["candidate_node_ids"]:
            mapping["node_id"] = node
        else:
            parts = node.split(":")
            matches = [
                candidate
                for candidate in target["candidate_node_ids"]
                if candidate.split(":")[-1] == parts[-1]
            ]
            if len(matches) == 1:
                mapping["node_id"] = matches[0]
                mapping["node_id_repaired_from"] = original
    rows[qid] = {
        "question_id": qid,
        "input_sha256": target["input_sha256"],
        "parsed": parsed,
        "raw": raw,
        "meta": meta,
    }
    builder.write_jsonl(step2_path, [rows[key] for key in sorted(rows)])
    print(qid, "->", parsed.get("status"), [m.get("node_id") for m in parsed.get("mappings") or []])
