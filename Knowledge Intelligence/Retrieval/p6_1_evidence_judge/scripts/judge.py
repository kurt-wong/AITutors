"""P6.1 minimal offline Evidence Judge.

Only file I/O + Ollama HTTP; no service, no database, no production path.
Deterministic validation is independent of the model's semantic judgement.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
import time
import urllib.request
from pathlib import Path
from typing import Any, Callable

HERE = Path(__file__).resolve().parents[1]
GRADES = ("E3", "E2", "E1", "E0", "NO_EVIDENCE")
REQUIRED = ("sample_id", "grade", "supported_claims", "missing_claims",
            "unsupported_claims", "contradiction_detected",
            "multi_evidence_required", "evidence_quotes", "reasoning_summary")
OLLAMA = "http://127.0.0.1:11434/api/chat"


def sha(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()[:16]


def normalise(text: str) -> str:
    return re.sub(r"\s+", "", text or "")


def load_samples(path: Path) -> list[dict[str, Any]]:
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


def build_messages(sample: dict[str, Any], prompt: str) -> list[dict[str, str]]:
    ev_lines = []
    for e in sample.get("evidence") or []:
        ev_lines.append(
            f"<evidence source_id=\"{e['source_id']}\" page=\"{e.get('pdf_page')}\">\n"
            f"{e.get('text', '')}\n</evidence>")
    if not ev_lines:
        ev_lines.append("（无可用证据）")
    user = (
        f"sample_id: {sample['sample_id']}\n"
        f"学科: {sample.get('subject', '')}\n"
        f"问题: {sample['query']}\n\n"
        f"证据:\n" + "\n".join(ev_lines) +
        "\n\n请按协议输出 JSON。"
    )
    return [{"role": "system", "content": prompt}, {"role": "user", "content": user}]


def call_ollama(model: str, messages: list[dict[str, str]],
                timeout: int = 240) -> tuple[str, dict[str, Any]]:
    body = {
        "model": model,
        "messages": messages,
        "stream": False,
        "think": False,
        "format": "json",
        "options": {"temperature": 0, "top_p": 0.9, "num_ctx": 8192,
                    "num_predict": 900},
    }
    req = urllib.request.Request(OLLAMA, data=json.dumps(body, ensure_ascii=False).encode(),
                                 headers={"Content-Type": "application/json"}, method="POST")
    t0 = time.time()
    with urllib.request.urlopen(req, timeout=timeout) as r:
        data = json.loads(r.read().decode())
    text = (data.get("message") or {}).get("content") or ""
    meta = {"seconds": round(time.time() - t0, 3),
            "eval_count": data.get("eval_count"),
            "prompt_eval_count": data.get("prompt_eval_count")}
    return text, meta


def _catalog_key(provider: str) -> str:
    import os
    path = Path(os.environ.get(
        "P61_MODEL_CATALOG",
        r"D:\Project\AITutors\DeepTutor\data\user\settings\model_catalog.json"))
    cat = json.loads(path.read_text(encoding="utf-8"))
    for c in cat.get("connections", []):
        if c.get("provider") == provider:
            return c.get("api_key") or ""
    raise RuntimeError(f"provider not configured: {provider}")


API_MODELS = {
    "deepseek": ("https://api.deepseek.com", "deepseek-flash"),
    "mimo": ("https://api.xiaomimimo.com/v1", "mimo-v2.6-flash"),
}


def call_openai_api(provider: str, messages: list[dict[str, str]],
                    timeout: int = 180) -> tuple[str, dict[str, Any]]:
    """OpenAI-compatible call (DeepSeek / Xiaomi MIMO); key read from catalog."""
    base, model = API_MODELS[provider]
    key = _catalog_key({"mimo": "xiaomi_mimo"}.get(provider, provider))
    body = {"model": model, "messages": messages, "temperature": 0,
            "response_format": {"type": "json_object"}}
    req = urllib.request.Request(base.rstrip("/") + "/chat/completions",
                                 data=json.dumps(body, ensure_ascii=False).encode(),
                                 headers={"Content-Type": "application/json",
                                          "Authorization": f"Bearer {key}"},
                                 method="POST")
    t0 = time.time()
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            data = json.loads(r.read().decode())
    except urllib.error.HTTPError as exc:
        if exc.code == 400:  # response_format unsupported
            body.pop("response_format", None)
            req = urllib.request.Request(base.rstrip("/") + "/chat/completions",
                                         data=json.dumps(body, ensure_ascii=False).encode(),
                                         headers={"Content-Type": "application/json",
                                                  "Authorization": f"Bearer {key}"},
                                         method="POST")
            with urllib.request.urlopen(req, timeout=timeout) as r:
                data = json.loads(r.read().decode())
        else:
            raise
    text = ((data.get("choices") or [{}])[0].get("message") or {}).get("content") or ""
    usage = data.get("usage") or {}
    return text, {"seconds": round(time.time() - t0, 3),
                  "eval_count": usage.get("completion_tokens"),
                  "prompt_eval_count": usage.get("prompt_tokens"),
                  "provider": provider, "api_model": model}


def parse_json(text: str) -> dict[str, Any] | None:
    t = (text or "").strip()
    t = re.sub(r"^```(?:json)?\s*|\s*```$", "", t)
    try:
        obj = json.loads(t)
    except Exception:
        start = t.find("{")
        end = t.rfind("}")
        if start < 0 or end <= start:
            return None
        try:
            obj = json.loads(t[start:end + 1])
        except Exception:
            return None
    return obj if isinstance(obj, dict) else None


def _schema_errors(obj: dict[str, Any]) -> list[str]:
    errs = []
    for key in REQUIRED:
        if key not in obj:
            errs.append(f"missing:{key}")
    if not errs:
        if not isinstance(obj["sample_id"], str):
            errs.append("type:sample_id")
        if obj.get("grade") not in GRADES:
            errs.append("grade_enum")
        for key in ("supported_claims", "missing_claims", "unsupported_claims"):
            if not isinstance(obj.get(key), list) or not all(isinstance(x, str) for x in obj[key]):
                errs.append(f"type:{key}")
        for key in ("contradiction_detected", "multi_evidence_required"):
            if not isinstance(obj.get(key), bool):
                errs.append(f"type:{key}")
        if not isinstance(obj.get("evidence_quotes"), list):
            errs.append("type:evidence_quotes")
        else:
            for q in obj["evidence_quotes"]:
                if not isinstance(q, dict) or not all(
                        isinstance(q.get(k), str) for k in ("source_id", "quote", "supports")):
                    errs.append("type:evidence_quotes.item")
                    break
                if len(q.get("quote", "").strip()) < 2:
                    errs.append("quote_too_short")
                    break
        if not isinstance(obj.get("reasoning_summary"), str) or not obj["reasoning_summary"].strip():
            errs.append("type:reasoning_summary")
    return errs


def validate(sample: dict[str, Any], obj: dict[str, Any]) -> tuple[str, list[str]]:
    """Return (status, errors). Status VALID only when every deterministic check passes."""
    errs = _schema_errors(obj)
    if errs:
        kind = "INVALID_JSON" if any(e.startswith("missing:") for e in errs) else "INCONSISTENT_OUTPUT"
        return kind, errs
    inputs = {e["source_id"]: e for e in sample.get("evidence") or []}
    if any(e.get("trust_status") != "eligible" for e in inputs.values()):
        return "UNTRUSTED_SOURCE", ["input contains non-eligible evidence"]
    for q in obj["evidence_quotes"]:
        sid = q["source_id"]
        if sid not in inputs:
            return "INVALID_SOURCE_ID", [f"unknown source_id:{sid}"]
        if normalise(q["quote"]) not in normalise(inputs[sid].get("text", "")):
            return "INVALID_QUOTE", [f"quote not found in {sid}"]
    grade = obj["grade"]
    if grade == "E3" and not obj["evidence_quotes"]:
        return "INCONSISTENT_OUTPUT", ["E3 without evidence quote"]
    if grade == "E3" and obj["missing_claims"]:
        return "INCONSISTENT_OUTPUT", ["E3 with missing_claims"]
    if grade == "NO_EVIDENCE" and obj["evidence_quotes"]:
        return "INCONSISTENT_OUTPUT", ["NO_EVIDENCE with evidence quote"]
    if obj["contradiction_detected"] and not obj["evidence_quotes"]:
        return "INCONSISTENT_OUTPUT", ["contradiction without quote"]
    return "VALID", []


def _cache_path() -> Path:
    return HERE / "results" / ".cache.jsonl"


def _load_cache() -> dict[str, dict[str, Any]]:
    path = _cache_path()
    out: dict[str, dict[str, Any]] = {}
    if path.exists():
        for line in path.read_text(encoding="utf-8").splitlines():
            if not line.strip():
                continue
            rec = json.loads(line)
            out[rec["key"]] = rec
    return out


def _append_cache(rec: dict[str, Any]) -> None:
    path = _cache_path()
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a", encoding="utf-8") as fh:
        fh.write(json.dumps(rec, ensure_ascii=False) + "\n")


def judge_sample(sample: dict[str, Any], model: str, prompt: str,
                 client: Callable[[str, list[dict[str, str]]], tuple[str, dict]] = call_ollama,
                 use_cache: bool = True, retries: int = 1) -> dict[str, Any]:
    prompt_sha = sha(prompt)
    sample_sha = sha(json.dumps(sample, ensure_ascii=False, sort_keys=True))
    key = sha(f"{model}|{prompt_sha}|{sample_sha}")
    if use_cache:
        cached = _load_cache().get(key)
        if cached:
            cached = dict(cached)
            cached["cached"] = True
            return cached
    messages = build_messages(sample, prompt)
    attempts = []
    final: dict[str, Any] | None = None
    for attempt in range(retries + 1):
        t0 = time.time()
        try:
            raw, meta = client(model, messages)
            status, errors = "MODEL_ERROR", []
            parsed = parse_json(raw)
            if parsed is None:
                status, errors = "INVALID_JSON", ["unparseable"]
            else:
                status, errors = validate(sample, parsed)
        except Exception as exc:  # network/model failure
            raw, meta, parsed = "", {"seconds": round(time.time() - t0, 3)}, None
            status, errors = "MODEL_ERROR", [str(exc)[:200]]
        attempts.append({"attempt": attempt + 1, "status": status,
                         "errors": errors, "raw": raw,
                         "seconds": meta.get("seconds")})
        final = {"sample_id": sample["sample_id"], "model": model,
                 "prompt_sha": prompt_sha, "input_sha": sample_sha, "key": key,
                 "status": status, "errors": errors, "parsed": parsed,
                 "raw": raw, "latency_s": meta.get("seconds"),
                 "attempts": attempts, "cached": False,
                 "created": time.strftime("%Y-%m-%dT%H:%M:%S")}
        if status == "VALID":
            break
    if final and final["status"] != "VALID":
        final["status"] = "RETRY_EXHAUSTED"
        final["errors"] = final["errors"] + ["retry exhausted"]
    if use_cache and final:
        _append_cache(final)
    return final


def run(input_path: Path, model: str, output_path: Path,
        prompt_path: Path | None = None, use_cache: bool = True,
        client: Callable = call_ollama) -> dict[str, Any]:
    prompt = (prompt_path or HERE / "prompts" / "evidence_judge_v1.txt").read_text(encoding="utf-8")
    samples = load_samples(input_path)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    records = []
    with output_path.open("w", encoding="utf-8") as fh:
        for s in samples:
            rec = judge_sample(s, model, prompt, client=client, use_cache=use_cache)
            records.append(rec)
            fh.write(json.dumps(rec, ensure_ascii=False) + "\n")
    return {"model": model, "samples": len(records),
            "statuses": {st: sum(1 for r in records if r["status"] == st)
                         for st in {r["status"] for r in records}},
            "total_seconds": round(sum(r.get("latency_s") or 0 for r in records), 2),
            "output": str(output_path)}


def main() -> int:
    ap = argparse.ArgumentParser(prog="p6_evidence_judge")
    sub = ap.add_subparsers(dest="cmd", required=True)
    r = sub.add_parser("run")
    r.add_argument("--input", required=True)
    r.add_argument("--model", required=True)
    r.add_argument("--output", required=True)
    r.add_argument("--prompt", default=None)
    r.add_argument("--no-cache", action="store_true")
    r.add_argument("--api", choices=["deepseek", "mimo"], default=None,
                   help="use a hosted OpenAI-compatible API instead of Ollama")
    args = ap.parse_args()
    if args.cmd == "run":
        client = None
        if args.api:
            provider = args.api
            client = lambda model, messages: call_openai_api(provider, messages)  # noqa: E731
        out = run(Path(args.input), args.model, Path(args.output),
                  Path(args.prompt) if args.prompt else None,
                  use_cache=not args.no_cache, client=client or call_ollama)
        print(json.dumps(out, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
