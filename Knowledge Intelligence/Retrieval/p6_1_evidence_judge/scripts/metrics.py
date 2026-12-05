"""Metrics for P6.1 Evidence Judge runs (independent recomputation)."""
from __future__ import annotations

import argparse
import json
from collections import Counter
from pathlib import Path

GRADES = ("E3", "E2", "E1", "E0", "NO_EVIDENCE")


def load_jsonl(path: Path) -> list[dict]:
    return [json.loads(x) for x in path.read_text(encoding="utf-8").splitlines() if x.strip()]


def compute(gold: list[dict], results: list[dict]) -> dict:
    by_id = {r["sample_id"]: r for r in results}
    graded = [(g, by_id.get(g["sample_id"])) for g in gold]
    valid = [(g, r) for g, r in graded if r and r["status"] == "VALID" and r.get("parsed")]
    conf: Counter = Counter()
    for g, r in valid:
        conf[(g["expected_grade"], r["parsed"]["grade"])] += 1
    n = len(valid)

    def recall(grade: str) -> float | None:
        total = sum(1 for g, r in valid if g["expected_grade"] == grade)
        if not total:
            return None
        return round(sum(1 for g, r in valid if g["expected_grade"] == grade
                         and r["parsed"]["grade"] == grade) / total, 4)

    def precision(grade: str) -> float | None:
        total = sum(1 for g, r in valid if r["parsed"]["grade"] == grade)
        if not total:
            return None
        return round(sum(1 for g, r in valid if g["expected_grade"] == grade
                         and r["parsed"]["grade"] == grade) / total, 4)

    statuses = Counter(r["status"] for r in results)
    quotes = sum(len(r["parsed"].get("evidence_quotes") or []) for _, r in valid)
    invalid_quote = sum(1 for r in results if r["status"] == "INVALID_QUOTE")
    latency = [r.get("latency_s") for r in results if r.get("latency_s") is not None]
    return {
        "samples": len(gold),
        "statuses": dict(statuses),
        "grade_accuracy": round(sum(1 for g, r in valid if g["expected_grade"] == r["parsed"]["grade"]) / n, 4) if n else None,
        "valid_judged": n,
        "confusion": {f"{a}->{b}": c for (a, b), c in sorted(conf.items())},
        "per_grade_recall": {g: recall(g) for g in GRADES},
        "per_grade_precision": {g: precision(g) for g in GRADES},
        "e23_boundary_errors": sum(1 for (a, b) in conf if {a, b} == {"E2", "E3"}),
        "no_evidence_accuracy": (
            round(conf[("NO_EVIDENCE", "NO_EVIDENCE")] /
                  max(1, sum(c for (a, _), c in conf.items() if a == "NO_EVIDENCE")), 4)),
        "quotes_total": quotes,
        "invalid_quote_records": invalid_quote,
        "avg_latency_s": round(sum(latency) / len(latency), 3) if latency else None,
        "retried_records": sum(1 for r in results if len(r.get("attempts") or []) > 1),
        "cached_records": sum(1 for r in results if r.get("cached")),
    }


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--gold", required=True)
    ap.add_argument("--results", nargs="+", required=True)
    ap.add_argument("--out", required=True)
    args = ap.parse_args()
    gold = load_jsonl(Path(args.gold))
    out = {}
    for path in args.results:
        data = load_jsonl(Path(path))
        model = data[0]["model"] if data else Path(path).stem
        out[model] = compute(gold, data)
    Path(args.out).parent.mkdir(parents=True, exist_ok=True)
    Path(args.out).write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
    print(json.dumps(out, ensure_ascii=True, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
