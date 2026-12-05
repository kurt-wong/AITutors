"""P6 retrieval comparison A/B/C/D/E with local BGE-M3 and bge-reranker-v2-m3.

A: production FTS path (exact service.retrieve)
B: BGE-M3 dense (Ollama)
C: RRF(A, B)
D: RRF(A, B) -> rerank top-30 with bge-reranker-v2-m3 (llama.cpp /v1/rerank)
E: A top-30 -> rerank (isolates the reranker's own effect)
"""
from __future__ import annotations

import json
import math
import os
import re
import sys
import time
import types
import urllib.request
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
RET = HERE.parent
sys.path.insert(0, str(RET))
pkg = types.ModuleType("ki")
pkg.__path__ = [str(RET)]
sys.modules["ki"] = pkg

import ki.service as sv  # noqa: E402
from ki.contracts import RetrievalRequest  # noqa: E402

CORPUS = json.loads((HERE / "corpus.json").read_text(encoding="utf-8"))
GOLD = json.loads((HERE / "gold.json").read_text(encoding="utf-8"))
IDS = json.loads((HERE / "unit_ids.json").read_text(encoding="utf-8"))
UNIT_V = np.load(HERE / "unit_embeddings.npy")
QUERY_V = np.load(HERE / "query_embeddings.npy")
SUBJ = [u["subject"] for u in CORPUS]
TEXTS = {u["unit_id"]: u["text"] for u in CORPUS}
SUBJ_IDX: dict[str, list[int]] = {}
for i, s in enumerate(SUBJ):
    SUBJ_IDX.setdefault(s, []).append(i)
TOPK = 30
RERANK_URL = os.environ.get("P6_RERANK_URL", "http://127.0.0.1:8687/v1/rerank")
RERANK_MODEL = "bge-reranker-v2-m3"


def rrf(rank_lists: list[list[str]], k: int = 60, limit: int = TOPK) -> list[str]:
    score: dict[str, float] = {}
    for lst in rank_lists:
        for rank, uid in enumerate(lst, 1):
            score[uid] = score.get(uid, 0.0) + 1.0 / (k + rank)
    return [u for u, _ in sorted(score.items(), key=lambda kv: (-kv[1], kv[0]))][:limit]


def _rerank_call(query: str, ids: list[str]) -> tuple[list[tuple[int, float]], dict]:
    docs = [TEXTS.get(u, "")[:600] for u in ids]
    body = {"model": RERANK_MODEL, "query": query, "documents": docs,
            "top_n": len(docs)}
    req = urllib.request.Request(RERANK_URL, data=json.dumps(body, ensure_ascii=False).encode(),
                                 headers={"Content-Type": "application/json"}, method="POST")
    with urllib.request.urlopen(req, timeout=180) as r:
        data = json.loads(r.read().decode())
    out = [(int(x["index"]), float(x.get("relevance_score", 0.0)))
           for x in (data.get("results") or [])]
    return out, (data.get("usage") or {})


def rerank(query: str, ids: list[str], batch: int = 2) -> tuple[list[str], float, dict]:
    """Batch the reranker (llama.cpp context is small); merge scores by index."""
    if not ids:
        return [], 0.0, {}
    scores: dict[int, float] = {}
    usage_total = {"prompt_tokens": 0, "failed": 0}
    t0 = time.time()
    for start in range(0, len(ids), batch):
        chunk = ids[start:start + batch]
        for attempt, size in enumerate((batch, 2, 1)):
            try:
                part, usage = _rerank_call(query, chunk) if size == len(chunk) else (None, None)
                if part is None:
                    sub = []
                    for j in range(0, len(chunk), size):
                        p, u = _rerank_call(query, chunk[j:j + size])
                        sub.extend((j + i, sc) for i, sc in p)
                        usage_total["prompt_tokens"] += int((u or {}).get("prompt_tokens") or 0)
                    part, usage = sub, None
                for i, sc in part:
                    scores[start + i] = sc
                usage_total["prompt_tokens"] += int((usage or {}).get("prompt_tokens") or 0)
                break
            except Exception:
                if size == 1:
                    for i in range(len(chunk)):
                        scores[start + i] = 0.0
                        usage_total["failed"] += 1
                    break
    ordered = sorted(scores.items(), key=lambda kv: (-kv[1], kv[0]))
    ranked = [ids[i] for i, _ in ordered]
    usage_total["top1_score"] = round(ordered[0][1], 4) if ordered else None
    return ranked, time.time() - t0, usage_total


def run_a(g: dict) -> list[str]:
    res = sv.retrieve(RetrievalRequest(
        query=g["query_text"], subject=g["subject"], top_k=TOPK,
        source_types=("teaching_material",)))
    return [h.source_id for h in res.hits][:TOPK]


def run_b(g: dict, qi: int) -> list[str]:
    idx = SUBJ_IDX.get(g["subject"], [])
    if not idx:
        return []
    sims = UNIT_V[idx] @ QUERY_V[qi]
    order = np.argsort(-sims)[:TOPK]
    return [IDS[idx[j]] for j in order]


def dcg(rels: list[int]) -> float:
    return sum((2 ** r - 1) / math.log2(i + 2) for i, r in enumerate(rels))


def metrics(ranked: list[str], gold: dict) -> dict:
    gold_ids = set(gold["gold_unit_ids"])
    if gold["gold_evidence_level"] == "NO_EVIDENCE":
        return {"recall5": None, "recall10": None, "recall30": None,
                "mrr": None, "ndcg5": None, "ndcg10": None,
                "precision5": None, "e3_precision5": None,
                "returned": len(ranked), "hit1": None, "unsupported5": None}
    def hit(k):
        return 1.0 if any(u in gold_ids for u in ranked[:k]) else 0.0
    first = next((i + 1 for i, u in enumerate(ranked) if u in gold_ids), 0)
    rels = [1 if u in gold_ids else 0 for u in ranked[:10]]
    ideal = dcg([1] * len(gold_ids)) or 1.0
    p5 = ranked[:5]
    return {
        "recall5": hit(5), "recall10": hit(10), "recall30": hit(30),
        "mrr": (1.0 / first) if first else 0.0,
        "ndcg5": dcg(rels[:5]) / ideal, "ndcg10": dcg(rels) / ideal,
        "precision5": sum(1 for u in p5 if u in gold_ids) / max(1, len(p5)),
        "e3_precision5": sum(1 for u in p5 if u in gold_ids) / max(1, len(p5)),
        "returned": len(ranked),
        "hit1": 1.0 if (ranked[:1] and ranked[0] in gold_ids) else 0.0,
        "unsupported5": sum(1 for u in p5 if u not in gold_ids) / max(1, len(p5)),
    }


def agg(rows: list[dict], key: str) -> float | None:
    vals = [r[key] for r in rows if r.get(key) is not None]
    return round(sum(vals) / len(vals), 4) if vals else None


def main() -> int:
    per_query = []
    t = {k: 0.0 for k in ("A", "B", "C", "D", "E")}
    rr_scores = []
    for qi, g in enumerate(GOLD):
        t0 = time.time(); ra = run_a(g); t["A"] += time.time() - t0
        t0 = time.time(); rb = run_b(g, qi); t["B"] += time.time() - t0
        t0 = time.time(); rc = rrf([ra, rb]); t["C"] += time.time() - t0
        rd, dt_d, usage_d = rerank(g["query_text"], rc); t["D"] += dt_d
        re_, dt_e, _ = rerank(g["query_text"], ra); t["E"] += dt_e
        rr_scores.append({"query_id": g["query_id"], "docs": len(rc),
                          "seconds": round(dt_d, 3), "prompt_tokens": usage_d.get("prompt_tokens"),
                          "failed": usage_d.get("failed", 0),
                          "top1_score": usage_d.get("top1_score")})
        per_query.append({
            "query_id": g["query_id"], "subject": g["subject"],
            "query_text": g["query_text"], "gold": g["gold_unit_ids"],
            "gold_level": g["gold_evidence_level"],
            "A": ra, "B": rb, "C": rc, "D": rd, "E": re_,
            "rr_top1": usage_d.get("top1_score"),
            "mA": metrics(ra, g), "mB": metrics(rb, g), "mC": metrics(rc, g),
            "mD": metrics(rd, g), "mE": metrics(re_, g),
        })
    result = {"top_k": TOPK, "queries": len(GOLD),
              "timing": {k: round(v, 2) for k, v in t.items()},
              "rerank": {"url": RERANK_URL, "model": RERANK_MODEL,
                         "docs_per_query": TOPK,
                         "avg_seconds": round(sum(x["seconds"] for x in rr_scores) / len(rr_scores), 3),
                         "max_seconds": max(x["seconds"] for x in rr_scores),
                         "avg_prompt_tokens": round(sum(x["prompt_tokens"] or 0 for x in rr_scores) / len(rr_scores), 1),
                         "failed_docs": sum(x["failed"] for x in rr_scores),
                         "failed_queries": sum(1 for x in rr_scores if x["failed"])},
              "methods": {}, "per_subject": {}, "per_query": per_query}
    pos = [r for r in per_query if r["gold_level"] != "NO_EVIDENCE"]
    neg = [r for r in per_query if r["gold_level"] == "NO_EVIDENCE"]
    for key in ("mA", "mB", "mC", "mD", "mE"):
        name = key[-1]
        result["methods"][name] = {
            "recall5": agg([r[key] for r in pos], "recall5"),
            "recall10": agg([r[key] for r in pos], "recall10"),
            "recall30": agg([r[key] for r in pos], "recall30"),
            "mrr": agg([r[key] for r in pos], "mrr"),
            "ndcg5": agg([r[key] for r in pos], "ndcg5"),
            "ndcg10": agg([r[key] for r in pos], "ndcg10"),
            "precision5": agg([r[key] for r in pos], "precision5"),
            "e3_precision5": agg([r[key] for r in pos], "e3_precision5"),
            "unsupported5": agg([r[key] for r in pos], "unsupported5"),
            "hit1": agg([r[key] for r in pos], "hit1"),
            "no_evidence_returned": round(
                sum(1 for r in neg if r[key]["returned"] > 0) / max(1, len(neg)), 4),
            "negatives": len(neg),
        }
        result["per_subject"][name] = {}
        for s in sorted({r["subject"] for r in pos}):
            rows = [r[key] for r in pos if r["subject"] == s]
            result["per_subject"][name][s] = {
                "n": len(rows), "recall5": agg(rows, "recall5"),
                "recall10": agg(rows, "recall10"), "mrr": agg(rows, "mrr"),
                "hit1": agg(rows, "hit1")}
    (HERE / "results.json").write_text(json.dumps(result, ensure_ascii=False, indent=1),
                                       encoding="utf-8")
    print(json.dumps({"timing": result["timing"], "rerank": result["rerank"],
                      "methods": result["methods"]}, ensure_ascii=True, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

