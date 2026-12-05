"""P6 politics A3 probe across A/B/C plus the sufficiency gate."""
from __future__ import annotations

import json
import sys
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
from run import rrf  # noqa: E402

CORPUS = json.loads((HERE / "corpus.json").read_text(encoding="utf-8"))
IDS = json.loads((HERE / "unit_ids.json").read_text(encoding="utf-8"))
UNIT_V = np.load(HERE / "unit_embeddings.npy")
QUERY = "我国人民代表大会制度的基本内容是什么？"
SUBJECT = "政治"

texts = {u["unit_id"]: u["text"] for u in CORPUS}
subj = [i for i, u in enumerate(CORPUS) if u["subject"] == SUBJECT]

res = sv.retrieve(RetrievalRequest(query=QUERY, subject=SUBJECT, top_k=10,
                                   source_types=("teaching_material",)))
A = [h.source_id for h in res.hits]
qvec = None
import urllib.request  # noqa: E402
req = urllib.request.Request("http://127.0.0.1:11434/api/embed",
    data=json.dumps({"model": "bge-m3:567m", "input": [QUERY]}, ensure_ascii=False).encode(),
    headers={"Content-Type": "application/json"}, method="POST")
with urllib.request.urlopen(req, timeout=120) as r:
    qvec = np.asarray(json.loads(r.read().decode())["embeddings"][0], dtype=np.float32)
qvec /= np.linalg.norm(qvec) + 1e-12
sims = UNIT_V[subj] @ qvec
B = [IDS[subj[j]] for j in np.argsort(-sims)[:10]]
C = rrf([A, B])[:10]


def rows(ids):
    out = []
    for uid in ids:
        t = texts.get(uid, "")
        out.append({"unit_id": uid, "page": next(
            (u["pdf_page"] for u in CORPUS if u["unit_id"] == uid), None),
            "has_renda": "人民代表大会" in t,
            "has_genben": "根本政治制度" in t,
            "head": t[:100]})
    return out


a3 = {"query": QUERY, "subject": SUBJECT, "A": rows(A), "B": rows(B), "C": rows(C),
      "any_has_renda": {"A": any(r["has_renda"] for r in rows(A)),
                        "B": any(r["has_renda"] for r in rows(B)),
                        "C": any(r["has_renda"] for r in rows(C))}}
(HERE / "a3_probe.json").write_text(json.dumps(a3, ensure_ascii=False, indent=1),
                                    encoding="utf-8")
print(json.dumps({"any_has_renda": a3["any_has_renda"],
                  "A_top3": [(r["unit_id"], r["page"], r["has_renda"]) for r in a3["A"][:3]],
                  "B_top3": [(r["unit_id"], r["page"], r["has_renda"]) for r in a3["B"][:3]],
                  "C_top3": [(r["unit_id"], r["page"], r["has_renda"]) for r in a3["C"][:3]]},
                 ensure_ascii=True, indent=1))
