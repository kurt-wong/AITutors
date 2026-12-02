"""Reproduce the 43-record v0.2 failure classification from original inputs.

The classification is programmatic: it compares the v0.2 model quote with the
verbatim evidence fields. It does not use the model's own explanation as proof.
"""

from __future__ import annotations

import json
import re
import sys
from difflib import SequenceMatcher
from pathlib import Path

HERE = Path(__file__).resolve().parent
KI = HERE.parent
for path in (KI, KI / "Knowledge Canonical"):
    if str(path) not in sys.path:
        sys.path.insert(0, str(path))

from knowledge_canonical import CanonicalStore  # noqa: E402


def norm(value: str) -> str:
    return re.sub(r"\s+", "", value or "")


def ratio(a: str, b: str) -> float:
    a, b = norm(a), norm(b)
    return SequenceMatcher(None, a, b).ratio() if a and b else 0.0


def classify_quote(quote: str, sources: list[str]) -> tuple[str, float, bool]:
    if not quote:
        return "empty_quote", 0.0, False
    in_any = any(norm(quote) in norm(source) for source in sources)
    best = max((ratio(quote, source) for source in sources), default=0.0)
    if in_any:
        return "quote_verbatim", 1.0, True
    if best >= 0.8:
        return "quote_paraphrased", best, False
    if best >= 0.5:
        return "quote_partially_rewritten", best, False
    return "quote_unsupported_or_composed", best, False


def main() -> int:
    kr_results = [json.loads(l) for l in (KI / "Knowledge Relations/v0.2/results.jsonl").open(encoding="utf-8")]
    kr_raw = {r["relation_id"]: r for r in (json.loads(l) for l in (KI / "Knowledge Relations/v0.2/raw/relations_raw.jsonl").open(encoding="utf-8"))}
    qm_results = [json.loads(l) for l in (KI / "Question Mapping/v0.2/results.jsonl").open(encoding="utf-8")]
    qm_raw = {r["question_id"]: r for r in (json.loads(l) for l in (KI / "Question Mapping/v0.2/raw/mappings_raw.jsonl").open(encoding="utf-8"))}
    qm_inputs = {r["question_id"]: r for r in (json.loads(l) for l in (KI / "Question Mapping/v0.2/inputs.jsonl").open(encoding="utf-8"))}
    store = CanonicalStore(root=KI / "Knowledge Canonical")

    rows = []
    for result in kr_results:
        if result["decision"] != "needs_review":
            continue
        rid = result["relation_id"]
        quote = (kr_raw.get(rid, {}).get("parsed") or {}).get("evidence_quote", "")
        evidence = store.relation_evidence(rid)["evidence_refs"]
        sources = [str(ref.get("evidence_quote") or "") for ref in evidence]
        cause, best, verbatim = classify_quote(quote, sources)
        rows.append(
            {
                "record_type": "kr",
                "record_id": rid,
                "v0_2_status": "needs_review",
                "v0_2_quote": quote,
                "source_field": "kfc_relation.evidence_refs",
                "evidence_count": len(sources),
                "quote_verbatim": verbatim,
                "best_ratio": round(best, 3),
                "failure_reason": cause
                if cause != "quote_verbatim"
                else "model_requested_review_despite_verbatim_quote",
            }
        )

    for result in qm_results:
        if result["status"] not in {"needs_review", "no_match"}:
            continue
        qid = result["question_id"]
        raw = qm_raw.get(qid, {}).get("parsed") or {}
        source = qm_inputs[qid]
        text = source["text"]
        candidates = set(source["candidate_node_ids"])
        details = []
        for mapping in raw.get("mappings") or []:
            node = str(mapping.get("node_id") or "")
            quote = str(mapping.get("evidence_quote") or "")
            cause, best, verbatim = classify_quote(quote, [text])
            details.append(
                {
                    "node_id": node,
                    "role": mapping.get("role"),
                    "in_candidates": node in candidates,
                    "quote_verbatim": verbatim,
                    "best_ratio": round(best, 3),
                    "failure_reason": "node_not_in_candidates" if node not in candidates else cause,
                }
            )
        if result["status"] == "no_match":
            reason = "model_no_candidate_match"
        elif not details:
            reason = "model_abstained_or_empty_mappings"
        elif any(item["failure_reason"] == "node_not_in_candidates" for item in details):
            reason = "candidate_retrieval_miss"
        elif any(item["failure_reason"] != "quote_verbatim" for item in details):
            reason = "quote_not_verbatim"
        else:
            reason = "model_requested_review"
        rows.append(
            {
                "record_type": "qkm",
                "record_id": qid,
                "subject": source.get("subject"),
                "v0_2_status": result["status"],
                "candidate_count": len(candidates),
                "mappings_raw": details,
                "failure_reason": reason,
            }
        )

    rows.sort(key=lambda row: (row["record_type"], row["record_id"]))
    payload = {
        "asset": "KI-43-ROOT-CAUSE-0.1",
        "method": "programmatic quote-vs-source comparison; model explanation is not used as root-cause evidence",
        "counts": {
            "total": len(rows),
            "kr": sum(1 for row in rows if row["record_type"] == "kr"),
            "qkm": sum(1 for row in rows if row["record_type"] == "qkm"),
        },
        "rows": rows,
    }
    out = HERE / "ki43-root-cause.json"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    from collections import Counter

    print("rows", len(rows))
    print("kr", Counter(row["failure_reason"] for row in rows if row["record_type"] == "kr"))
    print("qkm", Counter(row["failure_reason"] for row in rows if row["record_type"] == "qkm"))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
