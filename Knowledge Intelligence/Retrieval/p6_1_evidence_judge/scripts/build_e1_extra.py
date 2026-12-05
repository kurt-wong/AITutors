"""P6.1.1: append 4 real E1 samples (same-subject, non-supporting) to the 20."""
from __future__ import annotations

import json
from pathlib import Path

HERE = Path(__file__).resolve().parents[1]
RET = HERE.parent
CORPUS = {u["unit_id"]: u for u in json.loads(
    (RET / "p6_experiments" / "corpus.json").read_text(encoding="utf-8"))}
ORIG = HERE / "data" / "p6_1_gold_20.jsonl"
OUT = HERE / "data" / "p6_1_gold_24.jsonl"

EXTRA = [
    dict(sid="S21", subject="数学", grade="E1",
         query="如何求函数的值域？",
         evidence=["tmu-30fde116-p066-u08"],
         claims=[("求值域的方法（换元、单调性、判别式等）", "值域")],
         note="同章资料讲的是定义域，不涉及值域求法"),
    dict(sid="S22", subject="物理", grade="E1",
         query="牛顿第二定律的适用条件是什么？",
         evidence=["tmu-67ef26de-p048-u04"],
         claims=[("牛顿第二定律的适用条件（惯性系、宏观低速等）", "牛顿第二定律")],
         note="受力分析步骤，属力学但未讲牛顿第二定律适用条件"),
    dict(sid="S23", subject="生物", grade="E0",
         query="光合作用的光反应和暗反应分别发生了什么？",
         evidence=["tmu-3c987823-p018-u00"],
         claims=[("光反应中水的光解与ATP/NADPH生成", "光反应"),
                 ("暗反应中CO2的固定与还原", "暗反应")],
         note="细胞是基本生命系统，属生物但不涉及光合作用过程"),
    dict(sid="S24", subject="化学", grade="E0",
         query="氧化还原反应的本质是什么？",
         evidence=["tmu-7c44ea4a-p002-u01"],
         claims=[("氧化还原的本质是电子转移", "电子转移"),
                 ("化合价升降是判断依据", "化合价")],
         note="俗名清单，属化学但未讲氧化还原本质"),
]


def main() -> int:
    rows = [json.loads(x) for x in ORIG.read_text(encoding="utf-8").splitlines() if x.strip()]
    for s in EXTRA:
        ev = []
        for uid in s["evidence"]:
            u = CORPUS[uid]
            ev.append({"source_id": uid, "material_id": u["material_id"],
                       "subject": u["subject"], "pdf_page": u["pdf_page"],
                       "text": u["text"], "trust_status": "eligible"})
        joined = "\n".join(e["text"] for e in ev)
        rows.append({
            "sample_id": s["sid"], "subject": s["subject"], "query": s["query"],
            "expected_grade": s["grade"],
            "expected_claims": [{"text": t, "probe": p, "probe_present": p in joined}
                                for t, p in s["claims"]],
            "evidence": ev, "multi_evidence_required": False,
            "contradiction_detected": False,
            "sample_origin": "REAL_SOURCE_MANUAL_QUERY",
            "review_status": "DSH_LABELED_NEEDS_MIMO", "note": s["note"],
        })
    OUT.write_text("\n".join(json.dumps(r, ensure_ascii=False) for r in rows) + "\n",
                   encoding="utf-8")
    from collections import Counter
    print(json.dumps({"total": len(rows),
                      "dist": dict(Counter(r["expected_grade"] for r in rows)),
                      "new": len(EXTRA)}, ensure_ascii=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
