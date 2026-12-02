"""Build the 43-row v0.2 -> v0.3 comparison table."""

from __future__ import annotations

import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
KI = HERE.parent
for path in (KI, KI / "Knowledge Canonical"):
    if str(path) not in sys.path:
        sys.path.insert(0, str(path))


def read_jsonl(path: Path) -> list[dict]:
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


def main() -> int:
    root = json.loads((HERE / "ki43-root-cause.json").read_text(encoding="utf-8"))
    reasons = {(row["record_type"], row["record_id"]): row["failure_reason"] for row in root["rows"]}
    kr02 = {row["relation_id"]: row for row in read_jsonl(KI / "Knowledge Relations/v0.2/results.jsonl")}
    kr03 = {row["relation_id"]: row for row in read_jsonl(KI / "Knowledge Relations/v0.3/results.jsonl")}
    qm02 = {row["question_id"]: row for row in read_jsonl(KI / "Question Mapping/v0.2/results.jsonl")}
    qm03 = {row["question_id"]: row for row in read_jsonl(KI / "Question Mapping/v0.3/results.jsonl")}

    rows = []
    for record_type, source, new, key in (
        ("kr", kr02, kr03, "relation_id"),
        ("qkm", qm02, qm03, "question_id"),
    ):
        for record_id, old in source.items():
            if record_type == "kr" and old["decision"] != "needs_review":
                continue
            if record_type == "qkm" and old["status"] not in {"needs_review", "no_match"}:
                continue
            current = new.get(record_id)
            if current is None:
                rows.append(
                    {
                        "record_type": record_type,
                        "record_id": record_id,
                        "v0_2_status": old["decision"] if record_type == "kr" else old["status"],
                        "v0_2_failure_reason": reasons.get((record_type, record_id), "unknown"),
                        "v0_3_status": "MISSING",
                        "evidence_verified": False,
                        "semantic_verified": False,
                        "change_reason": "missing v0.3 result",
                        "final_disposition": "BLOCKED",
                    }
                )
                continue
            if record_type == "kr":
                status = current["decision"]
                evidence = bool(current.get("evidence_verified"))
                semantic = status.startswith("rule_accepted") and evidence
                reason = current.get("reason") or ""
            else:
                status = current["status"]
                evidence = bool(current.get("evidence_verified"))
                semantic = status == "rule_accepted" and evidence and bool(current.get("mappings"))
                reason = current.get("reason") or ""
            if status.startswith("rule_accepted"):
                change = "anchored verbatim evidence selected; rulebook decision passed deterministic checks"
            elif status == "no_match":
                change = "no candidate matched the core assessed knowledge after anchored evidence review"
            elif status == "needs_review":
                change = f"remains needs_review: {reason[:160]}"
            else:
                change = f"v0.3 status {status}: {reason[:120]}"
            rows.append(
                {
                    "record_type": record_type,
                    "record_id": record_id,
                    "v0_2_status": old["decision"] if record_type == "kr" else old["status"],
                    "v0_2_failure_reason": reasons.get((record_type, record_id), "unknown"),
                    "v0_3_status": status,
                    "evidence_verified": evidence,
                    "semantic_verified": semantic,
                    "change_reason": change,
                    "final_disposition": (
                        "accepted" if status.startswith("rule_accepted") else status
                    ),
                }
            )
    rows.sort(key=lambda row: (row["record_type"], row["record_id"]))
    out = HERE / "43-record-comparison.jsonl"
    out.write_text(
        "".join(json.dumps(row, ensure_ascii=False, sort_keys=True) + "\n" for row in rows),
        encoding="utf-8",
    )
    # Markdown table
    lines = [
        "| record_id | type | v0.2 | failure | v0.3 | evidence | semantic | disposition |",
        "|---|---|---|---|---|---|---|---|",
    ]
    for row in rows:
        lines.append(
            f"| {row['record_id']} | {row['record_type']} | {row['v0_2_status']} | "
            f"{row['v0_2_failure_reason']} | {row['v0_3_status']} | "
            f"{'yes' if row['evidence_verified'] else 'no'} | "
            f"{'yes' if row['semantic_verified'] else 'no'} | {row['final_disposition']} |"
        )
    (HERE / "43-record-comparison.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    from collections import Counter

    print("rows", len(rows))
    print("v03", Counter(row["v0_3_status"] for row in rows))
    print("disposition", Counter(row["final_disposition"] for row in rows))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
