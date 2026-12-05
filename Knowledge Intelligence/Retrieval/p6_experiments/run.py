"""P6 four-way retrieval comparison: A FTS, B BGE-M3 dense, C RRF hybrid.

D (reranker) is recorded as NOT_RUN when no local bge-reranker model exists.
"""
from __future__ import annotations

import json
import math
import re
import sys
import time
import types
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
SUBJ_IDX: dict[str, list[int]] = {}
for i, s in enumerate(SUBJ):
    SUBJ_IDX.setdefault(s, []).append(i)
TOPK = 30


def rrf(rank_lists: list[list[str]], k: int = 60, limit: int = TOPK) -> list[str]:
    score: dict[str, float] = {}
    for lst in rank_lists:
        for rank, uid in enumerate(lst, 1):
            score[uid] = score.get(uid, 0.0) + 1.0 / (k + rank)
    return [u for u, _ in sorted(score.items(), key=lambda kv: (-kv[1], kv[0]))][:limit]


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
                "returned": len(ranked), "unsupported5": None}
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


def gate(g: dict, ranked: list[str], texts: dict[str, str]) -> dict:
    """Rule prototype for evidence sufficiency (3 layers kept separate)."""
    if not ranked:
        return {"state": "NO_TRUSTED_EVIDENCE", "best_coverage": 0.0, "anchor": False}
    runs = re.findall(r"[\u4e00-\u9fffA-Za-z0-9]{2,}", g["query_text"])
    anchors = [run[i:i + 3] for run in runs for i in range(len(run) - 2)]
    best = None
    for u in ranked[:5]:
        cov, _, total = sv._coverage(g["query_text"], texts.get(u, ""))
        anchor = any(a in texts.get(u, "") for a in anchors)
        if best is None or cov > best[0]:
            best = (cov, anchor)
    cov, anchor = best
    if cov >= 0.6 and anchor:
        state = "SUFFICIENT"
    elif cov >= 0.4 and anchor:
        state = "PARTIALLY_SUFFICIENT"
    elif cov >= 0.4:
        state = "RELEVANT_BUT_UNSUPPORTED"
    else:
        state = "INSUFFICIENT"
    return {"state": state, "best_coverage": round(cov, 3), "anchor": anchor}


def main() -> int:
    texts = {u["unit_id"]: u["text"] for u in CORPUS}
    per_query = []
    t_a = t_b = t_c = 0.0
    for qi, g in enumerate(GOLD):
        t0 = time.time(); ra = run_a(g); t_a += time.time() - t0
        t0 = time.time(); rb = run_b(g, qi); t_b += time.time() - t0
        t0 = time.time(); rc = rrf([ra, rb]); t_c += time.time() - t0
        row = {"query_id": g["query_id"], "subject": g["subject"],
               "query_text": g["query_text"],
               "gold": g["gold_unit_ids"], "gold_level": g["gold_evidence_level"],
               "A": ra, "B": rb, "C": rc,
               "mA": metrics(ra, g), "mB": metrics(rb, g), "mC": metrics(rc, g),
               "gateA": gate(g, ra, texts), "gateC": gate(g, rc, texts)}
        per_query.append(row)

    result = {"top_k": TOPK, "queries": len(GOLD), "timing": {
                  "A_total_s": round(t_a, 2), "B_total_s": round(t_b, 2),
                  "C_total_s": round(t_c, 2)},
              "methods": {}, "per_subject": {}, "per_query": per_query,
              "D": {"state": "NOT_RUN",
                    "reason": "no local bge-reranker-v2-m3 and no torch/transformers; "
                              "Ollama hosts only bge-m3/qwen models; no network install attempted"}}
    pos = [r for r in per_query if r["gold_level"] != "NO_EVIDENCE"]
    neg = [r for r in per_query if r["gold_level"] == "NO_EVIDENCE"]
    for m in ("mA", "mB", "mC"):
        name = m[-1]
        result["methods"][name] = {
            "recall5": agg([r[m] for r in pos], "recall5"),
            "recall10": agg([r[m] for r in pos], "recall10"),
            "recall30": agg([r[m] for r in pos], "recall30"),
            "mrr": agg([r[m] for r in pos], "mrr"),
            "ndcg5": agg([r[m] for r in pos], "ndcg5"),
            "ndcg10": agg([r[m] for r in pos], "ndcg10"),
            "precision5": agg([r[m] for r in pos], "precision5"),
            "e3_precision5": agg([r[m] for r in pos], "e3_precision5"),
            "unsupported5": agg([r[m] for r in pos], "unsupported5"),
            "hit1": agg([r[m] for r in pos], "hit1"),
            "top1_wrong_rate": round(1 - (agg([r[m] for r in pos], "hit1") or 0), 4),
            "no_evidence_returned": round(
                sum(1 for r in neg if r[m]["returned"] > 0) / max(1, len(neg)), 4),
            "negatives": len(neg),
        }
        result["per_subject"][name] = {}
        for s in sorted({r["subject"] for r in pos}):
            rows = [r[m] for r in pos if r["subject"] == s]
            result["per_subject"][name][s] = {
                "n": len(rows),
                "recall5": agg(rows, "recall5"), "recall10": agg(rows, "recall10"),
                "mrr": agg(rows, "mrr"), "precision5": agg(rows, "precision5"),
            }
    # sufficiency gate evaluation
    for tag, key in (("A", "gateA"), ("C", "gateC")):
        states = {}
        for r in per_query:
            states.setdefault(r[key]["state"], 0)
            states[r[key]["state"]] += 1
        pos_ok = sum(1 for r in pos if r[key]["state"] in ("SUFFICIENT", "PARTIALLY_SUFFICIENT"))
        neg_ok = sum(1 for r in neg if r[key]["state"] in ("NO_TRUSTED_EVIDENCE",
                                                            "RELEVANT_BUT_UNSUPPORTED",
                                                            "INSUFFICIENT"))
        result[f"gate_{tag}"] = {"states": states,
                                 "positive_supported_rate": round(pos_ok / max(1, len(pos)), 4),
                                 "negative_rejected_rate": round(neg_ok / max(1, len(neg)), 4)}
    (HERE / "results.json").write_text(json.dumps(result, ensure_ascii=False, indent=1),
                                       encoding="utf-8")
    print(json.dumps({k: result[k] for k in ("timing", "methods", "D", "gate_A", "gate_C")},
                     ensure_ascii=True, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

