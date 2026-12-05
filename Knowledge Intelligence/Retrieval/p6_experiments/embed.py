"""Embed eligible units and P6 queries with BGE-M3 via local Ollama."""
from __future__ import annotations

import json
import time
import urllib.request
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
MODEL = "bge-m3:567m"
BATCH = 16


def embed(texts: list[str]) -> np.ndarray:
    req = urllib.request.Request(
        "http://127.0.0.1:11434/api/embed",
        data=json.dumps({"model": MODEL, "input": texts}, ensure_ascii=False).encode(),
        headers={"Content-Type": "application/json"}, method="POST")
    with urllib.request.urlopen(req, timeout=300) as r:
        data = json.loads(r.read().decode())
    v = np.asarray(data["embeddings"], dtype=np.float32)
    v /= np.linalg.norm(v, axis=1, keepdims=True) + 1e-12
    return v


def main() -> int:
    corpus = json.loads((HERE / "corpus.json").read_text(encoding="utf-8"))
    gold = json.loads((HERE / "gold.json").read_text(encoding="utf-8"))
    ids = [u["unit_id"] for u in corpus]
    texts = [u["text"][:6000] for u in corpus]

    t0 = time.time()
    vecs = []
    for i in range(0, len(texts), BATCH):
        vecs.append(embed(texts[i:i + BATCH]))
    mat = np.vstack(vecs)
    t_corpus = time.time() - t0
    np.save(HERE / "unit_embeddings.npy", mat)
    (HERE / "unit_ids.json").write_text(json.dumps(ids), encoding="utf-8")

    t1 = time.time()
    qvecs = embed([g["query_text"] for g in gold])
    t_query = time.time() - t1
    np.save(HERE / "query_embeddings.npy", qvecs)

    meta = {"model": MODEL, "dim": int(mat.shape[1]), "units": len(ids),
            "corpus_seconds": round(t_corpus, 1), "query_seconds": round(t_query, 1),
            "batch": BATCH, "normalized": True, "created": time.strftime("%Y-%m-%dT%H:%M:%S")}
    (HERE / "embedding_meta.json").write_text(json.dumps(meta, ensure_ascii=False, indent=1),
                                              encoding="utf-8")
    print(json.dumps(meta, ensure_ascii=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
