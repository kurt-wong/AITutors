# AITUTORS-GRADE10-MATH-CHINESE-CHEMISTRY-QUESTION-RECOVERY-01 — 交付状态

- 日期：2026-12-08
- 状态：**隔离库恢复已完成；生产重导未执行，等待 Owner 授权**
- 范围：数学 45,325 / 语文 18,668 / 化学 39,415，合计 **103,408** 题
- 约束执行：未写生产库、未 commit/push、未重启服务、未弹窗；原始 PDF/DOCX 未修改

---

## 1. 已完成（Part 1：已确认缺陷）

| 项 | 结果 | 证据 |
|---|---|---|
| `extract.visible_text` 把 `<b<0`/`<Cl` 当 HTML 标签（P0 丢字） | 已修：标签名后必须空白/`/`/`>`；回归测试通过 | `Question Core/strict_adapter/extract.py`；`tests/strict_adapter/test_visible_text_math.py` |
| 多区间 `explanation_lines` 半支持导致 `TypeError` | 已回退扩展；`map_unit` 入口新增单区间契约校验，多区间 `ManifestContractError` | `mapper.py`；`test_manifest_line_range_contract.py` |
| Content Audit 与抽取层页脚剔除口径不一致（99 假失败） | `_traceable` 按同一 `_FOOTER_RE` 剔页脚再比对 | `content_audit.py`；`test_content_audit_footer_trace.py` |
| 回归测试 | **17 passed**（4 个测试文件） | pytest 运行记录 |

## 2. 已完成（Part 2：103,408 逐题审计）

- 逐题清单：`recon/three_subject_unit_audit_v2.jsonl`（103,408 行；原始文件→Manifest→Mapper→Audit→Admission→Revision→Published→DB 状态）。
- 权威校验：审计 join 的已发布 distinct 数与 SQL 完全一致（数学 7,008 / 语文 7,260 / 化学 21,941）。
- 未发布主因：官方包覆盖，不是契约/Admission。正式链真实失败仅 355 unit。
- 已发布集 L2：36,209 题 / 302,491 文本块；无正文静默丢字；发现页脚污染 433 块（首批通道）、图片答案 7 条。
- 已发布选择题 **29,799 道无 OptionItem**（选项为图片）——结构/可作答性缺口，需 Owner 决策。精确清单：`recon/published_image_option_questions.jsonl`（29,799 行，含 question_id/revision_id/subject/exam/printed_number）。
- 已发布正文页脚污染：`recon/published_footer_blocks.jsonl`（736 块，全部 g10，含 question_id/revision_id/subject/exam/行号/text）。

## 3. 已完成（Part 3：正式链路恢复，隔离库）

统一正式链路：正式 Manifest → `generic_executor` → mapper → Content Audit → Admission → Candidate/Revision/Instance/State；**未使用** `exam-import-manifest/1`。

| 能力 | 说明 |
|---|---|
| DOCX / 文本型 PDF 正式包生成 | `source.md` + `source.pdf` + 正式 schema（`options` 逐项、`identity_version`、哈希绑定） |
| 非选择题转换 | fill_blank/short_answer/essay → `fill_in`/`short_answer`/`essay` |
| 答案绑定 | 解析标记前首部；单/多 `故答案为：`；短且无解答关键词；多槽逐槽非空；fail-closed |
| 选项恢复 | stem 内有序 A–D + 同 extractor 校验非空，生成正式 `options[]` |
| 保真防护 | 拒绝含解析标记的 manifest answer；拒绝空题干/反向区间；拒绝不可解析选项 |

隔离库 `qcore_g10_pilot_01` 当前：**22,718 published / 2 NOT_READY / 168 unpublished / 4,645 withdrawn**（与最新 admitted 集合精确一致）。

恢复批 L2：22,718 题 / 56,056 块；`block_fail 1`、`answer_fail 25（0.11%）`、图片答案 1。

Student API 验证（pilot，`build_student_detail`）：22,718 published 中抽样 **60/60** 返回正常（subject/题干/答案/解析可见）；题型分布 short_answer 13,065 / fill_blank 7,152 / single_choice 1,819（**全部有 OptionItem**）/ essay 682；选择题 0 选项 = **0**。

## 3.1 生产前置核查（只读）

- 22,718 个恢复 unit 对生产库 `idempotency_key` 冲突 = **0**；Instance 冲突（paper+题号+question_numbers，含/不含 section）= **0**。
- 证据：`recon/production_conflicts.json`。
- 生产重导步骤、备份、dry-run、发布、校验、回滚已写入 `AITUTORS-GRADE10-MATH-CHINESE-CHEMISTRY-QUESTION-RECOVERY-01-PRODUCTION-PLAN.md`，等待 Owner 授权。

## 4. 恢复覆盖（103,408 口径）

| 科目 | 总数 | 生产已发布 | 正式链恢复 | 仍 pending |
|---|---:|---:|---:|---:|
| 数学 | 45,325 | 7,020 | 15,997 | 22,308 |
| 语文 | 18,668 | 7,271 | 2,566 | 8,831 |
| 化学 | 39,415 | 21,947 | 4,216 | 13,252 |
| **合计** | **103,408** | **36,238** | **22,779** | **44,391** |

**59,017 / 103,408（57.1%）** 已处于“生产已发布或正式链恢复”。

仍 pending 主因：非选择题未绑定答案 17,555、无 gated 非选择题 8,001、纯 PDF 7,982、无 gated 选择题 4,608、选项失败 3,998、DOCX 无 PDF 1,619、DOC 361、incomplete 155、OCR 110、C 2。

## 5. 关键发现

1. **答案源缺失是硬上限**：无 answer_lines 的 pending 非选择题中 4,081 道所在卷完全没有答案区（只能配对教师版）；2,491 道有答案区但未绑定，其中约 750 道可按题号唯一定位。
2. **图片选项**：12,178 道 pending “非选择题”实为选择题，选项为图片；与已发布 29,799 同源，需要契约表达。
3. **DOCX 无配对 PDF 1,619**：Word COM 在 sandbox 下失败（内存/磁盘空间不足），未绕过。
4. **扫描 PDF**：仍需正式 OCR（PaddleOCR-VL）。实测本会话到 `paddleocr.aistudio-app.com` 的 TLS 直连与经本机代理（127.0.0.1:56162）均失败（`SSL: UNEXPECTED_EOF_WHILE_READING`），`example.com` 也无法访问；OCR 通道在当前 agent 环境**网络不可达**，需 Owner 提供可用网络/代理或在他处运行 OCR。

## 6. 待 Owner 决策

1. 生产重导与已发布集修正授权（范围、目标、回滚方案）。
2. 图片选项表达（新增契约字段 vs 只读图片呈现）。
3. “同内容、仅声明/完整性修正”的 Revision 追加通道。
4. DOCX 无 PDF 的转换方案（提权运行 Word COM / 指定其他转换器）。
5. 扫描 PDF OCR 批量授权与预算。

## 7. 证据索引

- 审计：`Question Core/runs/grade10_exam_import_01/recon/`
  - `three_subject_unit_audit_v2.jsonl`、`..._summary.json`、`three_subject_reason_breakdown.json`
  - `published_fidelity_3subjects.json`、`recovered_fidelity.json`
  - `recovery_coverage.json`、`pending_reason_detail.json`、`nonchoice_feasibility.json`、`no_answer_split.json`、`empty_answer_shapes.json`
- 正式运行：`arch_nc_probe/out_multi2_full/run_summary.json`（dry-run）、`out_persist_multi2/`、`arch_d_batch/out_full5/`、`arch_d_persist/out_all/`
- 工具：`runs/grade10_exam_import_01/tools/build_nonchoice_official_probe.py`、`publish_nc_pilot.py`、`sync_pilot_exact.py`、`audit_recovered_fidelity.py`、`compute_recovery_coverage.py`
- 报告：`docs/architecture/AITUTORS-GRADE10-MATH-CHINESE-CHEMISTRY-QUESTION-RECOVERY-01-PART2-AUDIT.md`、`...-PART3-PROGRESS.md`
- 检测点：`.agents/memory/checkpoints/2026-12-08-grade10-recovery.md`
