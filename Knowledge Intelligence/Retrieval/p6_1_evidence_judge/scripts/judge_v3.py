"""P6.1.2 Evidence Judge v3: four-way assessment with E1 = RELATED_EXPANSION.

The model never emits a grade; the program maps:
SUFFICIENT->E3, PARTIAL->E2, RELATED_EXPANSION->E1, UNRELATED->E0,
and forces NO_EVIDENCE when the input has no trusted evidence.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any, Callable

HERE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(HERE / "scripts"))

import judge as v1  # noqa: E402

ASSESS = ("SUFFICIENT", "PARTIAL", "RELATED_EXPANSION", "UNRELATED")
MAP = {"SUFFICIENT": "E3", "PARTIAL": "E2",
       "RELATED_EXPANSION": "E1", "UNRELATED": "E0"}
REQUIRED = ("sample_id", "assessment", "relevance_basis", "supported_claims",
            "missing_claims", "evidence_quotes", "reasoning_summary")


def derive(sample: dict, obj: dict) -> str:
    if not (sample.get("evidence") or []):
        return "NO_EVIDENCE"
    return MAP.get(obj.get("assessment"), "E0")


def validate(sample: dict, obj: dict) -> tuple[str, list[str]]:
    errs = []
    for key in REQUIRED:
        if key not in obj:
            errs.append(f"missing:{key}")
    if errs:
        return "INVALID_JSON", errs
    if obj["assessment"] not in ASSESS:
        errs.append("assessment_enum")
    for key in ("supported_claims", "missing_claims"):
        if not isinstance(obj.get(key), list) or not all(isinstance(x, str) for x in obj[key]):
            errs.append(f"type:{key}")
    if not isinstance(obj.get("evidence_quotes"), list) or not all(
            isinstance(q, dict) and all(isinstance(q.get(k), str)
                                        for k in ("source_id", "quote", "supports"))
            for q in obj["evidence_quotes"]):
        errs.append("type:evidence_quotes")
    rb = obj.get("relevance_basis")
    if rb is not None and not (isinstance(rb, dict) and all(
            isinstance(rb.get(k), str) for k in ("source_id", "quote", "explains"))):
        errs.append("type:relevance_basis")
    if not isinstance(obj.get("reasoning_summary"), str) or not obj["reasoning_summary"].strip():
        errs.append("type:reasoning_summary")
    if errs:
        return "INCONSISTENT_OUTPUT", errs
    if not (sample.get("evidence") or []):
        # No trusted evidence: grade is forced by the program, not judged.
        return "VALID", []
    inputs = {e["source_id"]: e for e in sample.get("evidence") or []}
    if any(e.get("trust_status") != "eligible" for e in inputs.values()):
        return "UNTRUSTED_SOURCE", ["input contains non-eligible evidence"]
    checks = list(obj["evidence_quotes"])
    if rb:
        checks.append(rb)
    for q in checks:
        sid = q["source_id"]
        if sid not in inputs:
            return "INVALID_SOURCE_ID", [f"unknown source_id:{sid}"]
        if not q["quote"].strip():
            return "INVALID_QUOTE", ["empty quote"]
        if v1.normalise(q["quote"]) not in v1.normalise(inputs[sid].get("text", "")):
            return "INVALID_QUOTE", [f"quote not found in {sid}"]
    if obj["assessment"] != "UNRELATED" and not rb:
        return "INCONSISTENT_OUTPUT", ["non-UNRELATED without relevance_basis"]
    if obj["assessment"] in ("SUFFICIENT", "PARTIAL") and not obj["evidence_quotes"]:
        return "INCONSISTENT_OUTPUT", ["support claim without evidence quote"]
    return "VALID", []


def judge(sample: dict, model: str, prompt: str,
          client: Callable = v1.call_ollama, use_cache: bool = True,
          retries: int = 1) -> dict[str, Any]:
    import time
    prompt_sha = v1.sha(prompt)
    sample_sha = v1.sha(json.dumps(sample, ensure_ascii=False, sort_keys=True))
    key = v1.sha(f"v3|{model}|{prompt_sha}|{sample_sha}")
    cache_path = HERE / "results" / ".cache_v3.jsonl"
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
                status, errors = validate(sample, parsed)
        except Exception as exc:  # noqa: BLE001
            raw, parsed, meta = "", None, {}
            status, errors = "MODEL_ERROR", [str(exc)[:200]]
        attempts.append({"attempt": attempt + 1, "status": status,
                         "errors": errors, "raw": raw, "seconds": meta.get("seconds")})
        final = {"sample_id": sample["sample_id"], "model": model, "protocol": "v3",
                 "prompt_sha": prompt_sha, "input_sha": sample_sha, "key": key,
                 "status": status, "errors": errors, "parsed": parsed,
                 "derived_grade": derive(sample, parsed) if parsed else None,
                 "raw": raw, "latency_s": meta.get("seconds"),
                 "attempts": attempts, "cached": False,
                 "created": time.strftime("%Y-%m-%dT%H:%M:%S")}
        if status == "VALID":
            break
    if final and final["status"] != "VALID":
        final["status"] = "RETRY_EXHAUSTED"
        final["errors"] = final["errors"] + ["retry exhausted"]
    if use_cache and final:
        cache_path.parent.mkdir(parents=True, exist_ok=True)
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
            rec = judge(s, model, prompt, client=client, use_cache=use_cache)
            records.append(rec)
            fh.write(json.dumps(rec, ensure_ascii=False) + "\n")
    return {"model": model, "samples": len(records),
            "statuses": {st: sum(1 for r in records if r["status"] == st)
                         for st in {r["status"] for r in records}},
            "total_seconds": round(sum(r.get("latency_s") or 0 for r in records), 2),
            "output": str(output_path)}


def main() -> int:
    ap = argparse.ArgumentParser(prog="p6_evidence_judge_v3")
    ap.add_argument("--input", required=True)
    ap.add_argument("--model", required=True)
    ap.add_argument("--output", required=True)
    ap.add_argument("--prompt", default=str(HERE / "prompts" / "evidence_judge_v3.txt"))
    ap.add_argument("--api", choices=["deepseek", "mimo"], default=None)
    ap.add_argument("--no-cache", action="store_true")
    args = ap.parse_args()
    out = run(Path(args.input), args.model, Path(args.output), Path(args.prompt),
              api=args.api, use_cache=not args.no_cache)
    print(json.dumps(out, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
