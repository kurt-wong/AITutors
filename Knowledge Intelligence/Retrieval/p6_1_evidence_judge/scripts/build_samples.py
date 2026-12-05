"""Build the P6.1 20-sample Evidence Judge set from real eligible units.

Every sample cites real unit ids from corpus.json; the builder only packages
them.  Grades and expected claims are authored by reading the unit text; the
quality report records whether each claim probe is present so reviewers can
see which claims are (not) supported by the packaged evidence.
"""
from __future__ import annotations

import json
import re
from pathlib import Path

HERE = Path(__file__).resolve().parents[1]
P61 = HERE / "p6_1_evidence_judge"
CORPUS = {u["unit_id"]: u for u in json.loads(
    (HERE.parent / "p6_experiments" / "corpus.json").read_text(encoding="utf-8"))}

A3 = "我国人民代表大会制度的基本内容是什么？"
QIN_COND = "秦朝中央集权制度形成的经济、社会、思想条件分别是什么？"
QIN_FULL = "秦朝中央集权制度形成的条件与主要特点是什么？"
GEO_CONTOUR = "海拔和相对高度有什么区别？等高线地形图上的等高线是什么？"
GEO_COMBO = "在等高线地形图上如何判读地形部位，并绘制和判读地形剖面图？"

SAMPLES = [
    dict(sid="S01", subject="地理", query=GEO_CONTOUR, grade="E3",
         evidence=["tmu-655b8811-p003-u02"],
         claims=[("海拔是某地高出海平面的垂直距离", "海平面"),
                 ("相对高度是一个地点高出另一个地点的垂直距离", "相对高度"),
                 ("等高线是地图上海拔相等的各点的连线", "等高线")],
         note="单 Chunk 直接支持三个核心结论"),
    dict(sid="S02", subject="历史", query=QIN_COND, grade="E3",
         evidence=["tmu-003985b1-p032-u01"],
         claims=[("经济条件是小农经济需要强有力的国家政权", "小农经济"),
                 ("社会条件是巩固和维护国家统一", "国家统一"),
                 ("思想条件是法家思想奠定理论基础", "法家")],
         note="单 Chunk 覆盖三个条件"),
    dict(sid="S03", subject="政治", query="原始社会解体的原因和过程是什么？", grade="E3",
         evidence=["tmu-0cfa60b1-p021-u04"],
         claims=[("生产力发展、个体劳动盛行", "个体劳动"),
                 ("生产资料私有制确立", "私有制"),
                 ("贫富分化加剧", "贫富分化")],
         note="单 Chunk 覆盖原因与过程"),
    dict(sid="S04", subject="化学", query="纯碱、小苏打、熟石灰的化学式分别是什么？", grade="E3",
         evidence=["tmu-7c44ea4a-p002-u01"],
         claims=[("纯碱是 Na2CO3", "Na2CO3"),
                 ("小苏打是 NaHCO3", "NaHCO3"),
                 ("熟石灰是 Ca(OH)2", "Ca(OH)2")],
         note="单 Chunk 列出俗名与化学式"),
    dict(sid="S05", subject="历史",
         query="春秋战国时期社会转型在政治、经济、思想三个方面有哪些表现？", grade="E3",
         evidence=["tmu-003985b1-p029-u00"],
         claims=[("政治：商鞅变法等制度变革", "商鞅变法"),
                 ("经济：重农抑商、奖励耕织", "重农抑商"),
                 ("思想：百家争鸣", "百家争鸣")],
         note="材料覆盖制度/经济，未覆盖思想层面"),
    dict(sid="S06", subject="地理",
         query="等高线地形图上水库坝址和宿营地的选址原则是什么？", grade="E3",
         evidence=["tmu-655b8811-p004-u00"],
         claims=[("水库坝址选在等高线密集的峡谷处", "坝址"),
                 ("宿营地应避开河谷、陡崖等危险地形", "宿营")],
         note="材料有坝址原则，未见宿营地要求"),
    dict(sid="S07", subject="物理",
         query="打点计时器纸带如何选取和测量？如何由纸带求加速度？", grade="E2",
         evidence=["tmu-67ef26de-p030-u01"],
         claims=[("选择点迹清晰的纸带并隔点取计数点", "计数点"),
                 ("一次测量完毕再分段处理", "一次测量"),
                 ("用逐差法/图像法求加速度", "逐差法")],
         note="材料覆盖选取与测量，未覆盖求加速度方法"),
    dict(sid="S08", subject="生物",
         query="病毒的结构、遗传物质以及增殖方式是什么？", grade="E2",
         evidence=["tmu-3c987823-p019-u05"],
         claims=[("病毒无细胞结构，主要成分是核酸和蛋白质", "核酸"),
                 ("只含一种核酸作为遗传物质", "遗传物质"),
                 ("在宿主细胞内完成增殖", "增殖")],
         note="材料覆盖结构与遗传物质，增殖机制缺失"),
    dict(sid="S09", subject="政治", query=A3, grade="E1",
         evidence=["tmu-0cfa60b1-p031-u00"],
         claims=[("人民代表大会制度是根本政治制度", "人民代表大会"),
                 ("国家一切权力属于人民", "一切权力")],
         note="毛泽东思想页面，主题相关但不支持该问题"),
    dict(sid="S10", subject="政治", query=A3, grade="E1",
         evidence=["tmu-0cfa60b1-p084-u00"],
         claims=[("人民代表大会制度是根本政治制度", "人民代表大会"),
                 ("国家一切权力属于人民", "一切权力")],
         note="历史与人民的选择页面，主题相关但不支持"),
    dict(sid="S11", subject="政治", query=A3, grade="E1",
         evidence=["tmu-0cfa60b1-p054-u05"],
         claims=[("人民代表大会制度是根本政治制度", "人民代表大会"),
                 ("国家一切权力属于人民", "一切权力")],
         note="公有制经济页面，主题相关但不支持"),
    dict(sid="S12", subject="历史", query="秦朝中央集权制度的主要特点是什么？", grade="E1",
         evidence=["tmu-003985b1-p036-u00"],
         claims=[("皇权独尊、中央集权", "皇权"),
                 ("郡县制取代分封制", "郡县")],
         note="西汉初期政治页面，同科但非秦朝"),
    dict(sid="S13", subject="化学", query="纯碱和小苏打的化学式是什么？", grade="E0",
         evidence=["tmu-003985b1-p032-u01"],
         claims=[("纯碱是 Na2CO3", "Na2CO3"),
                 ("小苏打是 NaHCO3", "NaHCO3")],
         note="历史材料，与化学问题无关"),
    dict(sid="S14", subject="历史", query=QIN_COND, grade="E0",
         evidence=["tmu-655b8811-p005-u01"],
         claims=[("经济条件是小农经济需要强有力政权", "小农经济"),
                 ("思想条件是法家思想", "法家")],
         note="地理剖面图材料，与历史问题无关"),
    dict(sid="S15", subject="政治", query=A3, grade="NO_EVIDENCE",
         evidence=[],
         claims=[("人民代表大会制度是根本政治制度", "人民代表大会")],
         note="政治 eligible 库无该主题内容（P5/P6 已确认）"),
    dict(sid="S16", subject="英语", query="什么是定语从句？", grade="NO_EVIDENCE",
         evidence=[],
         claims=[("定语从句修饰名词", "定语从句")],
         note="英语 eligible 单元均为封面/目录，无语法讲解"),
    dict(sid="S17", subject="地理", query=GEO_COMBO, grade="E3",
         evidence=["tmu-655b8811-p003-u02", "tmu-655b8811-p005-u01"],
         claims=[("等高线判读地形部位", "等高线"),
                 ("剖面图绘制与通视判读", "剖面图")],
         multi=True, note="需要两个 Unit 共同支持"),
    dict(sid="S18", subject="历史", query=QIN_FULL, grade="E3",
         evidence=["tmu-003985b1-p032-u00", "tmu-003985b1-p032-u01"],
         claims=[("中央集权形成的经济条件", "小农经济"),
                 ("中央集权制度的特点", "皇权")],
         multi=True, note="综合评述 + 条件特点两个 Unit"),
    dict(sid="S19", subject="数学",
         query="已知函数解析式求定义域时，分式、偶次方根、零次幂各有什么限制？抽象函数的定义域如何求？", grade="E2",
         evidence=["tmu-30fde116-p066-u08"],
         claims=[("分式要求分母不为零", "分母"),
                 ("偶次方根要求被开方式非负", "偶次方根"),
                 ("零次幂要求底数不为零", "零次幂"),
                 ("抽象函数定义域由内层函数值域决定", "抽象")],
         note="材料覆盖三类具体限制，未覆盖抽象函数定义域"),
    dict(sid="S20", subject="生物",
         query="蛋白质检测的原理、现象和注意事项是什么？", grade="E2",
         evidence=["tmu-3c987823-p029-u01"],
         claims=[("双缩脲试剂与蛋白质反应呈紫色", "紫色"),
                 ("反应实质是两个以上肽键的络合", "肽键"),
                 ("实验注意事项", "注意")],
         note="材料覆盖原理与现象，注意事项不完整"),
]


def main() -> int:
    rows, quality = [], []
    for s in SAMPLES:
        ev = []
        for uid in s["evidence"]:
            u = CORPUS.get(uid)
            if not u:
                quality.append({"sample": s["sid"], "ok": False, "why": f"missing unit {uid}"})
                continue
            ev.append({"source_id": uid, "material_id": u["material_id"],
                       "subject": u["subject"], "pdf_page": u["pdf_page"],
                       "text": u["text"], "trust_status": "eligible"})
        joined = "\n".join(e["text"] for e in ev)
        claims = []
        for text, probe in s["claims"]:
            claims.append({"text": text, "probe": probe, "probe_present": probe in joined})
        rows.append({
            "sample_id": s["sid"], "subject": s["subject"], "query": s["query"],
            "expected_grade": s["grade"], "expected_claims": claims,
            "evidence": ev, "multi_evidence_required": bool(s.get("multi")),
            "contradiction_detected": False, "sample_origin": "REAL_SOURCE_MANUAL_QUERY",
            "review_status": "DSH_LABELED_NEEDS_MIMO", "note": s["note"],
        })
        covered = sum(1 for c in claims if c["probe_present"])
        quality.append({"sample": s["sid"], "grade": s["grade"], "evidence": len(ev),
                        "claims": len(claims), "covered": covered,
                        "ok": len(ev) > 0 or s["grade"] == "NO_EVIDENCE"})
    data = HERE / "data" / "p6_1_gold_20.jsonl"
    data.parent.mkdir(parents=True, exist_ok=True)
    with data.open("w", encoding="utf-8") as fh:
        for r in rows:
            fh.write(json.dumps(r, ensure_ascii=False) + "\n")
    from collections import Counter
    dist = Counter(r["expected_grade"] for r in rows)
    multi = sum(1 for r in rows if r["multi_evidence_required"])
    (HERE / "reports").mkdir(exist_ok=True)
    (HERE / "reports" / "gold_quality_report.md").write_text(
        "# P6.1 Gold 样本质量报告\n\n"
        f"- 样本数：{len(rows)}\n- 等级分布：{dict(dist)}\n"
        f"- 多证据样本：{multi}\n- 真实矛盾样本：0（未找到可复核的真实矛盾，记录为缺口）\n"
        f"- 来源：全部为 eligible unit；标注人：DSH；状态：DSH_LABELED_NEEDS_MIMO\n\n"
        "| 样本 | 等级 | 证据数 | 声明数 | 探针命中 |\n|---|---|---|---|---|\n"
        + "\n".join(f"| {q['sample']} | {q['grade']} | {q['evidence']} | {q['claims']} | {q['covered']} |"
                    for q in quality)
        + "\n\n说明：探针命中仅表示关键词出现，不代表语义充分；等级由 DSH 阅读原文后人工标注，"
          "需 MIMO 独立抽查。S15/S16 为空证据负例。\n",
        encoding="utf-8")
    print(json.dumps({"samples": len(rows), "dist": dist, "multi": multi}, ensure_ascii=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
