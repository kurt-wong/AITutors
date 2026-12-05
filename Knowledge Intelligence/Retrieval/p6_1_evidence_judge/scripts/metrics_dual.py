"""P6.1.1 dual-protocol metrics (E1 boundary focus, independent recomputation)."""
from __future__ import annotations

import argparse
import json
from collections import Counter
from pathlib import Path

GRADES = ("E3", "E2", "E1", "E0", "NO_EVIDENCE")


def load(path: Path) -> list[dict]:
    return [json.loads(x) for x in path.read_text(encoding="utf-8").splitlines() if x.strip()]


def compute(gold: list[dict], results: list[dict]) -> dict:
    by_id = {r["sample_id"]: r for r in results}
    pairs = [(g, by_id.get(g["sample_id"])) for g in gold]
    valid = [(g, r) for g, r in pairs
             if r and r["status"] == "VALID" and r.get("derived_grade")]
    conf: Counter = Counter((g["expected_grade"], r["derived_grade"]) for g, r in valid)
    e1 = [(g, r) for g, r in valid if g["expected_grade"] == "E1"]
    e2 = [(g, r) for g, r in valid if g["expected_grade"] == "E2"]

    def acc(rows):
        return round(sum(1 for g, r in rows if g["expected_grade"] == r["derived_grade"])
                     / len(rows), 4) if rows else None

    return {
        "samples": len(gold),
        "statuses": dict(Counter(r["status"] for r in results)),
        "valid": len(valid),
        "grade_accuracy": acc(valid),
        "confusion": {f"{a}->{b}": c for (a, b), c in sorted(conf.items())},
        "e1_n": len(e1), "e1_accuracy": acc(e1),
        "e1_to_e0": conf[("E1", "E0")],
        "e2_n": len(e2), "e2_accuracy": acc(e2),
        "invalid_quote_records": sum(1 for r in results if r["status"] == "INVALID_QUOTE"),
        "invalid_json_records": sum(1 for r in results if r["status"] == "INVALID_JSON"),
        "avg_latency_s": round(
            sum(r.get("latency_s") or 0 for r in results if r.get("latency_s"))
            / max(1, sum(1 for r in results if r.get("latency_s"))), 3),
        "quotes_total": sum(len((r.get("parsed") or {}).get("evidence_quotes") or [])
                            for _, r in valid),
    }


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--gold", required=True)
    ap.add_argument("--results", nargs="+", required=True)
    ap.add_argument("--out", required=True)
    args = ap.parse_args()
    gold = load(Path(args.gold))
    out = {}
    for path in args.results:
        data = load(Path(path))
        model = data[0]["model"] if data else Path(path).stem
        out[model] = compute(gold, data)
    Path(args.out).write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
    print(json.dumps(out, ensure_ascii=True, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
