"""P6 Evidence Sufficiency Gate (rule prototype, experiment-only).

Layers stay separate: source trust (eligible upstream), retrieval relevance
(topic coverage), evidence sufficiency (a distinctive topic phrase).  Text is
normalised (whitespace/punctuation removed) so OCR line breaks do not break
phrase matching, and template words are stripped before any comparison.
"""
from __future__ import annotations

import json
import math
import re
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
CORPUS = json.loads((HERE / "corpus.json").read_text(encoding="utf-8"))
GOLD = json.loads((HERE / "gold.json").read_text(encoding="utf-8"))
RESULTS = json.loads((HERE / "results.json").read_text(encoding="utf-8"))

TEMPLATE = re.compile(r"(什么是|是什么|请解释|有哪些内容|怎么理解|有哪些|怎么|如何|请|解释|？|。|，|,|\?)")
STOP = {"我国", "一个", "我们", "什么", "是什", "么是", "如何", "怎么", "哪些",
        "基本", "内容", "解释", "请解", "请", "它", "这个"}


def norm(s: str) -> str:
    return re.sub(r"[^\u4e00-\u9fffA-Za-z0-9]+", "", s or "").lower()


TEXTS = {u["unit_id"]: norm(u["text"]) for u in CORPUS}
N = len(CORPUS)
DF: Counter = Counter()
for t in TEXTS.values():
    seen = set()
    for n in (2, 3, 4):
        for i in range(len(t) - n + 1):
            g = t[i:i + n]
            if g not in seen:
                seen.add(g); DF[g] += 1


def topic(q: str) -> str:
    return norm(TEMPLATE.sub("", q))


def ngrams(text: str, n: int) -> list[str]:
    out = []
    for i in range(len(text) - n + 1):
        g = text[i:i + n]
        if g not in STOP and g not in out:
            out.append(g)
    return out


def classify(q: str, ranked: list[str]) -> dict:
    t = topic(q)
    terms2 = ngrams(t, 2)
    ph4 = ngrams(t, 4)
    specific4 = [x for x in ph4 if 0 < DF.get(x, 0) <= 50]
    unseen4 = [x for x in ph4 if DF.get(x, 0) == 0]
    if not terms2:
        return {"state": "INSUFFICIENT", "reason": "no topic terms"}
    if not ranked:
        return {"state": "NO_TRUSTED_EVIDENCE", "reason": "no hits"}
    best = (0.0, False)
    for uid in ranked[:5]:
        text = TEXTS.get(uid, "")
        cov = sum(1 for x in terms2 if x in text) / len(terms2)
        phrase = any(x in text for x in specific4) if specific4 else False
        if (phrase, cov) > (best[1], best[0]):
            best = (cov, phrase)
    cov, has_phrase = best
    if not has_phrase:
        return {"state": "NO_TRUSTED_EVIDENCE" if unseen4 else "RELEVANT_BUT_UNSUPPORTED",
                "coverage": round(cov, 3), "unseen_topic_phrases": len(unseen4)}
    if cov >= 0.6:
        state = "SUFFICIENT"
    elif cov >= 0.4:
        state = "PARTIALLY_SUFFICIENT"
    else:
        state = "INSUFFICIENT"
    return {"state": state, "coverage": round(cov, 3),
            "unseen_topic_phrases": len(unseen4)}


def main() -> int:
    rows = []
    for r in RESULTS["per_query"]:
        g = next(x for x in GOLD if x["query_id"] == r["query_id"])
        rows.append({"query_id": r["query_id"], "subject": r["subject"],
                     "level": r["gold_level"],
                     "A": classify(g["query_text"], r["A"]),
                     "C": classify(g["query_text"], r["C"])})
    pos = [x for x in rows if x["level"] != "NO_EVIDENCE"]
    neg = [x for x in rows if x["level"] == "NO_EVIDENCE"]
    summary = {}
    for m in ("A", "C"):
        states = Counter(x[m]["state"] for x in rows)
        sup = sum(1 for x in pos if x[m]["state"] in ("SUFFICIENT", "PARTIALLY_SUFFICIENT"))
        rej = sum(1 for x in neg if x[m]["state"] != "SUFFICIENT")
        summary[m] = {"states": dict(states),
                      "positive_supported_rate": round(sup / len(pos), 4),
                      "negative_rejected_rate": round(rej / len(neg), 4)}
        print(json.dumps({"method": m, **summary[m]}, ensure_ascii=True))
    (HERE / "gate_results.json").write_text(json.dumps(rows, ensure_ascii=False, indent=1),
                                            encoding="utf-8")
    (HERE / "gate_summary.json").write_text(json.dumps(summary, ensure_ascii=False, indent=1),
                                            encoding="utf-8")
    (HERE / "gate_a3.json").write_text(json.dumps(
        {"query": "我国人民代表大会制度的基本内容是什么？",
         "state_A": classify("我国人民代表大会制度的基本内容是什么？",
                             [r["unit_id"] for r in []])}, ensure_ascii=False), encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
