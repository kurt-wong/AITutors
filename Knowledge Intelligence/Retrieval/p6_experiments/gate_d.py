"""P6 gate evaluation on the Hybrid+Reranker ranking (D) plus reranker threshold."""
from __future__ import annotations

import json
import sys
import types
import urllib.request
from pathlib import Path

HERE = Path(__file__).resolve().parent
RET = HERE.parent
sys.path.insert(0, str(RET))
pkg = types.ModuleType("ki")
pkg.__path__ = [str(RET)]
sys.modules["ki"] = pkg

import ki.service as sv  # noqa: E402
import gate  # noqa: E402
from ki.contracts import RetrievalRequest  # noqa: E402

RESULTS = json.loads((HERE / "results.json").read_text(encoding="utf-8"))
CORPUS = json.loads((HERE / "corpus.json").read_text(encoding="utf-8"))
TEXTS = {u["unit_id"]: u["text"] for u in CORPUS}
THRESHOLD = 0.5


def rerank_top1(query: str, ids: list[str]) -> float | None:
    docs = [TEXTS.get(u, "")[:600] for u in ids[:10]]
    if not docs:
        return None
    best = None
    for i in range(0, len(docs), 2):
        body = {"model": "bge-reranker-v2-m3", "query": query,
                "documents": docs[i:i + 2], "top_n": len(docs[i:i + 2])}
        req = urllib.request.Request("http://127.0.0.1:8687/v1/rerank",
                                     data=json.dumps(body, ensure_ascii=False).encode(),
                                     headers={"Content-Type": "application/json"},
                                     method="POST")
        try:
            with urllib.request.urlopen(req, timeout=120) as r:
                data = json.loads(r.read().decode())
            for x in data["results"]:
                sc = float(x["relevance_score"])
                best = sc if best is None else max(best, sc)
        except Exception:
            continue
    return best


def main() -> int:
    states = {}
    pos = neg = pos_ok = neg_ok = 0
    for r in RESULTS["per_query"]:
        g = gate.classify(r["query_text"], r["D"])
        sc = r.get("rr_top1")
        state = "NO_TRUSTED_EVIDENCE" if (g["state"] == "NO_TRUSTED_EVIDENCE"
                                          or (sc is not None and sc < THRESHOLD)) else g["state"]
        states[state] = states.get(state, 0) + 1
        if r["gold_level"] == "NO_EVIDENCE":
            neg += 1
            neg_ok += state != "SUFFICIENT"
        else:
            pos += 1
            pos_ok += state in ("SUFFICIENT", "PARTIALLY_SUFFICIENT")
    summary = {"method": "D", "threshold": THRESHOLD, "states": states,
               "positive_supported_rate": round(pos_ok / max(1, pos), 4),
               "negative_rejected_rate": round(neg_ok / max(1, neg), 4),
               "positives": pos, "negatives": neg}
    (HERE / "gate_d_summary.json").write_text(
        json.dumps(summary, ensure_ascii=False, indent=1), encoding="utf-8")

    q = "我国人民代表大会制度的基本内容是什么？"
    res = sv.retrieve(RetrievalRequest(query=q, subject="政治", top_k=10,
                                       source_types=("teaching_material",)))
    ids = [h.source_id for h in res.hits]
    sc = rerank_top1(q, ids)
    a3 = {"query": q, "rerank_top1": sc, "threshold": THRESHOLD,
          "coverage_gate": gate.classify(q, ids),
          "decision": "NO_TRUSTED_EVIDENCE" if (sc is not None and sc < THRESHOLD) else "REVIEW"}
    (HERE / "a3_rerank.json").write_text(json.dumps(a3, ensure_ascii=False, indent=1),
                                         encoding="utf-8")
    print(json.dumps({"gate_D": summary, "a3": a3}, ensure_ascii=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
