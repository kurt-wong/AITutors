"""120-question real retrieval evaluation against the production FTS path."""
from __future__ import annotations

import json
import sys
import types
from pathlib import Path

HERE = Path(__file__).resolve().parent
RET = HERE.parent
sys.path.insert(0, str(RET))
pkg = types.ModuleType("ki")
pkg.__path__ = [str(RET)]
sys.modules["ki"] = pkg

import ki.service as sv  # noqa: E402
from ki.contracts import RetrievalRequest  # noqa: E402

CORPUS = json.loads((RET / "p6_experiments" / "corpus.json").read_text(encoding="utf-8"))
P7 = [json.loads(x) for x in (RET / "p7_pilot" / "P7_SAMPLE_SET.jsonl").read_text(
    encoding="utf-8").splitlines() if x.strip()]

NEW = [
    ("数学", "二次函数的最大值怎么求？", ["二次函数", "最大值"]),
    ("数学", "指数函数的图像有什么特点？", ["指数函数", "图像"]),
    ("数学", "对数的运算法则有哪些？", ["对数", "运算法则"]),
    ("数学", "直线与圆的位置关系怎么判断？", ["直线与圆", "位置关系"]),
    ("数学", "随机抽样有哪些方法？", ["随机抽样", "简单随机"]),
    ("物理", "摩擦力的方向怎么判断？", ["摩擦力", "方向"]),
    ("物理", "电场线有什么特点？", ["电场线", "特点"]),
    ("物理", "电容的定义式是什么？", ["电容", "定义"]),
    ("物理", "变压器的原理是什么？", ["变压器", "原理"]),
    ("物理", "核反应方程怎么写？", ["核反应", "方程"]),
    ("化学", "物质的分类方法有哪些？", ["物质分类", "分类"]),
    ("化学", "离子共存问题怎么判断？", ["离子共存", "共存"]),
    ("化学", "气体摩尔体积是多少？", ["摩尔体积", "22.4"]),
    ("化学", "酯化反应的条件是什么？", ["酯化", "浓硫酸"]),
    ("化学", "原电池的正负极怎么判断？", ["原电池", "正极", "负极"]),
    ("生物", "细胞学说的内容是什么？", ["细胞学说"]),
    ("生物", "ATP的结构和功能是什么？", ["ATP", "结构"]),
    ("生物", "基因表达的过程是什么？", ["基因表达", "转录", "翻译"]),
    ("生物", "种群密度怎么调查？", ["种群密度", "样方法"]),
    ("生物", "生态金字塔是什么？", ["生态金字塔", "能量金字塔"]),
    ("英语", "名词复数的变化规则是什么？", ["名词", "复数"]),
    ("英语", "冠词a和the的用法区别是什么？", ["冠词", "定冠词"]),
    ("英语", "常见介词搭配有哪些？", ["介词", "搭配"]),
    ("英语", "形容词比较级怎么构成？", ["比较级", "形容词"]),
    ("英语", "被动语态的构成是什么？", ["被动语态", "be"]),
    ("英语", "不定式和动名词有什么区别？", ["不定式", "动名词"]),
    ("英语", "动名词作主语怎么用？", ["动名词", "主语"]),
    ("英语", "宾语从句的语序是什么？", ["宾语从句", "语序"]),
    ("英语", "条件状语从句用什么时态？", ["条件状语从句", "时态"]),
    ("英语", "虚拟语气在if从句中怎么用？", ["虚拟语气", "从句"]),
    ("英语", "主谓一致有哪些规则？", ["主谓一致", "规则"]),
    ("语文", "文言实词一词多义怎么判断？", ["实词", "一词多义"]),
    ("语文", "词类活用有哪些类型？", ["词类活用", "活用"]),
    ("语文", "古今异义词怎么辨析？", ["古今异义"]),
    ("语文", "语句衔接题怎么做？", ["衔接", "语句"]),
    ("语文", "谦敬辞怎么正确使用？", ["谦敬", "得体"]),
    ("政治", "宏观调控的手段有哪些？", ["宏观调控", "经济手段"]),
    ("政治", "新发展理念包括哪些内容？", ["新发展理念", "创新"]),
    ("政治", "人民代表大会有哪些职权？", ["人民代表大会", "职权"]),
    ("政治", "民族区域自治制度是什么？", ["民族区域自治"]),
    ("政治", "文化自信的来源是什么？", ["文化自信"]),
    ("政治", "矛盾分析法怎么用？", ["矛盾", "分析法"]),
    ("政治", "实践和认识的关系是什么？", ["实践", "认识"]),
    ("政治", "依法治国的基本要求是什么？", ["依法治国", "要求"]),
    ("历史", "商鞅变法的内容和影响是什么？", ["商鞅变法", "内容"]),
    ("历史", "汉武帝大一统的措施有哪些？", ["汉武帝", "大一统"]),
    ("历史", "科举制的形成和影响是什么？", ["科举", "影响"]),
    ("历史", "洋务运动的口号和作用是什么？", ["洋务运动", "自强"]),
    ("历史", "新文化运动的主要内容是什么？", ["新文化运动", "民主"]),
    ("历史", "新中国成立的历史意义是什么？", ["新中国成立", "意义"]),
    ("历史", "工业革命的影响有哪些？", ["工业革命", "影响"]),
    ("历史", "冷战形成的原因是什么？", ["冷战", "原因"]),
    ("地理", "大气受热过程是什么？", ["大气受热", "太阳辐射"]),
    ("地理", "气压带风带怎么分布？", ["气压带", "风带"]),
    ("地理", "水循环的环节有哪些？", ["水循环", "环节"]),
    ("地理", "河流地貌是怎么形成的？", ["河流地貌", "侵蚀"]),
    ("地理", "人口迁移的原因有哪些？", ["人口迁移", "原因"]),
    ("地理", "农业区位因素有哪些？", ["农业区位", "因素"]),
    ("地理", "工业集聚的好处是什么？", ["工业集聚", "集聚"]),
    ("地理", "区域协调发展是什么？", ["区域协调", "发展"]),
]


def norm(s: str) -> str:
    import re
    return re.sub(r"[^\u4e00-\u9fffA-Za-z0-9]+", "", s or "").lower()


def find_gold(subject: str, anchors: list[str]) -> list[dict]:
    out = []
    for u in CORPUS:
        if u["subject"] != subject:
            continue
        body = norm(u["text"])
        matched = [a for a in anchors if norm(a) in body]
        if matched:
            out.append({"unit_id": u["unit_id"], "material_id": u["material_id"],
                        "page": u["pdf_page"], "title": u["material_title"],
                        "anchors": matched, "len": len(u["text"]),
                        "quote": (u["text"] or "")[:160]})
    return out


def mrr_standard(rows) -> float:
    ans = [x for x in rows if x["gold_grade"] != "NO_EVIDENCE"]
    return round(sum((1.0 / x["gold_rank"] if x["gold_rank"] else 0.0)
                     for x in ans) / max(1, len(ans)), 4)


def mrr_hit_only(rows) -> float:
    hit = [x for x in rows if x["gold_rank"]]
    return round(sum(1.0 / x["gold_rank"] for x in hit) / max(1, len(hit)), 4)


def main() -> int:
    rows = []
    qid = 0
    for s in P7:
        qid += 1
        anchors = [s.get("expected_topic") or s["query"]]
        rows.append({"question_id": f"Q{qid:03d}", "subject": s["subject"],
                     "question": s["query"], "anchors": anchors,
                     "origin": "P7_PILOT_SAMPLE"})
    for subject, q, anchors in NEW:
        qid += 1
        rows.append({"question_id": f"Q{qid:03d}", "subject": subject,
                     "question": q, "anchors": anchors, "origin": "MANUAL_REAL_QUESTION"})

    gold_rows, results = [], []
    for r in rows:
        gold = find_gold(r["subject"], r["anchors"])
        grade = "E3" if any(g["len"] >= 200 for g in gold) else (
            "E2" if gold else "NO_EVIDENCE")
        gold_rows.append({**r, "gold_units": [g["unit_id"] for g in gold],
                          "gold_pages": [g["page"] for g in gold],
                          "supporting_quotes": [g["quote"] for g in gold[:2]],
                          "evidence_grade": grade,
                          "annotation_status": "AUTO_CONTENT_MATCH_NEEDS_MIMO",
                          "gold_count": len(gold)})
        res = sv.retrieve(RetrievalRequest(query=r["question"], subject=r["subject"],
                                           top_k=10,
                                           source_types=("teaching_material",)))
        hits = [{"unit_id": h.source_id, "page": (h.metadata or {}).get("pdf_page_start"),
                 "subject": h.subject, "eligible": h.eligible_for_generation,
                 "score": round(h.relevance_score, 4),
                 "quote": (h.content or "")[:120]} for h in res.hits]
        gold_ids = {g["unit_id"] for g in gold}
        ranks = [i + 1 for i, h in enumerate(hits) if h["unit_id"] in gold_ids]
        results.append({**r, "gold_grade": grade,
                        "retrieved": hits, "gold_rank": ranks[0] if ranks else None,
                        "recall1": bool(ranks and ranks[0] == 1),
                        "recall5": bool(ranks and ranks[0] <= 5),
                        "recall10": bool(ranks and ranks[0] <= 10),
                        "leak_subject": [h["unit_id"] for h in hits
                                         if h["subject"] != r["subject"]],
                        "leak_untrusted": [h["unit_id"] for h in hits
                                           if not h["eligible"]]})

    def m(key: str, subset=None) -> float:
        rows2 = [x for x in results if (subset is None or x["subject"] == subset)]
        rows2 = [x for x in rows2 if x["gold_grade"] != "NO_EVIDENCE"]
        return round(sum(1 for x in rows2 if x[key]) / len(rows2), 4) if rows2 else None

    metrics = {"samples": len(results),
               "by_subject": {s: sum(1 for x in results if x["subject"] == s)
                              for s in sorted({x["subject"] for x in results})},
               "no_evidence": sum(1 for x in results if x["gold_grade"] == "NO_EVIDENCE"),
               "recall1": m("recall1"), "recall5": m("recall5"),
               "recall10": m("recall10"),
               "mrr": mrr_standard(results),
               "mrr_hit_only": mrr_hit_only(results),
               "mrr_denominator": sum(1 for x in results if x["gold_grade"] != "NO_EVIDENCE"),
               "subject_leak": sum(len(x["leak_subject"]) for x in results),
               "untrusted_leak": sum(len(x["leak_untrusted"]) for x in results),
               "per_subject_recall5": {s: m("recall5", s)
                                       for s in sorted({x["subject"] for x in results})}}
    OUT = HERE / "evaluation"
    OUT.mkdir(parents=True, exist_ok=True)
    import hashlib
    from datetime import datetime, timezone
    gold_text = "\n".join(json.dumps(x, ensure_ascii=False) for x in gold_rows) + "\n"
    import uuid
    run_meta = {"run_id": "scq-" + uuid.uuid4().hex[:12],
                "run_at": datetime.now(timezone.utc).isoformat(),
                "gold_path": str(OUT / "gold_120.jsonl"),
                "gold_sha256": hashlib.sha256(gold_text.encode("utf-8")).hexdigest(),
                "gold_version": "gold_120_v2",
                "queries": len(results),
                "answerable": sum(1 for x in results if x["gold_grade"] != "NO_EVIDENCE"),
                "no_evidence": sum(1 for x in results if x["gold_grade"] == "NO_EVIDENCE")}
    (OUT / "gold_120.jsonl").write_text(
        "\n".join(json.dumps(x, ensure_ascii=False) for x in gold_rows) + "\n",
        encoding="utf-8")
    (OUT / "retrieval_baseline.json").write_text(
        json.dumps({"run": run_meta, "metrics": metrics, "results": results},
                   ensure_ascii=False, indent=1), encoding="utf-8")
    print(json.dumps(metrics, ensure_ascii=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
