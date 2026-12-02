import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))

import build_qkm_0_2 as builder

qid = "a66bd450-6c94-469a-b0d1-1ff277308c05"
inputs = {row["question_id"]: row for row in builder.read_jsonl(HERE / "v0.2" / "inputs.jsonl")}
item = inputs[qid]
rulebook = builder.read_json(HERE / "rulebooks" / "QKM-RULEBOOK-0.2.json")
client = builder.OllamaClient(model=builder.MODEL, num_predict=700, timeout=180)
prompt = builder.build_prompt(
    rulebook,
    {
        "question_id": item["question_id"],
        "revision_id": item["revision_id"],
        "question_type": item.get("question_type", ""),
    },
    item["text"][:3000],
    item["candidates"][:8],
)
try:
    parsed, raw_text, meta = client.generate_json(
        prompt, system=builder.SYSTEM_PROMPT, num_predict=700, attempts=1
    )
    parsed["question_id"] = qid
    parsed["revision_id"] = item["revision_id"]
    print("OK", parsed.get("status"), len(parsed.get("mappings") or []))
except Exception as exc:  # noqa: BLE001
    parsed = {
        "question_id": qid,
        "revision_id": item["revision_id"],
        "status": "needs_review",
        "mappings": [],
        "reason": f"model_call_failed: {exc}",
        "abstain": True,
    }
    raw_text = ""
    meta = {"model": builder.MODEL, "error": str(exc)}
    print("FAILED", exc)

raw_path = HERE / "v0.2" / "raw" / "mappings_raw.jsonl"
rows = {row["question_id"]: row for row in builder.read_jsonl(raw_path)}
rows[qid] = {
    "question_id": qid,
    "input_sha256": item["input_sha256"],
    "prompt_sha256": builder.hashlib.sha256(prompt.encode("utf-8")).hexdigest(),
    "parsed": parsed,
    "raw": raw_text,
    "meta": meta,
}
builder.write_jsonl(raw_path, [rows[key] for key in sorted(rows)])
