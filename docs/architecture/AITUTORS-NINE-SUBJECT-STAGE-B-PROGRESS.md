# STAGE B PROGRESS — 1,639 → 485

- 日期：2026-12-08
- 状态：**COMPLETE WITH DOCUMENTED LIMITS**（剩余 485 SYSTEM；42 源缺陷候选待 MIMO）
- 基线：Root `ceff50627`
- 本阶段未 commit/push；阶段 A 历史未改。

## 1. 已完成批次

| 批次 | 结果 |
|---|---|
| RETRYABLE NUL 修复 | 6 题发布（2 个 rollback 包重试，0 rollback） |
| PDF 残余选项 | 10 题发布 |
| DOCX artifact → DOCX-only | 130 新题发布（66 exam / 1,707 units） |

### DOCX artifact 批次说明

- 直接用 artifact manifest + `source.md` 走 DOCX-only，绕过“DOCX 与 PDF 文本层截断”误门。
- 该批 1,707 units 中：
  - **130 committed_new**（新题）；
  - **1,129 revision_added** 命中既有 Question；
  - 447 map_failed。
- **事件**：revision_added 使 1,129 个既有 Question 的当前状态被改为 unpublished。
- **已恢复**：逐个复制其此前 published Revision 内容，新建 restore Revision 并 publish；当前 1,129 个 Question 均恢复 published，原内容不变。
- 代价：新增 1,129 条 artifact Revision + 1,129 条 restore Revision（历史保留，未删除）。
- 该批仅将 `run_summary_new_only.json`（130）纳入 closure；revision_added 不计 PRODUCED。

## 2. 当前基线

| 指标 | 值 |
|---|---:|
| Questions | 228,506 |
| Revisions | 246,164 |
| Published | 228,492 |
| Unpublished | 14 |
| PRODUCED | 118,831 |
| DUPLICATE_OR_ALREADY_RESOLVED | 112,020 |
| SYSTEM_REMEDIATION_REQUIRED | **485** |
| SOURCE_DEFECT_CONFIRMED | 0 |
| 四态合计 | 231,336 |

剩余七类：

| Category | Units |
|---|---:|
| DOCX_CONTENT_GATE | 446 |
| NOT_PRODUCED | 0 |
| DOC_CONVERSION_UNAVAILABLE | 10 |
| CONTENT_LIMITATION | 28 |
| OCR_GATE_OR_LEGACY_LABEL | 0 |
| NEW_QUESTION | 1 |
| **Total** | **485** |

## 2.1 DOC artifact 批次

- 15 exam / 79 units，DOC-only from artifact；2 committed/published，77 保留 SYSTEM（内容/选项门）。

## 2.2 DOCX remaining artifact 批次

- 501 exam / 1,369 个剩余 DOCX Unit，直接使用 artifact manifest + source.md，无 PDF；
- mapped 170 / admitted 134 / **committed_new 133**，1 revision_added（既有 unpublished 题，未发布）；
- **+133 published**；1,199 map_failed 保留 SYSTEM。

## 2.3 DOCX filtered-answer 批次

- 469 exam / 1,236 units；过滤空答案后 mapped 238 / admitted 184；
- **committed_new 183** + 1 duplicate（既有 unpublished 转为 published）；
- 998 map_failed 保留 SYSTEM；
- 当前 Unpublished 15 → 14。

## 2.4 DOCX table-text options 批次

- 104 exam / 302 units，DOCX 表格内 A-D 文本选项提取为追加选项行；
- mapped 302 / admitted 293 / **committed_new 293**；0 revision、0 rollback；
- **+293 published**；剩余 9 map_failed。

## 2.5 DOC OCR-gate 批次

- 15 个 DOC OCR-gate Unit，DOC-only from artifact；
- 92 units_in → mapped 15 → admitted 15 → **committed_new 15**；
- **+15 published**；77 map_failed 保留 DOC_CONVERSION。

## 2.6 DOC filtered-answer 批次

- 14 exam / 77 units；过滤空答案后 DOC-only；
- mapped 65 / admitted 65 / **committed_new 65**；
- **+65 published**；12 map_failed 保留 DOC_CONVERSION。

## 2.7 DOCX 文本选项合成批次

- 113 exam / 120 units；从 source.md 抽取 A–D 文本并合成干净选项行；
- mapped 116 / admitted 87 / **committed_new 87**；0 revision、0 rollback；4 map_failed；
- **+87 published**。

## 2.8 DOC 文本选项合成

- 剩余 DOC 12 中 2 个通过文本选项合成并发布；10 个 map_failed 保留。

## 2.9 PDF 文本选项合成

- 剩余 PDF 选项 29 中 1 个通过 text synth + PDF gate 发布；28 保留。

## 2.10 DOCX 段落内联图片选项批次

- 175 exam / 228 units；按 run 顺序解析段落文本 + DrawingML/VML 内联图片；
- mapped 226 / admitted 225 / **committed_new 225**；0 revision、0 rollback；2 map_failed；
- **+225 published**。

## 3. 测试

`411 passed / 61 skipped / 12 environment errors`（tmp_path ACL，0 assertion failure）。

## 3.1 DOCX 内容门证据（446）

`docx_content_gate_evidence.csv`：

| 根因 | Units |
|---|---:|
| NO_TABLE_OR_QNUM_MISMATCH | 401 |
| IMAGE_COUNT_LESS_THAN_LABELS | 42 |
| MULTILINE_OR_OTHER | 3 |

- 42 个 Unit 的表格标签多于图片（如 Q7：A–D 标签、D 单元格为空），不能补造。
- 401 个 Unit 未在题号位置找到选项表格，需改进表格→题目关联。
- 3 个为其他多行结构。
- 以上均未标 `SOURCE_DEFECT_CONFIRMED`；需五条件证据 + MIMO 抽样。

## 4. 下一批

- DOCX_CONTENT_GATE 1,304：表格/图片-题目关联、OptionItem 子行范围。
- NOT_PRODUCED 64、DOC 79、CONTENT_LIMITATION 29、OCR 15、NEW 2。
- 阶段 B 收口时需披露 1,129 个既有 Question 的 revision/restore 历史。
