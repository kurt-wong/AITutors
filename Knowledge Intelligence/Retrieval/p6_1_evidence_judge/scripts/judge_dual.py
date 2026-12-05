"""P6.1.1 dual-dimension Evidence Judge: topic_relation + claim_support -> grade.

The model never emits a grade; the program derives E0-E3 from the two
dimensions and forces NO_EVIDENCE when the input has no trusted evidence.
Deterministic validation (source ids, exact quotes, trust, consistency) is
shared with the v1 tool.
"""
from __future__ import annotations

import argparse
import json
import sys
import time
from pathlib import Path
from typing import Any, Callable

HERE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(HERE / "scripts"))

import judge as v1  # noqa: E402

DUAL_REQUIRED = ("sample_id", "topic_relation", "claim_support", "relevance_basis",
                 "supported_claims", "missing_claims", "unsupported_claims",
                 "evidence_quotes", "reasoning_summary")
REL = ("RELATED", "UNRELATED")
SUP = ("NONE", "PARTIAL", "SUFFICIENT")


def derive_grade(sample: dict, obj: dict) -> str:
    if not (sample.get("evidence") or []):
        return "NO_EVIDENCE"
    if obj.get("topic_relation") == "UNRELATED":
        return "E0"
    return {"NONE": "E1", "PARTIAL": "E2", "SUFFICIENT": "E3"}.get(
        obj.get("claim_support"), "E1")


def validate_dual(sample: dict, obj: dict) -> tuple[str, list[str]]:
    errs = []
    for key in DUAL_REQUIRED:
        if key not in obj:
            errs.append(f"missing:{key}")
    if errs:
        return "INVALID_JSON", errs
    if obj["topic_relation"] not in REL:
        errs.append("topic_relation_enum")
    if obj["claim_support"] not in SUP:
        errs.append("claim_support_enum")
    for key in ("supported_claims", "missing_claims", "unsupported_claims"):
        if not isinstance(obj.get(key), list) or not all(isinstance(x, str) for x in obj[key]):
            errs.append(f"type:{key}")
    rb = obj.get("relevance_basis")
    if not isinstance(rb, dict) or not all(isinstance(rb.get(k), str) for k in
                                           ("source_id", "quote", "explains")):
        errs.append("type:relevance_basis")
    quotes = obj.get("evidence_quotes")
    if not isinstance(quotes, list) or not all(
            isinstance(q, dict) and all(isinstance(q.get(k), str)
                                        for k in ("source_id", "quote", "supports"))
            for q in quotes):
        errs.append("type:evidence_quotes")
    if not isinstance(obj.get("reasoning_summary"), str) or not obj["reasoning_summary"].strip():
        errs.append("type:reasoning_summary")
    if errs:
        return "INCONSISTENT_OUTPUT", errs
    inputs = {e["source_id"]: e for e in sample.get("evidence") or []}
    if any(e.get("trust_status") != "eligible" for e in inputs.values()):
        return "UNTRUSTED_SOURCE", ["input contains non-eligible evidence"]
    checks = list(quotes) + ([obj["relevance_basis"]] if obj.get("relevance_basis") else [])
    for q in checks:
        sid = q["source_id"]
        if sid not in inputs:
            return "INVALID_SOURCE_ID", [f"unknown source_id:{sid}"]
        if not q["quote"].strip():
            return "INVALID_QUOTE", ["empty quote"]
        if v1.normalise(q["quote"]) not in v1.normalise(inputs[sid].get("text", "")):
            return "INVALID_QUOTE", [f"quote not found in {sid}"]
    if obj["topic_relation"] == "RELATED" and not obj["relevance_basis"]["quote"].strip():
        return "INCONSISTENT_OUTPUT", ["RELATED without relevance_basis"]
    if obj["topic_relation"] == "RELATED" and obj["claim_support"] == "SUFFICIENT" \
            and not obj["evidence_quotes"]:
        return "INCONSISTENT_OUTPUT", ["SUFFICIENT without evidence quote"]
    if obj["topic_relation"] == "UNRELATED" and obj["claim_support"] == "SUFFICIENT":
        return "INCONSISTENT_OUTPUT", ["UNRELATED with SUFFICIENT"]
    return "VALID", []


def judge_dual(sample: dict, model: str, prompt: str,
               client: Callable = v1.call_ollama,
               use_cache: bool = True, retries: int = 1) -> dict[str, Any]:
    prompt_sha = v1.sha(prompt)
    sample_sha = v1.sha(json.dumps(sample, ensure_ascii=False, sort_keys=True))
    key = v1.sha(f"dual|{model}|{prompt_sha}|{sample_sha}")
    cache_path = HERE / "results" / ".cache_dual.jsonl"
    if use_cache and cache_path.exists():
        for line in cache_path.read_text(encoding="utf-8").splitlines():
            rec = json.loads(line)
            if rec.get("key") == key:
                rec["cached"] = True
                return rec
    messages = v1.build_messages(sample, prompt)
    final = None
    attempts = []
    for attempt in range(retries + 1):
        t0 = time.time()
        try:
            raw, meta = client(model, messages)
            parsed = v1.parse_json(raw)
            if parsed is None:
                status, errors = "INVALID_JSON", ["unparseable"]
            else:
                status, errors = validate_dual(sample, parsed)
        except Exception as exc:  # noqa: BLE001
            raw, parsed, meta = "", None, {}
            status, errors = "MODEL_ERROR", [str(exc)[:200]]
        attempts.append({"attempt": attempt + 1, "status": status, "errors": errors,
                         "raw": raw, "seconds": meta.get("seconds")})
        grade = derive_grade(sample, parsed) if parsed else None
        final = {"sample_id": sample["sample_id"], "model": model, "protocol": "dual_v2",
                 "prompt_sha": prompt_sha, "input_sha": sample_sha, "key": key,
                 "status": status, "errors": errors, "parsed": parsed,
                 "derived_grade": grade, "raw": raw,
                 "latency_s": meta.get("seconds"), "attempts": attempts,
                 "cached": False, "created": time.strftime("%Y-%m-%dT%H:%M:%S")}
        if status == "VALID":
            break
    if final and final["status"] != "VALID":
        final["status"] = "RETRY_EXHAUSTED"
        final["errors"] = final["errors"] + ["retry exhausted"]
    if use_cache and final:
        with cache_path.open("a", encoding="utf-8") as fh:
            fh.write(json.dumps(final, ensure_ascii=False) + "\n")
    return final


def run(input_path: Path, model: str, output_path: Path, prompt_path: Path,
        api: str | None = None, use_cache: bool = True) -> dict:
    prompt = prompt_path.read_text(encoding="utf-8")
    client = v1.call_ollama
    if api:
        client = lambda m, msgs: v1.call_openai_api(api, msgs)  # noqa: E731
    samples = [json.loads(x) for x in input_path.read_text(encoding="utf-8").splitlines()
               if x.strip()]
    output_path.parent.mkdir(parents=True, exist_ok=True)
    records = []
    with output_path.open("w", encoding="utf-8") as fh:
        for s in samples:
            rec = judge_dual(s, model, prompt, client=client, use_cache=use_cache)
            records.append(rec)
            fh.write(json.dumps(rec, ensure_ascii=False) + "\n")
    return {"model": model, "samples": len(records),
            "statuses": {st: sum(1 for r in records if r["status"] == st)
                         for st in {r["status"] for r in records}},
            "total_seconds": round(sum(r.get("latency_s") or 0 for r in records), 2),
            "output": str(output_path)}


def main() -> int:
    ap = argparse.ArgumentParser(prog="p6_evidence_judge_dual")
    ap.add_argument("--input", required=True)
    ap.add_argument("--model", required=True)
    ap.add_argument("--output", required=True)
    ap.add_argument("--prompt", default=str(HERE / "prompts" / "evidence_judge_v2_dual.txt"))
    ap.add_argument("--api", choices=["deepseek", "mimo"], default=None)
    ap.add_argument("--no-cache", action="store_true")
    args = ap.parse_args()
    out = run(Path(args.input), args.model, Path(args.output), Path(args.prompt),
              api=args.api, use_cache=not args.no_cache)
    print(json.dumps(out, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
