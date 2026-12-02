"""Retry QKM-0.3 rows whose step-2 JSON was truncated by the model output limit."""

from __future__ import annotations

import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))

import build_qkm_0_3 as builder

RETRY = {
    "15451cd2-2f53-44cc-8864-206ddb3a05e2",
    "2ef18799-b33d-45e7-a823-935f0b158907",
    "580e95ee-e2ad-4926-86a8-e2aaa9d17995",
    "9673bd10-b644-4258-bbd3-cd0012ba593d",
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
    if not selected:
        print(qid, "no anchors; skip")
        continue
    prompt = builder.step2_prompt(rulebook, target, selected) + (
        "\n\nOutput must be valid complete JSON. Use at most 2 mappings, reason <= 100 chars. "
        "Do not truncate the JSON. If no candidate matches, return status=no_match."
    )
    try:
        parsed, raw, meta = client.generate_json(
            prompt, system=builder.STEP2_SYSTEM, num_predict=1400, attempts=2
        )
    except Exception as exc:  # noqa: BLE001
        print(qid, "FAILED", exc)
        continue
    parsed["question_id"] = qid
    parsed["revision_id"] = target["revision_id"]
    rows[qid] = {
        "question_id": qid,
        "input_sha256": target["input_sha256"],
        "parsed": parsed,
        "raw": raw,
        "meta": meta,
    }
    builder.write_jsonl(step2_path, [rows[key] for key in sorted(rows)])
    print(qid, "->", parsed.get("status"), [m.get("node_id") for m in parsed.get("mappings") or []])
