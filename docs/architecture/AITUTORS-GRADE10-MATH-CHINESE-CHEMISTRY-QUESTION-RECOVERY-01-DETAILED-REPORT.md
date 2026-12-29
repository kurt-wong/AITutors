# AITUTORS-GRADE10-MATH-CHINESE-CHEMISTRY-QUESTION-RECOVERY-01 — 详细报告

- 报告日期：2026-12-08（数据复核时间 2026-12-08 08:02 Asia/Shanghai）
- 执行方：DSH
- 范围：数学 45,325 / 语文 18,668 / 化学 39,415，合计 **103,408** 题
- 状态：**隔离库恢复完成；生产重导未执行，等待 Owner 授权**
- 硬约束执行情况：生产库 0 写入；未 commit/push；未重启服务；未弹窗；原始 PDF/DOCX 未修改

---

## 1. 任务目标

按 Owner 任务书分三部分：

1. **修复已确认缺陷**：`extract.visible_text` 的 P0 丢字；多区间 `explanation_lines` 的契约收口。
2. **103,408 题逐题审计**：原始文件 → 正式 Manifest → Mapper → Content Audit → Candidate → Admission → Revision → Published → Student API，逐题定位失败环节并归因，不以数量统计代替状态核对。
3. **沿正式生产链路批量恢复**：使用既有 Manifest/Mapper/Admission/发布状态机，保留证据；生产重导需 Owner 授权。

## 2. 结论摘要

| 项目 | 结果 |
|---|---|
| 已确认缺陷 | 4 类已修复（P0 丢字、多区间契约、页脚溯源、答案声明值格式），17 个回归测试通过 |
| 逐题审计 | 103,408 行逐题清单完成；审计发布数与 SQL 权威值完全一致 |
| 恢复覆盖 | 生产已发布 36,238 + 隔离库恢复 22,779 unit 行 = **59,017 / 103,408（57.1%）** |
| 隔离库恢复 | `qcore_g10_pilot_01`：**22,718 published**，L2 answer_fail 25/56,056（0.11%），Student API 60/60 |
| 生产前置 | 与生产身份冲突 **0**；受控发布/回滚工具 dry-run 通过 |
| 生产库 | **零改动**（109,646 题 / 109,155 已发布 / 491 未发布与基线一致） |
| 阻塞 | 生产授权 + 4 项 Owner 决策（图片选项、Revision 追加、DOCX→PDF、OCR 网络） |

---

## 3. 工作包一：已确认缺陷修复

### 3.1 `extract.visible_text` P0 丢字

**根因**：`_VISIBLE_TAG_RE` 允许“单字母标签名 + 任意字符到 `>`”，把数学/化学比较符当 HTML 标签整段剥掉：

| 原文 | 旧结果 |
|---|---|
| `原子半径：Cl<S，得电子能力：Cl>S` | `原子半径：ClS` |
| `a<b<0，a2>ab>b2` | `aab>b2` |

**修复**：标签名后必须是空白/`/`/`>`（`(?=[\s/>])`）；`<div>`/`<b>`/`<br>`/`<sub>` 等真标签照旧处理。
**影响面**：仅影响 `strict_adapter` 正式链；`exam_import` 基于 python-docx 文本，不剥 HTML 标签，首批已发布内容不受该缺陷影响。
**验证**：化学 Q38、数学 Q3 用原始单区间 Manifest dry-run，修复后均 `admitted`。

### 3.2 多区间 `explanation_lines` 契约收口

- 多区间不是正式契约（`tuple[int,int] | None`）；临时扩展只在 4 个消费点生效，`mapper.py:4408` 会 `TypeError`，`PreprocessingUnitRef` 只取首区间。
- 处理：回退多区间扩展；`map_unit` 入口新增 `validate_unit_line_ranges`，多区间/非二元组/反向区间一律 `ManifestContractError`（map_failed，不进入发布）。
- 验证：多区间 Manifest dry-run 得到明确错误；原始单区间 Manifest 正常 admitted。

### 3.3 Content Audit 页脚溯源

- Mapper 按 AF2-E 剔除页脚装饰行，但 `_traceable` 仍用含页脚的源行比对，导致“页脚夹在正文中间”的 block 被误判 `traceable=false`。
- 非选择题探测中 116 个 admit_failed 有 **99 个**属此类；修复为按同一 `_FOOTER_RE` 先剔页脚再比对，不改变正文。

### 3.4 答案声明值格式

- 多槽答案的 `answer_evidence.value` 必须**空格连接**（契约按“有序槽值空格拼接全等”比对）；分号连接会触发 `declared_answer_not_fully_represented` 降级。
- 修正后复验：339 个此前 NOT_READY 的 unit 全部映射为 `complete`。

### 3.5 回归测试

`Question Core/tests/strict_adapter/` 新增/使用 4 个测试文件：

| 文件 | 覆盖 |
|---|---|
| `test_visible_text_math.py` | 比较符保留、真标签剥离、sub/sup |
| `test_manifest_line_range_contract.py` | 单区间接受、多区间/字符串/反向拒绝 |
| `test_content_audit_footer_trace.py` | 页脚夹层、真不匹配仍失败 |
| `test_strip_tags_math.py` | Content Audit 侧数学符号 |

**定向测试结果：17 passed。**

---

## 4. 工作包二：103,408 题逐题审计

### 4.1 方法与校验

- 逐题清单：`recon/three_subject_unit_audit_v2.jsonl`（103,408 行），字段含 subject/exam/unit/题号/题型/exam-import 状态/gate reasons/是否进入官方包/官方 run 状态/错误/persist/生产 DB 状态/question_id。
- 发布状态以生产库 `qcore_state_history` 最新 snapshot 为准，不用 `qcore_revisions.publication_state`。
- **校验**：审计 join 的已发布 distinct 数与 SQL 权威值完全一致——数学 7,008、语文 7,260、化学 21,941（g10 合计 108,986；全库 109,155）。

### 4.2 总量与主因

| 科目 | units | 生产已发布 | 未发布 |
|---|---:|---:|---:|
| 数学 | 45,325 | 7,020（distinct 7,008） | 38,305 |
| 语文 | 18,668 | 7,271（distinct 7,260） | 11,397 |
| 化学 | 39,415 | 21,947（distinct 21,941） | 17,468 |
| **合计** | **103,408** | **36,238（36,209）** | **67,170** |

未发布主因（初始审计口径，合计 67,170）：

| 主因 | 数量 |
|---|---:|
| 非选择题从未进入官方包（builder 只收“有选项+有答案”） | 31,724 |
| 无 gated unit 的非选择题 | 13,398 |
| 纯 PDF 未建包 | 11,179 |
| 无 gated unit 的选择题 | 4,610 |
| 选择题被 builder 过滤 | 4,012 |
| DOCX 无配对 PDF | 1,619 |
| DOC | 361 |
| admitted 但 incomplete | 155 |
| OCR 截断门 | 110 |
| Content Audit C | 2 |

结论：主因是**官方包覆盖范围**，不是契约/Admission；正式链真实失败仅 355 unit（OCR 门 335、Admission 20、Mapper 0）。

### 4.3 已发布集 L2（36,209 题 / 302,491 块）

| 科目 | 已发布 | 文本块 | 块不可溯源 | 页脚块 | 图片答案 | 答案不可溯源 |
|---|---:|---:|---:|---:|---:|---:|
| 数学 | 7,008 | 80,461 | 0 | 175 | 0 | 0 |
| 语文 | 7,260 | 66,197 | 0 | 124 | 0 | 0 |
| 化学 | 21,941 | 155,833 | 4 | 134 | 7 | 1 |

- **未发现正文静默丢字**；化学 4 例为公式/化学式以图片或 OMML 存在导致的纯文本差异。
- 页脚污染（`第N页/共M页` 等）在 3 科 433 块；全 9 科 g10 共 **736 块**，精确清单：`recon/published_footer_blocks.jsonl`。
- 图片答案 7 条（`<div><img…></div>`），属已知 `CONTRACT_EXPRESSION_GAP`，按源内容保留。

### 4.4 已发布选择题“图片选项”缺口

- **29,799 道已发布选择题没有 OptionItem**：`content.bodies[].options` 为空，选项以图片在 stem 的 image block/Asset 中。
- 分科：化学 8,157、物理 5,640、地理 3,938、历史 3,912、生物 3,268、数学 1,977、政治 1,593、英语 1,166、语文 148。
- 精确清单：`recon/published_image_option_questions.jsonl`（含 question_id/revision_id/subject/exam/printed_number）。
- 性质：不是文本丢失，但学生端无法逐项选择；契约没有“图片选项”表达，需 Owner 决策。

### 4.5 155 个 admitted-but-unpublished

- Manifest 均为 `answer_completeness=full`、1 条答案；复现 mapping 日志为 `candidate_completeness_downgraded=declared_answer_not_fully_represented`。
- 原因：官方包生成器把部分“重复选项标签/非字母答案”的选择题降级为 `fill_in`，但答案仍是原字符串，`FillBlankAnswer` 无法完整承载 → fail-closed 降为 incomplete/not_ready。
- 结论：是包生成器题型转换缺陷（可修复），不是答案缺失。

---

## 5. 工作包三：正式链路批量恢复（隔离库）

### 5.1 链路

正式 Manifest → `generic_executor` → mapper → Content Audit → Admission → Candidate/Revision/Instance/State → Student API。
**未使用** `exam-import-manifest/1`；未直接 SQL 写业务表。

### 5.2 能力

| 能力 | 说明 |
|---|---|
| DOCX 正式包 | `source.md` + `source.pdf` + 正式 schema；逐选项 `options[]`（label/start_line/end_line） |
| 文本型 PDF 正式包 | PDF 文本层 canonical text；扫描卷不进入 |
| 非选择题转换 | `fill_blank→fill_in`、`short_answer`、`essay` |
| 答案绑定 | 解析标记前首部；单/多 `故答案为：`；短且无解答关键词；多槽逐槽非空；全部 fail-closed |
| 选项恢复 | stem 内有序 A–D + 同 extractor 校验非空，生成正式 `options[]`；拒绝“空选项/纯标签行/跨题拼接” |
| 保真防护 | 拒绝含解析标记的 manifest answer；拒绝空题干/反向区间；拒绝不可解析选项 |

### 5.3 迭代结果（隔离库 dry-run admitted）

| 阶段 | admitted | 说明 |
|---|---:|---|
| 初始非选择题（无答案绑定） | 6,994 | 仅首部有答案的题 |
| + 答案跨行/标记绑定 | 14,591 | `Cl<S` 类修复后 |
| + 文本选项恢复 | 14,939 | 348 道文本选项选择题 |
| + 文本型 PDF 通道 | 18,335 | 412 卷 PDF |
| + 答案污染修复 | 21,510 | 拒绝含【分析】的 manifest answer |
| + 单标记 `故答案为` | 22,595 | 规则扩展 |
| + 多标记 `故答案为` | **22,718** | +123 |

构建规模：3,586 卷 / 22,915 units（DOCX 3,164 卷 + PDF 422 卷）。

### 5.4 隔离库终态

`qcore_g10_pilot_01`：

| 状态 | 数量 |
|---|---:|
| published | **22,718** |
| NOT_READY | 2 |
| unpublished | 168 |
| withdrawn | 4,645 |

- 发布按 persist run 的 question_id 精确同步；publish 脚本按 paper 集合导致旧口径复活的 4,645 行已全部撤回（保留 withdrawn revision，不删除）。
- 4 条旧行状态迁移失败（1 条 NOT_READY、2 条 revision/question 归属异常等），保持原状并记录。
- Student API（`build_student_detail`）抽样 **60/60** 正常；题型分布 short_answer 13,065 / fill_blank 7,152 / single_choice 1,819（全部有 OptionItem）/ essay 682；恢复批选择题 0 选项 = 0。

### 5.5 恢复批 L2（按最新 published revision）

| 来源 | 题数 | 文本块 | 块不可溯源 | 答案不可溯源 | 图片答案 |
|---|---:|---:|---:|---:|---:|
| 数学 DOCX | 14,124 | 31,048 | 0 | 12 | 0 |
| 数学 PDF | 1,849 | 4,905 | 0 | 0 | 0 |
| 语文 DOCX | 1,995 | 4,346 | 0 | 1 | 0 |
| 语文 PDF | 542 | 2,327 | 0 | 1 | 0 |
| 化学 DOCX | 3,439 | 9,303 | 1 | 6 | 1 |
| 化学 PDF | 769 | 4,127 | 0 | 5 | 0 |
| **合计** | **22,718** | **56,056** | **1** | **25（0.11%）** | **1** |

### 5.6 恢复覆盖（103,408 口径）

| 科目 | 总数 | 生产已发布 | 正式链恢复 | 仍 pending |
|---|---:|---:|---:|---:|
| 数学 | 45,325 | 7,020 | 15,997 | 22,308 |
| 语文 | 18,668 | 7,271 | 2,566 | 8,831 |
| 化学 | 39,415 | 21,947 | 4,216 | 13,252 |
| **合计** | **103,408** | **36,238** | **22,779** | **44,391** |

**59,017 / 103,408（57.1%）** 已处于“生产已发布或正式链恢复”。

仍 pending 主因：

| 主因 | 数量 |
|---|---:|
| 非选择题未绑定答案（fill_blank 10,779 / short_answer 6,530 / essay 246） | 17,555 |
| 无 gated unit 的非选择题 | 8,001 |
| 纯 PDF 未覆盖（扫描/无答案/混合） | 7,982 |
| 无 gated unit 的选择题 | 4,608 |
| 选项解析失败/被过滤的选择题 | 3,998 |
| DOCX 无配对 PDF | 1,619 |
| DOC | 361 |
| admitted 但 incomplete | 155 |
| OCR 截断门 | 110 |
| Content Audit C | 2 |

### 5.7 pending 非选择题内部原因

| 原因 | 数量 | 说明 |
|---|---:|---|
| `letter_answer` | 12,178 | 字母答案，实为选择题；选项为图片/不可解析 |
| `no_answer_lines` | 6,572 | segment 未定位答案区 |
| `no_marker_solution_or_short` | 3,489 | 无解析标记且为长解答/带解答关键词，fail-closed |
| `head_empty_multiple_markers` | 2,730 | 多标记、首标记前无答案 |
| `head_empty_marker_value_missing` | 2,673 | 单标记但值缺失/超长 |
| `head_present_unexpected_pending` | 1,495 | 多为 stem 内含 A–D 选项标记 |
| `slot_ok_unexpected_pending` | 1,288 | 同上 |
| `slot_empty` | 1,006 | 多槽有空槽 |
| `manifest_answer_unexpected_pending` | 527 | 多为 stem 含选项标记 |
| `slot_preamble_unattributable` | 73 | 首个（n）前有无归属文本 |
| `manifest_answer_contaminated` | 34 | 答案含解析标记 |
| `marker_without_expl` | 4 | 标记值不可用 |

> 口径说明：该表基于 `out_mark_full` 的 admitted 集合计算；最新 `out_multi2_full` 再 +123，数量略变但结构不变。

### 5.8 答案可得性上限

对“无 answer_lines”的 pending 非选择题：

| 情况 | 数量 |
|---|---:|
| 所在卷完全没有答案区（需教师版） | 4,081 |
| 有答案区但未绑定 | 2,491 |
| 其中按题号可唯一定位答案块 | 750 |
| 其中块内含解析标记 | 259 |
| 其中块内含 `故答案为` | 21 |
| 其中块内无标记 | 470 |

结论：答案源缺失是 4,081 道题的硬上限，不能靠改抽取/重跑解决。

---

## 6. 生产重导准备

### 6.1 冲突预检（只读）

| 检查 | 结果 |
|---|---:|
| 与生产 `qcore_candidates.idempotency_key` 冲突 | **0** |
| 与生产 Instance 冲突（paper+题号+question_numbers，含 section） | **0** |
| 与生产无 section 键冲突 | **0** |

证据：`recon/production_conflicts.json`。

### 6.2 受控发布/回滚工具

`runs/grade10_exam_import_01/tools/publish_recovered.py`：
- 库名守卫：`--expected-db` 必须等于 `QCORE_DATABASE_URL` 实际库名；
- 默认 dry-run，`--execute` 才写；
- 只发布 persist run 中 admitted 的 question_id；
- `--rollback --execute` 走状态机撤回，不删除。
- pilot dry-run 验证：`units 22,718 / published_before 22,716 / not_published 2`。

### 6.3 生产方案

`docs/architecture/AITUTORS-GRADE10-MATH-CHINESE-CHEMISTRY-QUESTION-RECOVERY-01-PRODUCTION-PLAN.md`：

- Step 0 授权 + `pg_dump` 备份 + DELTA 基线；
- Step 1 生产 dry-run（预期 `units_in 22,805 / admitted 22,718 / map_failed 0 / OCR 门 16 卷`，偏差即停）；
- Step 2 正式 persist（只新增，不直接 SQL）；
- Step 3 受控发布（按 question_id）；
- Step 4 DELTA/状态/Student API/L2 校验；
- Step 5 报告 + 状态机撤回或 `pg_restore` 回滚。

---

## 7. 关键发现（根因归并）

1. **发布量少的直接原因不是契约**：非选择题 45,122 从未进入官方包；正式链真实失败仅 355 unit。
2. **`exam-import segment` 在 PDF 文本卷把整块（含【分析】）当答案**（881 条）；builder 已拒绝并重绑。
3. **多区间 explanation 是错误方向**：应保持单区间契约，用 figures/image_assets 表达解析区内的图。
4. **答案跨行/公式分片、`故答案为：` 嵌入**是答案缺失的主要可修复形态；另有 4,081 道属源文无答案。
5. **29,799 道已发布选择题无 OptionItem（图片选项）** 是独立的契约/可作答性缺口。
6. **已发布正文页脚污染 736 块**（几乎全部来自首批通道）。
7. **内容审计与抽取层口径不一致**会产生系统性假失败（页脚、`<`/`>`、声明值连接符）。
8. **pilot 操作教训**：发布必须按 persist question_id 精确集合；fidelity 必须“先取最新快照再过滤 publication”。

---

## 8. 当前阻塞（需 Owner 输入）

1. **生产重导授权**（范围 22,718、执行窗口、失败口径：单题失败继续/整批即停）。
2. **图片选项表达**：新增契约字段 vs 只读图片呈现；清单已备（29,799 行）。
3. **页脚修复口径**：新 Revision 剔除 vs 展示层过滤；清单已备（736 块）。
4. **Revision 追加通道**：同 identity、同 content hash、仅声明/完整性修正时是否允许追加。
5. **DOCX→PDF 方案**：隐藏 Word COM 在 sandbox 失败（内存/磁盘空间不足）；需提权或指定转换器。
6. **OCR 网络/授权**：PaddleOCR-VL 直连与经本机代理（127.0.0.1:56162）均 TLS `UNEXPECTED_EOF_WHILE_READING`；`example.com` 亦不可达。需可用 egress 或在别处运行。

---

## 9. 约束遵守与工作区

- 生产库零写入；终态复核：Questions 109,646 / Revisions 121,717 / Published 109,155 / Unpublished 491，与基线一致。
- 未 commit/push；未重启服务；四个服务端口 8801/8810/18010/3000 正常 LISTENING。
- 原始 PDF/DOCX 未修改；Preprocessing 既有 dirty 文件未清理。
- 所有写操作仅发生在隔离库 `qcore_g10_pilot_01`。

---

## 10. 证据索引

**审计（`Question Core/runs/grade10_exam_import_01/recon/`）**
- `three_subject_unit_audit_v2.jsonl`（103,408 行）、`three_subject_unit_audit_v2_summary.json`
- `three_subject_reason_breakdown.json`、`recovery_coverage.json`
- `published_fidelity_3subjects.json`、`recovered_fidelity.json`
- `published_image_option_questions.jsonl`（29,799）、`published_footer_blocks.jsonl`（736）
- `production_conflicts.json`、`pending_reason_detail.json`
- `nonchoice_feasibility.json`、`no_answer_split.json`、`empty_answer_shapes.json`

**正式运行（`arch_nc_probe/`）**
- `papers.json`（3,586 卷）
- `out_multi2_full/run_summary.json`（dry-run 22,718 admitted）
- `out_persist_multi2/run_summary.json`（persist 结果）
- `arch_d_batch/out_full5/`、`arch_d_persist/out_all/`（D 阶段基线）

**代码/工具**
- 修改：`Question Core/strict_adapter/extract.py`、`mapper.py`、`content_audit.py`
- 测试：`Question Core/tests/strict_adapter/`（4 文件，17 passed）
- 工具：`tools/build_nonchoice_official_probe.py`、`publish_nc_pilot.py`、`sync_pilot_exact.py`、`publish_recovered.py`、`audit_recovered_fidelity.py`、`compute_recovery_coverage.py`、`inventory_published_defects.py`、`preflight_production_conflicts.py`

**报告**
- `docs/architecture/...-PART2-AUDIT.md`
- `docs/architecture/...-PART3-PROGRESS.md`
- `docs/architecture/...-STATUS.md`
- `docs/architecture/...-PRODUCTION-PLAN.md`
- `.agents/memory/checkpoints/2026-12-08-grade10-recovery.md`

---

## 11. 局限与未验证项（如实披露）

1. L2 采用统一归一化（空白/标签/sub-sup/页脚）做文本覆盖，不代替逐题人工比对；恢复批仍有 1 块不可溯源、25 条答案不可溯源。
2. 未做恢复批的 L3 逐题 PDF 区域视觉核验；仅有文本层与包内 canonical source 的一致性。
3. Student API 为 60 题抽样，不是全量逐题。
4. 待处理 4 条 pilot 旧行状态迁移失败（保留原状，未删除）。
5. 16 卷被 OCR↔PDF 截断门跳过（与 pilot 一致），原因已记录，未绕过。
6. 恢复覆盖中的 “recovered” 为 dry-run admitted 口径（pilot 已发布 22,718，unit 行 22,779 含少量重复 unit_id）。

---

## 12. 下一步（授权后）

1. 按 PRODUCTION-PLAN Step 0–5 执行生产重导（22,718 新增，0 冲突）。
2. 依据图片选项清单与页脚清单，按 Owner 口径生成新 Revision（不删历史）。
3. 处理 4,081 道无答案区题的教师版配对。
4. 解决 DOCX→PDF 与 OCR 网络后，扩展 1,619 / 361 / 扫描 PDF 通道。
5. 复合题/图片/表格的 DOCX 正式提取器（当前未覆盖）。
