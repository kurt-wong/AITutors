"""Retry one QKM-0.3 record that used a malformed node id."""

from __future__ import annotations

import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))

import build_qkm_0_3 as builder

qid = "51937d94-1d26-41ce-924b-1b9552d7cd74"
targets = {row["question_id"]: row for row in builder.read_jsonl(HERE / "v0.3" / "inputs.jsonl")}
target = targets[qid]
step1 = {row["question_id"]: row for row in builder.read_jsonl(HERE / "v0.3" / "raw" / "step1.jsonl")}
selected_ids = [str(x) for x in (step1[qid]["parsed"].get("anchor_ids") or [])]
selected = [anchor for anchor in target["anchors"] if anchor["anchor_id"] in selected_ids]
rulebook = builder.read_json(HERE / "rulebooks" / "QKM-RULEBOOK-0.2.json")
client = builder.OllamaClient(model=builder.MODEL, num_predict=800, timeout=300)
prompt = builder.step2_prompt(rulebook, target, selected) + (
    "\n\nIMPORTANT: node_id must be copied exactly from a CANDIDATE line, including the "
    "subject segment (e.g. kfch2:生物:...). Never shorten or invent a node id."
)
parsed, raw, meta = client.generate_json(prompt, system=builder.STEP2_SYSTEM, num_predict=800)
parsed["question_id"] = qid
parsed["revision_id"] = target["revision_id"]
print("status", parsed.get("status"), "mappings", [m.get("node_id") for m in parsed.get("mappings") or []])

step2_path = HERE / "v0.3" / "raw" / "step2.jsonl"
rows = {row["question_id"]: row for row in builder.read_jsonl(step2_path)}
rows[qid] = {
    "question_id": qid,
    "input_sha256": target["input_sha256"],
    "parsed": parsed,
    "raw": raw,
    "meta": meta,
}
builder.write_jsonl(step2_path, [rows[key] for key in sorted(rows)])
