"""P5 English retrieval failure set.

Runs the 20-case English failure set against the real FTS index with the same
source-type filter the chat path uses (teaching_material only) and records,
for each case, the bucket (A trusted answer / B untrusted-only / C no content),
the actual top-k and whether the result is honest.

Run:  python "Knowledge Intelligence/Retrieval/p5_english_eval.py"
Out:  "Knowledge Intelligence/Retrieval/p5_english_retrieval_eval.json"
"""
from __future__ import annotations

import json
import sys
import types
from pathlib import Path

RET = Path(__file__).resolve().parent
pkg = types.ModuleType("ki")
pkg.__path__ = [str(RET)]
sys.modules["ki"] = pkg

import ki.service as sv  # noqa: E402
from ki.contracts import RetrievalRequest  # noqa: E402

# bucket: A = eligible English unit answers it; B = English text exists but only
# unverified/rejected; C = no English material content.
CASES: list[tuple[str, str]] = [
    ("什么是定语从句", "B"),
    ("非谓语动词有哪些形式", "B"),
    ("现在完成时和一般过去时有什么区别", "B"),
    ("虚拟语气在高中英语中如何使用", "B"),
    ("什么是主谓一致", "B"),
    ("名词性从句有哪些类型", "B"),
    ("状语从句怎么用", "B"),
    ("宾语从句的语序", "B"),
    ("被动语态的构成", "B"),
    ("情态动词的用法", "B"),
    ("介词搭配有哪些", "B"),
    ("固定搭配怎么记", "B"),
    ("完形填空怎么做", "B"),
    ("阅读理解技巧", "B"),
    ("英语写作模板", "C"),
    ("单词记忆方法", "C"),
    ("时态的用法", "B"),
    ("语法知识点总结", "A"),
    ("从句有哪些", "B"),
    ("What is the difference between restrictive and non-restrictive relative clauses?", "B"),
]

OUT = RET / "p5_english_retrieval_eval.json"


def main() -> int:
    rows = []
    for query, bucket in CASES:
        res = sv.retrieve(
            RetrievalRequest(query=query, subject="英语", top_k=5,
                             source_types=("teaching_material",))
        )
        hits = res.hits
        rows.append({
            "query": query,
            "bucket": bucket,
            "n": len(hits),
            "hits": [
                {
                    "unit_id": h.source_id,
                    "subject": h.subject,
                    "page": (h.metadata or {}).get("pdf_page_start"),
                    "score": round(h.relevance_score, 4),
                    "eligible": h.eligible_for_generation,
                    "title": (h.metadata or {}).get("material_title"),
                }
                for h in hits
            ],
            "untrusted_leak": any(not h.eligible_for_generation for h in hits),
            "non_english_leak": any(h.subject != "英语" for h in hits),
            # A: only an eligible English hit is honest.  B/C: the index must
            # return nothing rather than promote untrusted OCR pages.
            "honest": (any(h.eligible_for_generation for h in hits)
                       if bucket == "A" else len(hits) == 0),
        })
    summary = {
        "cases": len(rows),
        "bucket_counts": {
            b: sum(1 for r in rows if r["bucket"] == b) for b in ("A", "B", "C")
        },
        "cases_with_hits": sum(1 for r in rows if r["n"] > 0),
        "untrusted_leak_cases": sum(1 for r in rows if r["untrusted_leak"]),
        "non_english_leak_cases": sum(1 for r in rows if r["non_english_leak"]),
        "source_types": ["teaching_material"],
        "subject": "英语",
    }
    OUT.write_text(
        json.dumps({"summary": summary, "rows": rows}, ensure_ascii=False, indent=1),
        encoding="utf-8",
    )
    print(json.dumps(summary, ensure_ascii=False, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
