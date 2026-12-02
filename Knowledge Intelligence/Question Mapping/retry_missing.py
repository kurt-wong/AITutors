"""Bounded retry for question rows whose first pass failed or timed out."""

from __future__ import annotations

import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))

import build_qkm_0_2 as builder  # noqa: E402

raw_path = HERE / "v0.2" / "raw" / "mappings_raw.jsonl"
inputs = builder.read_jsonl(HERE / "v0.2" / "inputs.jsonl")
raw = {row["question_id"]: row for row in builder.read_jsonl(raw_path)} if raw_path.is_file() else {}
rulebook = builder.read_json(HERE / "rulebooks" / "QKM-RULEBOOK-0.2.json")
missing = [row for row in inputs if row["question_id"] not in raw]
print("missing", [row["question_id"] for row in missing])

client = builder.OllamaClient(model=builder.MODEL, num_predict=900, timeout=240)
for item in missing:
    candidates = item["candidates"][:12]
    text = item["text"][:4500]
    prompt = builder.build_prompt(
        rulebook,
        {
            "question_id": item["question_id"],
            "revision_id": item["revision_id"],
            "question_type": item.get("question_type", ""),
        },
        text,
        candidates,
    )
    try:
        parsed, raw_text, meta = client.generate_json(
            prompt, system=builder.SYSTEM_PROMPT, num_predict=900, attempts=2
        )
        parsed["question_id"] = item["question_id"]
        parsed["revision_id"] = item["revision_id"]
        print(item["question_id"], "->", parsed.get("status"), len(parsed.get("mappings") or []))
    except Exception as exc:  # noqa: BLE001
        parsed = {
            "question_id": item["question_id"],
            "revision_id": item["revision_id"],
            "status": "needs_review",
            "mappings": [],
            "reason": f"model_call_failed: {exc}",
            "abstain": True,
        }
        raw_text = ""
        meta = {"model": builder.MODEL, "error": str(exc)}
        print(item["question_id"], "FAILED -> needs_review")
    raw[item["question_id"]] = {
        "question_id": item["question_id"],
        "input_sha256": item["input_sha256"],
        "prompt_sha256": builder.hashlib.sha256(prompt.encode("utf-8")).hexdigest(),
        "parsed": parsed,
        "raw": raw_text,
        "meta": meta,
    }
    builder.write_jsonl(raw_path, [raw[key] for key in sorted(raw)])

print("raw_rows", len(raw))
