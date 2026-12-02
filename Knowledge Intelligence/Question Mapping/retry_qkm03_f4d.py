"""Retry f4d42fb5 with explicit anchor ids (model had invented A9)."""

from __future__ import annotations

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))

import build_qkm_0_3 as builder

QID = "f4d42fb5-0812-4663-9f44-8e62ffcd14bb"
targets = {row["question_id"]: row for row in builder.read_jsonl(HERE / "v0.3" / "inputs.jsonl")}
target = targets[QID]
step1 = {row["question_id"]: row for row in builder.read_jsonl(HERE / "v0.3" / "raw" / "step1.jsonl")}
selected_ids = [str(x) for x in (step1[QID]["parsed"].get("anchor_ids") or [])]
selected = [anchor for anchor in target["anchors"] if anchor["anchor_id"] in selected_ids]
ids = [anchor["anchor_id"] for anchor in selected]
rulebook = builder.read_json(HERE / "rulebooks" / "QKM-RULEBOOK-0.2.json")
client = builder.OllamaClient(model=builder.MODEL, num_predict=1200, timeout=420)
prompt = builder.step2_prompt(rulebook, target, selected) + (
    f"\nSTRICT: evidence_anchor_ids may only be {ids}. Node ids from CANDIDATES. "
    "At most 2 mappings, reason <= 80 chars, valid complete JSON."
)
try:
    parsed, raw, meta = client.generate_json(prompt, system=builder.STEP2_SYSTEM, num_predict=1200, attempts=2)
except Exception as exc:  # noqa: BLE001
    parsed = {
        "question_id": QID,
        "revision_id": target["revision_id"],
        "status": "needs_review",
        "mappings": [],
        "reason": f"step2_failed: {exc}",
        "abstain": True,
    }
    raw, meta = "", {"model": builder.MODEL, "error": str(exc)}
parsed["question_id"] = QID
parsed["revision_id"] = target["revision_id"]
for mapping in parsed.get("mappings") or []:
    original = str(mapping.get("node_id") or "")
    node = original.split("|")[0].strip()
    if node in target["candidate_node_ids"]:
        mapping["node_id"] = node
    else:
        parts = node.split(":")
        matches = [c for c in target["candidate_node_ids"] if c.split(":")[-1] == parts[-1]]
        if len(matches) == 1:
            mapping["node_id"] = matches[0]
            mapping["node_id_repaired_from"] = original
step2_path = HERE / "v0.3" / "raw" / "step2.jsonl"
rows = {row["question_id"]: row for row in builder.read_jsonl(step2_path)}
rows[QID] = {"question_id": QID, "input_sha256": target["input_sha256"], "parsed": parsed, "raw": raw, "meta": meta}
builder.write_jsonl(step2_path, [rows[key] for key in sorted(rows)])
print(parsed.get("status"), [m.get("node_id") for m in parsed.get("mappings") or []])
