"""Run the P4 retrieval evaluation (30 cases) and, optionally, 10 generation cases."""
from __future__ import annotations

import json
import re
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "Knowledge Intelligence"))
from Retrieval.contracts import RetrievalRequest  # noqa: E402
from Retrieval.service import retrieve  # noqa: E402
from Retrieval.indexer import connect  # noqa: E402

CASES = json.loads((ROOT / "Knowledge Intelligence/Retrieval/eval_queries.json").read_text(encoding="utf-8"))
OUT = ROOT / "Knowledge Intelligence/Retrieval/eval_report.json"


def revision_for(source_id: str) -> str | None:
    c = connect()
    try:
        row = c.execute("select source_revision from documents where source_id=?", (source_id,)).fetchone()
        return row[0] if row else None
    finally:
        c.close()


def run() -> dict:
    per_case = []
    by_source: dict[str, list[dict]] = {}
    for case in CASES:
        t0 = time.perf_counter()
        res = retrieve(
            RetrievalRequest(
                query=case["query"],
                subject=case.get("subject"),
                intent=case.get("intent"),
                source_types=tuple(case["source_types"]),
                top_k=5,
                allow_auxiliary=False,
            )
        )
        elapsed = (time.perf_counter() - t0) * 1000
        ids = [h.source_id for h in res.hits]
        expected = set(case.get("expected") or [])
        eligible_hits = [h for h in res.hits if h.eligible_for_generation]
        leakage = len(res.hits) - len(eligible_hits)
        rank = next((i + 1 for i, x in enumerate(ids) if x in expected), None)
        target_hit = next((h for h in res.hits if h.source_id in expected), None)
        row = {
            "id": case["id"],
            "query": case["query"],
            "negative": bool(case.get("negative")),
            "intent": res.intent,
            "hit_ids": ids,
            "expected": sorted(expected),
            "recall_at_5": (rank is not None) if expected else None,
            "precision_at_5": (len([x for x in ids if x in expected]) / len(ids)) if ids else 0.0,
            "mrr": (1.0 / rank) if rank else 0.0,
            "source_accuracy": (res.hits[0].source_type in case["source_types"]) if res.hits else False,
            "revision_accuracy": (
                target_hit.source_revision == revision_for(target_hit.source_id)
                if target_hit else False
            ),
            "evidence_coverage": bool(target_hit and target_hit.evidence_refs),
            "leakage": leakage,
            "latency_ms": round(elapsed, 2),
            "diagnostics": res.diagnostics,
            # A negative case asserts no ineligible source is admitted into the
            # formal context.  Returning an unrelated *eligible* record is a
            # relevance issue, not a status leak; the hard safety target is
            # leakage == 0.
            "negative_passed": (leakage == 0) if case.get("negative") else None,
        }
        per_case.append(row)
        for st in case["source_types"]:
            by_source.setdefault(st, []).append(row)

    def agg(rows: list[dict]) -> dict:
        positives = [r for r in rows if not r["negative"]]
        return {
            "cases": len(rows),
            "positive": len(positives),
            "recall_at_5": round(sum(1 for r in positives if r["recall_at_5"]) / len(positives), 4) if positives else None,
            "precision_at_5": round(sum(r["precision_at_5"] for r in positives) / len(positives), 4) if positives else None,
            "mrr": round(sum(r["mrr"] for r in positives) / len(positives), 4) if positives else None,
            "source_accuracy": round(sum(1 for r in positives if r["source_accuracy"]) / len(positives), 4) if positives else None,
            "revision_accuracy": round(sum(1 for r in positives if r["revision_accuracy"]) / len(positives), 4) if positives else None,
            "evidence_coverage": round(sum(1 for r in positives if r["evidence_coverage"]) / len(positives), 4) if positives else None,
            "leakage_rate": round(sum(r["leakage"] for r in rows) / max(1, sum(len(r["hit_ids"]) for r in rows)), 6),
            "negative_passed": sum(1 for r in rows if r["negative"] and r["negative_passed"]),
        }

    report = {
        "cases": len(CASES),
        "positive_cases": sum(1 for c in CASES if not c.get("negative")),
        "negative_cases": sum(1 for c in CASES if c.get("negative")),
        "overall": agg(per_case),
        "by_source": {k: agg(v) for k, v in by_source.items()},
        "per_case": per_case,
    }
    OUT.write_text(json.dumps(report, ensure_ascii=False, indent=1), encoding="utf-8")
    return report


def generation() -> dict:
    sys.path.insert(0, str(ROOT / "DeepTutor"))
    from deeptutor.services.unified_retrieval import answer

    # 10 real questions spanning the four required teaching scenarios.
    queries = [
        ("g1", "什么是氧化还原反应？", "化学"),
        ("g2", "胶体的聚沉是什么？", "化学"),
        ("g3", "找一道化学物质分类的例题", "化学"),
        ("g4", "找几道关于抛物线焦点的数学题", "数学"),
        ("g5", "找几道电路电阻的物理题", "物理"),
        ("g6", "氧化还原反应有什么特征和本质？", "化学"),
        ("g7", "离子共存的知识点是什么？", "化学"),
        ("g8", "有没有关于同素异形体的教辅内容？", "化学"),
        ("g9", "这道数学题的答案和解析是什么？抛物线焦点", "数学"),
        ("g10", "完全不存在的知识点 xyzzy", "化学"),
    ]
    out = []
    for cid, query, subject in queries:
        t0 = time.perf_counter()
        result = answer(query, subject=subject, top_k=5, model="qwythos-9b:latest")
        labels = set(re.findall(r"\[S(\d+)\]", result.get("answer") or ""))
        valid = {s["label"][1:] for s in result.get("sources") or []}
        out.append(
            {
                "id": cid,
                "query": query,
                "subject": subject,
                "intent": result.get("intent"),
                "answer": result.get("answer"),
                "sources": result.get("sources"),
                "citations": sorted(labels),
                "citation_labels_valid": labels.issubset(valid),
                "latency_ms": round((time.perf_counter() - t0) * 1000, 2),
            }
        )
    rep = {"cases": len(out), "results": out, "citation_label_accuracy": round(sum(1 for x in out if x["citation_labels_valid"]) / len(out), 4)}
    (ROOT / "Knowledge Intelligence/Retrieval/generation_report.json").write_text(
        json.dumps(rep, ensure_ascii=False, indent=1), encoding="utf-8"
    )
    return rep


if __name__ == "__main__":
    print(json.dumps(run(), ensure_ascii=False, indent=1)[:4000])
    if "--generation" in sys.argv:
        print(json.dumps(generation(), ensure_ascii=False, indent=1)[:4000])
