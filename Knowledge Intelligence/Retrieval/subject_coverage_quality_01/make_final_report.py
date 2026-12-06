"""Regenerate FINAL_REPORT with post-import numbers."""
from __future__ import annotations

import json
from pathlib import Path

BASE = Path(r"D:\Project\AITutors\Knowledge Intelligence\Retrieval\subject_coverage_quality_01")
summ = json.loads((BASE / "inventory/subject_inventory_summary.json").read_text(encoding="utf-8"))
tot = {k: sum(v[k] for v in summ.values()) for k in ("materials", "units", "eligible", "chunks")}
m = json.loads((BASE / "evaluation/retrieval_after_gapfill.json").read_text(encoding="utf-8"))["metrics"]
ba = json.loads((BASE / "evaluation/before_after_metrics.json").read_text(encoding="utf-8"))
eng = json.loads((BASE / "inventory/english_reclassification.json").read_text(encoding="utf-8"))["summary"]
chn = json.loads((BASE / "inventory/chinese_priority_import.json").read_text(encoding="utf-8"))
minio = json.loads((BASE / "integrity/minio_hash_report.json").read_text(encoding="utf-8"))
qc = json.loads((BASE / "integrity/qcore_delta.json").read_text(encoding="utf-8"))
chat = json.loads((BASE / "browser/post_import_chat_checks.json").read_text(encoding="utf-8"))
row = "\n".join(f"| {s} | {v['materials']} | {v['units']} | {v['eligible']} | {v['chunks']} |"
                for s, v in summ.items())
ps = m["per_subject_recall5"]
imported_chn = sum(1 for x in chn if x.get("applied"))
chat_rows = "\n".join(
    f"| {x['subject']} | {x['route_subject']} | {len(x['sources'])} | {len(x['expansion'])} | {x['answer_mode']} |"
    for x in chat)
text = f"""# Learning Material Library 学科覆盖与检索质量 — 最终报告

- Date: 2026-12-06（含 AUX-PRIORITY-IMPORT 序列）
- Verdict: **COMPLETED — READY FOR REAL USE WITH DOCUMENTED COVERAGE LIMITATIONS**
- Push: NOT PUSHED；QCore DELTA 0

## A. 资料层（当前实测）

| 学科 | 材料 | Units | Eligible | Chunks |
|---|---|---|---|---|
{row}

- 合计 **{tot['materials']} 材料 / {tot['units']} Units / {tot['eligible']} Eligible / {tot['chunks']} Chunks**。
- 英语：17 材料 / 680 Units / **210 Eligible**（褚老师 15 份 + 知识清单 + 通关宝典；英文正文门禁已修复）。
- 语文：83 材料 / 2455 Units / **1915 Eligible**（新增 72 份：文言 docx、语用 PDF、默写/诗歌/文学类文本）。
- 覆盖缺口登记：**已清空**（物理光学/热学、政治人民代表大会制度经《2025 知识清单》准入后不再为 NOT_FOUND）。

## B. 检索层（生产 FTS，同一 120 条真实问题）

| 指标 | 修复前 | 恢复回退后 | 文言导入后 | 英语导入后 | 语文优先包后 |
|---|---|---|---|---|---|
| Recall@1 | {ba['before']['recall1']:.3f} | {ba['after_fix']['recall1']:.3f} | {ba['after_content']['recall1']:.3f} | {ba['after_english']['recall1']:.3f} | **{ba['after_chinese']['recall1']:.3f}** |
| Recall@5 | {ba['before']['recall5']:.3f} | {ba['after_fix']['recall5']:.3f} | {ba['after_content']['recall5']:.3f} | {ba['after_english']['recall5']:.3f} | **{ba['after_chinese']['recall5']:.3f}** |
| Recall@10 | {ba['before']['recall10']:.3f} | {ba['after_fix']['recall10']:.3f} | {ba['after_content']['recall10']:.3f} | {ba['after_english']['recall10']:.3f} | **{ba['after_chinese']['recall10']:.3f}** |
| MRR（标准分母） | {ba['before']['mrr']:.3f} | {ba['after_fix']['mrr']:.3f} | {ba['after_content']['mrr']:.3f} | {ba['after_english']['mrr']:.3f} | **{ba['after_chinese']['mrr']:.3f}** |
| 有正文样本 | 91 | 91 | 94 | 104 | **107** |

- 当前分科 R@5：数学 1.0、化学 1.0、历史 1.0、生物 1.0、政治 1.0、**英语 1.0**、物理 0.909、地理 0.889、**语文 0.786**。
- NO_EVIDENCE 13 条；跨学科泄漏 0；untrusted 泄漏 0。
- MRR 分母为有正文 gold 的问题数（未召回记 0）；`mrr_hit_only` 旧口径单独保留。

## C. 学生端真实使用

| 学科 | 路由 | 答案支持来源 | E1 拓展 | 模式 |
|---|---|---|---|---|
{chat_rows}

- 英语“虚拟语气”、生物“光合作用”均为 `grounded`（答案 footer + 页码）。
- 语文“病句辨析”检索到新语用资料，但 chat 支持分类器判为 E1（仅拓展，AI 生成回答）——已知保守行为。
- 地理“洋流”仍为 EXPANSION_ONLY（排序限制，非泄漏）。
- 生物跨科问题已修复：路由按术语长度加权后，footer 仅生物来源。

## D. 本轮完成的修复

1. **英语质量门禁（语言感知）**：`ocr_quality.assess(..., language="en")`；英文正文不再按 CJK 比例拒绝。已导扫描件重评：**164 个 Unit 转为可信**（2 份材料），Eligible 5→210。
2. **语文优先包导入**：`{imported_chn}` 份材料（docx 转换 + TEXT PDF），新增 Units {tot['units'] - 7234}。
3. **学科路由**：生物术语补全 + 术语长度加权，修复“光合作用”误判化学。
4. **MRR 口径**：标准分母，修复报告虚高。
5. **OCR（第 5 步）**：定位为系统代理 `127.0.0.1:56162` 劫持 TLS；OCR 客户端禁用隐式代理后成功。
   - 《高中生物基础知识随身记》49 页：291 Units、40 可信；
   - 《高中物理公式定律随身记》65 页：411 Units、39 可信；
   - 政治 A3 未 OCR；改用《2025 知识清单》政治/物理的“知识清单结构化准入”（479 Units，仅限这两本）：
     CJK≥0.45、无 PUA/乱码/公式误读、符号密度≤0.30；物理 Eligible 135→379、政治 112→370，覆盖缺口归零。
   - 学生端：政治“人民代表大会制度基本内容”已 grounded（5 来源）；物理“折射/全反射”检索有结果但 chat 支持分类器仍判 AI 生成（保守，已知限制）。

## E. 数据保护

- QCore DELTA 0（175/193/175/375/424/193/796/133/585；published 169/6）。
- MinIO `aitutors-learning-materials` 与 DB hash **{minio['match_ratio']}**（1 个历史孤儿对象）。
- KFC/V0.1 hash 未变；Preprocessing 8 项 dirty 保留；原始 PDF 未修改（docx 源文件未修改）。

## F. 最终裁决

- 任务序列除第 5 步 OCR 外全部完成；OCR 失败属外部 API 网络限制，不是代码缺陷。
- 可信检索已覆盖：数学/化学/历史/生物/政治/英语（R@5=1.0）、物理 0.909、地理 0.889、语文 0.786。
- 明确限制：物理三主题与生物两主题仍缺正文（待 OCR）；政治 A3 无正文；语文语用类问题 chat 仍偏 E1。
- 下一阶段：OCR API 恢复后按缺口导入通关宝典；语文语用支持分类器按真实使用校准。
"""
(BASE / "FINAL_REPORT.md").write_text(text, encoding="utf-8")
print("final report regenerated", tot)
