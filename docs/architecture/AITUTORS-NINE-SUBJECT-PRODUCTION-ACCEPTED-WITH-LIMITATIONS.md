# AITUTORS NINE-SUBJECT PRODUCTION — ACCEPTED WITH DOCUMENTED LIMITATIONS

- 日期：2026-12-09
- 状态：**ACCEPTED WITH DOCUMENTED LIMITATIONS**
- 基线：Root `ceff50627`（阶段 A）+ 阶段 B 本轮修复

## 1. 最终 Unit 四态

> 固定基线（不得再变）：Unit 231,336 = 118,831 / 112,020 / 485 / 0；QCore 228,506 / 246,164 / 228,492 / 14；42 候选 pending，`SOURCE_DEFECT_CONFIRMED` 保持 0；阶段 A HEAD `ceff50627` 不回改。

| 结论 | 数量 | 占 231,336 |
|---|---:|---:|
| PRODUCED | 118,831 | 51.37% |
| DUPLICATE_OR_ALREADY_RESOLVED | 112,020 | 48.42% |
| SYSTEM_REMEDIATION_REQUIRED | 485 | 0.21% |
| SOURCE_DEFECT_CONFIRMED | 0 | 0% |
| **合计** | **231,336** | 100% |

> 四态是生产处理状态，不是题目质量评分；0.21% 不代表学生实际使用错误率。

## 2. QCore

- Questions：228,506
- Revisions：246,164
- Published：228,492
- Unpublished：14
- 历史 CONTRACT_REPAIR_REQUIRED：1,178（Question 级另册）

## 3. 剩余 485 的归档口径

| 类别 | Units | 处理 |
|---|---:|---|
| DOCX_CONTENT_GATE | 446 | 暂缓；其中 401 为 `DOCX_TABLE_QUESTION_ASSOCIATION_LIMITATION`，42 为源缺陷候选，3 为多行 |
| CONTENT_LIMITATION | 28 | 低频排版/公式/图片，暂缓 |
| DOC_CONVERSION_UNAVAILABLE | 10 | 低频 DOC 兼容性，暂缓 |
| NEW_QUESTION | 1 | 单题保留 |

- 401 个表格→题号关联失败归为已知能力限制，不新增平行解析链。
  - 主分类仍为 `SYSTEM_REMEDIATION_REQUIRED`，**不新增第五态**；
  - 附加标签：`DOCX_TABLE_QUESTION_ASSOCIATION_LIMITATION`；
  - 再开条件（写死）：真实使用中 **≥3 个不同源文件且覆盖 ≥2 个学科**出现同类失败，或 Owner 点名具体教辅批次；否则不重开。
- 42 个源缺陷候选：`source_defect_candidates.csv`，MIMO 有限抽样后逐个裁决；未确认前维持 `SOURCE_DEFECT_CONFIRMED=0`。
  - 抽样 10 条结果：4 条 `CONFIRM_RECOMMENDED`、6 条 `KEEP_SYSTEM`、0 `KEEP_PENDING`；
  - 4 条仍待 MIMO 复核，未改四态；其余 32 条 pending。
- 10 个 DOC、28 个 CONTENT、1 个 NEW 保留证据，等待真实使用中的共性需求再处理。

## 4. 阶段 B 事件

- 1,129 个既有 Question 在 DOCX artifact 批次中一度变为 unpublished；
- 已用其此前 published Revision 内容逐个 restore 并 publish；当前均恢复 published，原内容不变；
- 历史保留 1,129 artifact Revision + 1,129 restore Revision；审计证据在 `recon/docx_artifact_restore.jsonl`。

## 5. 不再继续的目标

- 不以 100% 历史生产闭合为目标；
- 不再为 485 个低频 Unit 扩展专用解析器或引入新转换依赖；
- 后续仅修复通用性、主链路或真实使用阻断问题。

## 6. 验证

- 测试：411 passed / 61 skipped / 12 environment errors（tmp_path ACL，0 assertion failure）。
- 所有新题均经正式 Manifest → Mapper → Content Audit → Admission → QCore → Publish。
- 原始文件只读；未重跑已验收批次；未放低门禁。
