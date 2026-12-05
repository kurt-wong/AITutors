"""P7 real-question set and FTS retrieval/flow check (no LLM, read-only)."""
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

OUT_SET = HERE / "P7_SAMPLE_SET.jsonl"
OUT_RES = HERE / "P7_SAMPLE_RESULTS.jsonl"

QS = [
    ("语文", "文言文虚词“之”的用法有哪些？", "之的用法"),
    ("语文", "病句辨析的常见方法是什么？", "病句"),
    ("语文", "古诗词鉴赏有哪些表达技巧？", "表达技巧"),
    ("语文", "议论文作文如何安排结构？", "议论文"),
    ("语文", "常见修辞手法及其作用是什么？", "修辞"),
    ("语文", "文言文断句的方法是什么？", "断句"),
    ("语文", "现代文阅读中标题有什么作用？", "标题"),
    ("语文", "诗歌鉴赏如何分析意象？", "意象"),
    ("语文", "语言运用得体要注意什么？", "得体"),
    ("语文", "小说人物形象如何分析？", "人物形象"),
    ("数学", "如何判断函数的单调性？", "单调性"),
    ("数学", "三角函数诱导公式有哪些？", "诱导公式"),
    ("数学", "等差数列的通项公式是什么？", "等差数列"),
    ("数学", "等比数列前n项和怎么求？", "等比数列"),
    ("数学", "如何用导数求切线方程？", "切线"),
    ("数学", "椭圆的离心率怎么求？", "离心率"),
    ("数学", "平面向量数量积怎么计算？", "数量积"),
    ("数学", "一元二次不等式怎么解？", "不等式"),
    ("数学", "古典概型概率怎么计算？", "古典概型"),
    ("数学", "线面平行的判定定理是什么？", "线面平行"),
    ("物理", "牛顿第二定律的表达式和适用条件是什么？", "牛顿第二定律"),
    ("物理", "动能定理的内容是什么？", "动能定理"),
    ("物理", "机械能守恒的条件是什么？", "机械能守恒"),
    ("物理", "电场强度怎么定义？", "电场强度"),
    ("物理", "带电粒子在磁场中如何运动？", "磁场"),
    ("物理", "楞次定律怎么判断感应电流方向？", "楞次定律"),
    ("物理", "光的折射定律是什么？", "折射"),
    ("物理", "动量守恒的条件是什么？", "动量守恒"),
    ("物理", "平抛运动怎么分解？", "平抛"),
    ("物理", "伏安法测电阻怎么连接电路？", "电阻"),
    ("化学", "氧化还原反应的本质是什么？", "氧化还原"),
    ("化学", "离子方程式怎么写？", "离子方程式"),
    ("化学", "化学平衡移动的影响因素有哪些？", "平衡移动"),
    ("化学", "原电池的工作原理是什么？", "原电池"),
    ("化学", "电解池的电极反应怎么写？", "电解"),
    ("化学", "常见有机物官能团有哪些？", "官能团"),
    ("化学", "物质的量相关计算怎么做？", "物质的量"),
    ("化学", "元素周期律有哪些表现？", "周期律"),
    ("化学", "盐类水解的规律是什么？", "水解"),
    ("化学", "气体摩尔体积是多少？", "摩尔体积"),
    ("生物", "光合作用的光反应和暗反应是什么？", "光合作用"),
    ("生物", "细胞呼吸的过程是什么？", "细胞呼吸"),
    ("生物", "基因分离定律的实质是什么？", "分离定律"),
    ("生物", "伴性遗传有什么特点？", "伴性遗传"),
    ("生物", "DNA复制的过程是什么？", "DNA复制"),
    ("生物", "蛋白质合成包括哪些步骤？", "蛋白质合成"),
    ("生物", "生态系统能量流动的特点是什么？", "能量流动"),
    ("生物", "酶的特性有哪些？", "酶"),
    ("生物", "细胞膜的结构和功能是什么？", "细胞膜"),
    ("生物", "免疫调节的过程是什么？", "免疫"),
    ("政治", "我国人民代表大会制度的基本内容是什么？", "人民代表大会"),
    ("政治", "我国基本经济制度包括哪些内容？", "基本经济制度"),
    ("历史", "辛亥革命的历史意义是什么？", "辛亥革命"),
    ("历史", "秦朝中央集权制度的特点是什么？", "中央集权"),
    ("地理", "等高线地形图如何判读？", "等高线"),
    ("地理", "洋流对气候有什么影响？", "洋流"),
    ("英语", "什么是定语从句？", "定语从句"),
    ("英语", "非谓语动词有哪些形式？", "非谓语"),
    ("英语", "现在完成时和一般过去时有什么区别？", "现在完成时"),
    ("英语", "虚拟语气怎么用？", "虚拟语气"),
]


def terms(q: str) -> list[str]:
    import re
    out = []
    for run in re.findall(r"[\u4e00-\u9fffA-Za-z0-9]{2,}", q):
        for i in range(len(run) - 1):
            t = run[i:i + 2]
            if t not in out:
                out.append(t)
    return out


def split(q: str, hits: list[dict]) -> tuple[list[dict], list[dict]]:
    support, expansion = [], []
    for i, h in enumerate(hits):
        text = h.get("content") or ""
        t = terms(q)
        cov = sum(1 for x in t if x in text) / len(t) if t else 0
        phrase = False
        import re
        for run in re.findall(r"[\u4e00-\u9fffA-Za-z0-9]{2,}", q):
            for j in range(len(run) - 3):
                if run[j:j + 4] in text:
                    phrase = True
        if (phrase and cov >= 0.25) or cov >= 0.7:
            support.append(h)
        elif cov >= 0.12:
            expansion.append(h)
    return support[:3], expansion[:3]


def main() -> int:
    rows, results = [], []
    for i, (subject, q, topic) in enumerate(QS, 1):
        rows.append({"sample_id": f"P7-{i:02d}", "subject": subject, "query": q,
                     "expected_topic": topic, "sample_origin": "REAL_SOURCE_MANUAL_QUERY",
                     "review_status": "DSH_LABELED_NEEDS_MIMO"})
        res = sv.retrieve(RetrievalRequest(query=q, subject=subject, top_k=8,
                                           source_types=("teaching_material",)))
        hits = [{"source_id": h.source_id, "subject": h.subject,
                 "page": (h.metadata or {}).get("pdf_page_start"),
                 "title": (h.metadata or {}).get("material_title"),
                 "content": h.content} for h in res.hits]
        support, expansion = split(q, hits)
        leak = [h["source_id"] for h in hits if h["subject"] != subject]
        status = ("HAS_SUPPORT" if support else
                  "EXPANSION_ONLY" if expansion else "NO_EVIDENCE")
        results.append({
            "sample_id": f"P7-{i:02d}", "subject": subject, "query": q,
            "expected_topic": topic, "status": status,
            "support": [{"unit_id": h["source_id"], "page": h["page"],
                         "title": h["title"]} for h in support],
            "expansion": [{"unit_id": h["source_id"], "page": h["page"],
                           "title": h["title"]} for h in expansion],
            "candidate_count": len(hits), "cross_subject_leak": leak,
            "untrusted_leak": 0,
        })
    OUT_SET.write_text("\n".join(json.dumps(r, ensure_ascii=False) for r in rows) + "\n",
                       encoding="utf-8")
    OUT_RES.write_text("\n".join(json.dumps(r, ensure_ascii=False) for r in results) + "\n",
                       encoding="utf-8")
    from collections import Counter
    print(json.dumps({"samples": len(rows),
                      "by_subject": dict(Counter(r["subject"] for r in rows)),
                      "status": dict(Counter(r["status"] for r in results)),
                      "leaks": sum(len(r["cross_subject_leak"]) for r in results)},
                     ensure_ascii=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
