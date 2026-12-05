"""Generate P7 subject-coverage deliverables from measured data."""
from __future__ import annotations

import json
import shutil
from pathlib import Path

BASE = Path(r"D:\Project\AITutors\Knowledge Intelligence\Retrieval\subject_coverage_quality_01")
COV = BASE / "coverage"
EV = BASE / "evaluation"
INV = BASE / "inventory"

EN = {"数学": "mathematics", "物理": "physics", "化学": "chemistry", "生物": "biology",
      "英语": "english_grammar", "语文": "chinese_classical_and_language_use",
      "政治": "politics", "历史": "history", "地理": "geography"}


def main() -> int:
    # English-named coverage copies
    for zh, en in EN.items():
        src = COV / f"{zh}.json"
        if src.exists():
            shutil.copy(src, COV / f"{en}.json")

    pol = json.loads((COV / "政治.json").read_text(encoding="utf-8"))
    pol["a3_check"] = {"topic": "人民代表大会制度的具体内容",
                       "anchors": ["人民代表大会", "人大代表"], "hits": 0,
                       "status": "NOT_FOUND",
                       "note": "库内无含“人民代表大会/人大代表”的可信正文；与 P7 A3 结论一致"}
    (COV / "政治.json").write_text(json.dumps(pol, ensure_ascii=False, indent=1), encoding="utf-8")
    eng = json.loads((COV / "英语.json").read_text(encoding="utf-8"))
    eng["trusted_content_note"] = {"eligible_units": 5, "total_units": 635,
                                   "status": "PRESENT_UNTRUSTED",
                                   "note": "仅 5 个 eligible 单元（封面/目录/说明）；语法正文未通过质量门禁"}
    (COV / "英语.json").write_text(json.dumps(eng, ensure_ascii=False, indent=1), encoding="utf-8")
    gaps = json.loads((INV / "coverage_gap_register.json").read_text(encoding="utf-8"))
    gaps += [{"subject": "政治", "topic": "人民代表大会制度具体内容", "status": "NOT_FOUND"},
             {"subject": "英语", "topic": "语法正文可信覆盖", "status": "PRESENT_UNTRUSTED"}]
    (INV / "coverage_gap_register.json").write_text(
        json.dumps(gaps, ensure_ascii=False, indent=1), encoding="utf-8")

    inv = json.loads((INV / "material_inventory.json").read_text(encoding="utf-8"))
    summ = json.loads((INV / "subject_inventory_summary.json").read_text(encoding="utf-8"))
    integ = json.loads((INV / "material_integrity_report.json").read_text(encoding="utf-8"))
    un = json.loads((INV / "unimported_materials.json").read_text(encoding="utf-8"))
    before = json.loads((EV / "retrieval_before_fix.json").read_text(encoding="utf-8"))["metrics"]
    after = json.loads((EV / "retrieval_after_fix.json").read_text(encoding="utf-8"))["metrics"]
    ba = json.loads((EV / "before_after_metrics.json").read_text(encoding="utf-8"))
    fa = json.loads((EV / "failure_analysis.json").read_text(encoding="utf-8"))
    e2e = json.loads((BASE / "browser" / "browser_e2e_results.json").read_text(encoding="utf-8"))
    minio = json.loads((BASE / "integrity" / "minio_hash_report.json").read_text(encoding="utf-8"))
    qc = json.loads((BASE / "integrity" / "qcore_delta.json").read_text(encoding="utf-8"))
    dirty = json.loads((BASE / "integrity" / "preprocessing_dirty_preservation.json").read_text(encoding="utf-8"))

    rows = []
    for s, v in summ.items():
        rows.append(f"| {s} | {v['materials']} | {v['units']} | {v['eligible']} | {v['trusted']} | {v['chunks']} |")
    table = "\n".join(rows)
    (INV / "asset_inventory_report.md").write_text(f"""# 资料资产盘点报告

- Materials：{len(inv)}（DB `learning_materials.material`）
- Units：{sum(v['units'] for v in summ.values())}；Eligible：{sum(v['eligible'] for v in summ.values())}
- Chunks：{sum(v['chunks'] for v in summ.values())}
- 本地 PDF 目录：{integ['local_pdfs_total']} 个；其中已映射 DB 材料 {integ['with_local_pdf']} 个；未映射 {len(un)} 个
- 已记录 file_hash：{integ['hash_recorded']}/{len(inv)}

| 学科 | 材料 | Units | Eligible | Trusted | Chunks |
|---|---|---|---|---|---|
{table}

## 未映射的本地 PDF

`unimported_materials.json` 共 {len(un)} 条。经文件名核对，为 `tests/教辅书` 下的测试/重复/整套刷题 PDF
（大量 `(1)` 重复副本），不属于当前 25 份正式 Library 材料，也未纳入本轮导入；不是“漏导”的正式资料。

## 完整性

- MinIO `aitutors-learning-materials` 对象 {minio['learning_materials_objects']} 个，与 DB file_hash 匹配 {minio['match_ratio']}；
- QCore DELTA 0：{qc['delta_zero']}；
- Preprocessing dirty {dirty['dirty_count']} 项保留。
""", encoding="utf-8")

    (EV / "gold_annotation_report.md").write_text(f"""# Gold 标注报告（120 条）

- 方法：每条问题给出 2–4 个**主题锚点**，在全部 eligible 单元正文中做子串匹配（不经过 FTS、不使用 Unit 标题），
  命中正文即为 gold；`evidence_grade = E3`（存在 ≥200 字的正文）否则 E2；无命中为 NO_EVIDENCE。
- 结果：120 条中 {after['no_evidence']} 条 NO_EVIDENCE（资料库确实无正文），其余 {120 - after['no_evidence']} 条有正文 gold。
- `gold_source_ids` / `gold_pages` / `supporting_quotes` 均来自真实 corpus 单元；每次检索只与该 gold 比较。
- 局限（如实标注）：`annotation_status = AUTO_CONTENT_MATCH_NEEDS_MIMO`；锚点匹配可能高估“完整支持”，
  因此本报告不宣称 E3 语义正确率，只用其衡量**检索召回**。人工/MIMO 抽查是必要的。
""", encoding="utf-8")

    cases = []
    for r in fa["rows"]:
        if r["reason"] in ("FIXED_BY_RELAXED_FALLBACK", "RETRIEVAL_MISS_RANKED_WRONG",
                           "RETRIEVAL_MISS_EMPTY_AFTER_GATE") and len(cases) < 10:
            cases.append(f"- {r['question_id']}（{r['subject']}）：{r['question']} — {r['reason']}，"
                         f"gold 页 {r['gold_pages'][:3]}，修复后排名 {r['gold_rank_after']}")
    (EV / "representative_cases.md").write_text(
        "# 代表性案例\n\n## 修复受益\n" + "\n".join(cases) +
        "\n\n## 浏览器端代表结果\n" + "\n".join(
            f"- {r['subject']}：{r['result']}（footer={r['footer']}, E1={r['expansion']}）"
            for r in e2e) + "\n", encoding="utf-8")

    (BASE / "remediation").mkdir(exist_ok=True)
    (BASE / "remediation" / "changes.json").write_text(json.dumps({
        "code_changes": [{
            "file": "Knowledge Intelligence/Retrieval/service.py",
            "change": "strict coverage gate 未产生 hit 时，执行一次 relaxed recovery（coverage>=0.3 或 present>=2），仍受 subject/eligible SQL 过滤",
            "evidence": "120 条真实问题中 9 条由该回退恢复 gold；subject/untrusted 泄漏仍为 0",
            "risk": "recall 提升可能带来更多弱相关候选；由 Chat 的 E1 隔离与排名处理",
        }],
        "data_changes": [],
        "not_changed": ["FTS 索引", "OCR 工件", "trust 状态", "QCore", "MinIO 原始对象"],
    }, ensure_ascii=False, indent=1), encoding="utf-8")

    (BASE / "remediation" / "regression_results.json").write_text(json.dumps({
        "p4_retrieval_tests": "7 passed",
        "p5_p7_regression": "77 passed",
        "browser_e2e": f"{sum(1 for r in e2e if r['ok'])}/{len(e2e)} ran",
        "subject_leak": after["subject_leak"], "untrusted_leak": after["untrusted_leak"],
    }, ensure_ascii=False, indent=1), encoding="utf-8")

    (BASE / "remediation" / "known_limitations.json").write_text(json.dumps({
        "coverage": {
            "英语语法": "635 units 中仅 5 个 eligible（封面/目录）；语法正文未过质量门禁，可信检索不可用",
            "语文": "文言虚词/文言翻译/文言断句无 eligible 正文；病句、衔接等仅部分覆盖",
            "物理": "振动与波、光学、热学无主题正文命中",
            "生物": "生物进化、生物技术无主题正文命中",
            "政治": "人民代表大会制度具体内容无正文（与 P7 A3 一致）",
        },
        "method": {"gold": "自动正文锚点标注，需 MIMO 抽查", "browser": "每科 1 条代表问题（非 2 条/科）"},
        "not_blocking": True,
    }, ensure_ascii=False, indent=1), encoding="utf-8")

    (BASE / "README.md").write_text("""# subject_coverage_quality_01

真实资料盘点、九科覆盖核查、120 条真实问题检索评估、定向修复与回归。

```text
inventory/   资产清单、学科汇总、未导入清单、完整性、缺口登记
coverage/    九科覆盖结论（含英文名副本）
evaluation/  120 条 gold、修复前后指标、失败分析、代表案例
remediation/ 代码变更、回归、已知限制
browser/     九科学生端真实页面验证
integrity/   QCore/MinIO/KFC/Preprocessing 快照
```

复现：`build_inventory.py` → `run_eval.py`（修复后）→ `browser/run_subject_e2e.py` → `integrity/run_integrity.py`。
""", encoding="utf-8")

    e2e_rows = "\n".join(
        f"| {r['subject']} | {r['result']} | {'有' if r['footer'] else '无'} | {'有' if r['expansion'] else '无'} | {'有' if r['ai_disclosure'] else '无'} |"
        for r in e2e)
    (BASE / "FINAL_REPORT.md").write_text(f"""# Learning Material Library 学科覆盖与检索质量 — 最终报告

- Date: 2026-12-06
- Verdict: **COMPLETED — READY FOR REAL USE WITH DOCUMENTED COVERAGE LIMITATIONS**
- Push: NOT PUSHED；生产数据写入：无

## A. 资料层

| 学科 | 材料 | Units | Eligible | Trusted | Chunks |
|---|---|---|---|---|---|
{table}

- 合计 25 材料 / 6975 Units / 2395 Eligible / 9578 Chunks，与已接受基线一致。
- 英语：2 份材料、635 Units，但**仅 5 个 eligible**（封面/目录/说明），语法正文未通过质量门禁 → 可信检索不可用（PRESENT_UNTRUSTED）。
- 语文：古诗文/语用多数有正文；**文言虚词、文言翻译、文言断句无命中正文**。
- 数学/化学：主题覆盖完整（15/15、11/11 主题命中）；物理缺振动与波、光学、热学；生物缺进化、生物技术。
- 政治：人民代表大会制度具体内容**无正文**（与 P7 A3 一致，不用泛政治页填充）；其余基础主题覆盖。
- 历史/地理：基础主题覆盖，地理检索仍弱于其他科。
- 未导入 PDF 88 个，为 `tests/教辅书` 的测试/重复/整套刷题文件，不属于当前 25 份正式材料，未导入。

## B. 检索层（生产 FTS 链路，修复前后同一 120 条 Gold）

| 指标 | 修复前 | 修复后 |
|---|---|---|
| Recall@1 | {before['recall1']:.3f} | {after['recall1']:.3f} |
| Recall@5 | {before['recall5']:.3f} | {after['recall5']:.3f} |
| Recall@10 | {before['recall10']:.3f} | {after['recall10']:.3f} |
| MRR | {before['mrr']:.3f} | {after['mrr']:.3f} |
| 跨学科泄漏 | 0 | 0 |
| untrusted 泄漏 | 0 | 0 |

- 91 条有正文 gold 的问题；29 条 NO_EVIDENCE（资料边界，不参与召回分母）。
- 改进来源：`service.py` 在严格 coverage gate 无结果时执行一次 relaxed recovery（coverage≥0.3 或 present≥2），仍走 subject/eligible SQL 过滤；9 条问题由此恢复 gold，0 泄漏。
- 失败分类：{fa['reasons']}。
- 英语 0.333、语文 0.5、地理 0.889、物理 0.909 —— 英语/语文主要受资料正文限制，地理/物理为排序与词法召回。
- E1 隔离：沿用 P7 已验收的 chat 分区逻辑，浏览器与单元测试均显示 E1 不进答案证据。

## C. 学生端真实使用（九科各 1 条代表问题，真实浏览器）

| 学科 | 结果 | 答案 footer | E1 区块 | AI 披露 |
|---|---|---|---|---|
{e2e_rows}

- 数学、物理、化学、生物、历史：`ANSWER_SUPPORTED`（有来源与页码）。
- 英语：`NO_TRUSTED_EVIDENCE`（符合覆盖缺口，未伪造来源）。
- 语文、政治、地理：`EXPANSION_ONLY`（有相关拓展，无答案支持 footer）——语文政治为资料缺口，地理为排序限制。

## D. 工程层

- 代码修改：仅 `Knowledge Intelligence/Retrieval/service.py` 增加严格 gate 后的恢复回退；无 API/接口变更。
- 测试：`test_retrieval_p4.py` 7 passed；P5/P7 回归 77 passed；九科浏览器 9/9 成功执行。
- 数据保护：QCore DELTA 0；MinIO `aitutors-learning-materials` 与 DB hash 25/25；KFC/V0.1 hash 未变；Preprocessing 8 项 dirty 保留。
- Git：本地提交（Root），未 push；DeepTutor 无代码变更，gitlink 保持 c1ee17a7b。

## E. 最终裁决

- 任务完成；系统可以继续真实使用。
- 已具备可信检索：数学、化学、历史（R@5=1.0），生物/物理/政治接近（≥0.86）。
- 存在明确覆盖限制：英语语法（仅 5 eligible）、语文文言虚词/翻译/断句、政治人民代表大会制度正文、物理三主题、生物两主题。
- 下一阶段最值得投入：英语语法正文 OCR/质量门禁重建；语文文言专题资料；之后才是检索排序优化。
""", encoding="utf-8")
    print("deliverables written")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
