"""Re-run one QKM-0.3 row whose anchors were answer-JSON metadata."""

from __future__ import annotations

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))

import build_qkm_0_3 as builder

QID = "69dd6feb-dfc7-4325-ba9d-edd26b74d675"
targets = {row["question_id"]: row for row in builder.read_jsonl(HERE / "v0.3" / "inputs.jsonl")}
target = targets[QID]
target["anchors"] = [
    anchor
    for anchor in builder.extract_anchors(target["text"])
    if builder._substantive_anchor(anchor["text"])
]
builder.write_jsonl(HERE / "v0.3" / "inputs.jsonl", [targets[key] for key in sorted(targets)])

step1_path = HERE / "v0.3" / "raw" / "step1.jsonl"
step2_path = HERE / "v0.3" / "raw" / "step2.jsonl"
step1 = {row["question_id"]: row for row in builder.read_jsonl(step1_path)}
step2 = {row["question_id"]: row for row in builder.read_jsonl(step2_path)}
step1.pop(QID, None)
step2.pop(QID, None)
rulebook = builder.read_json(HERE / "rulebooks" / "QKM-RULEBOOK-0.2.json")
client = builder.OllamaClient(model=builder.MODEL, num_predict=1000, timeout=420)

parsed1, raw1, meta1 = client.generate_json(
    builder.step1_prompt(target), system=builder.STEP1_SYSTEM, num_predict=900
)
step1[QID] = {"question_id": QID, "input_sha256": target["input_sha256"], "parsed": parsed1, "raw": raw1, "meta": meta1}
builder.write_jsonl(step1_path, [step1[key] for key in sorted(step1)])
selected_ids = [str(x) for x in (parsed1.get("anchor_ids") or [])]
selected = [anchor for anchor in target["anchors"] if anchor["anchor_id"] in selected_ids]
print("anchors", selected_ids)
if not selected:
    raise SystemExit("no anchors selected")
short_target = dict(target)
short_target["text"] = target["text"][:4000]
try:
    parsed2, raw2, meta2 = client.generate_json(
        builder.step2_prompt(rulebook, short_target, selected)
        + "\nUse at most 2 mappings, reason <= 80 chars, valid complete JSON.",
        system=builder.STEP2_SYSTEM,
        num_predict=1200,
        attempts=2,
    )
except Exception as exc:  # noqa: BLE001
    parsed2 = {
        "question_id": QID,
        "revision_id": target["revision_id"],
        "status": "needs_review",
        "mappings": [],
        "reason": f"step2_failed_after_anchor_filter: {exc}",
        "abstain": True,
    }
    raw2, meta2 = "", {"model": builder.MODEL, "error": str(exc)}
parsed2["question_id"] = QID
parsed2["revision_id"] = target["revision_id"]
for mapping in parsed2.get("mappings") or []:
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
step2[QID] = {"question_id": QID, "input_sha256": target["input_sha256"], "parsed": parsed2, "raw": raw2, "meta": meta2}
builder.write_jsonl(step2_path, [step2[key] for key in sorted(step2)])
print("status", parsed2.get("status"), [m.get("node_id") for m in parsed2.get("mappings") or []])
