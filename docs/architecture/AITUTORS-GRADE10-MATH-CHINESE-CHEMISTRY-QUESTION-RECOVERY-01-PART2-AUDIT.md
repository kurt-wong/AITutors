# AITUTORS-GRADE10-MATH-CHINESE-CHEMISTRY-QUESTION-RECOVERY-01 — Part 2 审计

- 日期：2026-12-07
- 范围：数学 45,325 / 语文 18,668 / 化学 39,415，合计 **103,408** 个 exam-import unit
- 性质：只读审计（原始文件、Manifest、官方包、正式试跑输出、生产库）；未写库、未 commit
- 生产基线：Questions 109,646 / Published 109,155 / Unpublished 491（`qcore_state_history` 最新快照）

---

## 1. 方法与口径

1. 题目总体：`Question Core/runs/grade10_exam_import_01/artifacts/exams/<exam>/manifest.json` 的 units（三科合计 103,408，与任务数一致）。
2. 官方包覆盖：`arch_d_batch/<exam_id>/manifest.json`（7,197 卷 / 95,186 units，低于 231,336 总解析量，因为只覆盖「DOCX + 配对 PDF + 有 gated unit」的卷）。
3. 正式试跑：`arch_d_batch/out_full5/run_summary.json`（7,197 卷 / 94,091 units；mapped 94,091 / admitted 94,071 / ocr_source_defect 70 卷）。
4. 持久化：`arch_d_persist/out_all/run_summary.json`（5,484 卷 / 30,934 units；persist 30,901 + skipped 33）；该集合只含「原 NEEDS_REVIEW 且 admission 通过」的过滤包。
5. 发布状态：生产库 `qcore_state_history` 每 question 最新 position 的 snapshot（`publication`），不使用 `qcore_revisions.publication_state`（创建时快照）。
6. 逐题关联：`(source_document_id, printed_number, question_numbers, section)` 三级回退；不匹配即 `not_in_db`。
7. **校验**：审计得到的已发布 distinct 数与 SQL 权威值完全一致——数学 7,008、语文 7,260、化学 21,941（g10 合计 108,986；全库 109,155），证明逐题清单的 join 可信。

产物：
- `recon/three_subject_unit_audit_v2.jsonl`（103,408 行，逐题状态）
- `recon/three_subject_unit_audit_v2_summary.json`
- `recon/three_subject_reason_breakdown.json`

---

## 2. 三科总量：已发布 / 未发布

| 科目 | units | 已发布 unit | 已发布 distinct | 未发布 |
|---|---:|---:|---:|---:|
| 数学 | 45,325 | 7,020 | 7,008 | 38,305 |
| 语文 | 18,668 | 7,271 | 7,260 | 11,397 |
| 化学 | 39,415 | 21,947 | 21,941 | 17,468 |
| **合计** | **103,408** | **36,238** | **36,209** | **67,170** |

29 个 unit 与同一 question 重叠（复合题/同题号多 unit），因此 unit 数比 distinct 数多 29。

---

## 3. 未发布 67,170 题的单一主因分类

| 主因 | 数学 | 语文 | 化学 | 合计 | 占比 |
|---|---:|---:|---:|---:|---:|
| 非选择题从未进入官方包（fill_in / short_answer / essay，卷已打包但 unit 被 builder 过滤） | 20,524 | 3,830 | 7,370 | **31,724** | 47.2% |
| 该卷无 gated unit → 整卷未建包，且 unit 为非选择题 | 9,102 | 2,606 | 1,690 | **13,398** | 19.9% |
| 纯 PDF 卷（无 DOCX）→ 未建包 | 5,827 | 1,870 | 3,482 | **11,179** | 16.6% |
| 该卷无 gated unit → 整卷未建包，unit 为选择题 | 1,376 | 1,543 | 1,691 | **4,610** | 6.9% |
| 卷已打包，但选择题被 builder 过滤（答案/选项/文本行问题） | 216 | 1,233 | 2,563 | **4,012** | 6.0% |
| DOCX 无配对 PDF → 未建包 | 993 | 159 | 467 | **1,619** | 2.4% |
| DOC（旧格式）→ 未建包 | 262 | 69 | 30 | **361** | 0.5% |
| 已 admitted 但 incomplete/not_ready（全库 485，其中三科 155） | 0 | 84 | 71 | **155** | 0.2% |
| OCR 与 PDF 文本层截断门阻断（paper 级） | 4 | 3 | 103 | **110** | 0.2% |
| Content Audit 拒绝（C 规则，来源不可追溯） | 1 | 0 | 1 | **2** | 0.003% |

**结论：未发布的主因是「官方包覆盖范围」，不是 Mapper/Admission 能力，也不是契约不支持。**

- 仅有 **355** 个 unit 在正式链路上真正失败：OCR 截断门 335（其中 225 已在首批发布，实际未发布 110）、Admission 20（18 已发布；未发布 2）、Mapper 0。
- **71,198** 个 unit 从未进入正式包（33,702 个整卷未建包 + 37,496 个卷已建包但 unit 未入选）。
- 其中 45,122 个是非选择题（fill_in / short_answer / essay），不是「解析失败」，而是 `build_official_image_pilot.build()` 的选材条件 `if not (q.get("options") and q.get("answer")): continue` 与 `build_d_batch.py` 的 `gated` 前置条件把它们挡在正式链之外。

补充（155 个 admitted 但未发布）：逐题复核其 Manifest 均为 `answer_completeness=full`、1 条答案；复现 mapping 时日志为 `candidate_completeness_downgraded=declared_answer_not_fully_represented`——官方包生成器把部分「重复选项标签 / 非字母答案」的选择题降级为 `fill_in`，但答案仍是原字符串，Mapper 的 `FillBlankAnswer` 无法完整承载，于是 fail-closed 降为 incomplete/not_ready。这不是答案缺失，而是**包生成器的题型转换缺陷**（可修复，影响 155 题）。

---

## 4. 正式链路实际覆盖与结果

| 科目 | 进入正式包（attempted） | admitted（正式） | admitted 已发布 | admitted 未发布 | OCR 门 | Admission 失败 | 从未进入正式包 |
|---|---:|---:|---:|---:|---:|---:|---:|
| 数学 | 6,086 | 6,044 | 6,044 | 0 | 37 | 5 | 39,239 |
| 语文 | 6,536 | 6,526 | 6,442 | 84 | 10 | 0 | 12,132 |
| 化学 | 19,588 | 19,285 | 19,214 | 71 | 288 | 15 | 19,827 |
| **合计** | **32,210** | **31,855** | **31,700** | **155** | **335** | **20** | **71,198** |

（「进入正式包」按 run 的 unit 记录计；数学 6,086 / 语文 6,536 略高于包的 distinct `unit_id` 数 6,083 / 6,531，原因是包内存在少量重复 unit_id。官方包 distinct unit 共 32,202。）

已发布来源：
- 正式链（D 阶段）发布：**31,700** unit
- 首批 exam-import 通道发布：**4,538** unit（stage 为 no_package / not_in_official_package / 早期 ocr/admit 失败）

---

## 5. 已确认的缺陷

### 5.1 `extract.visible_text()` P0（已修复，待独立复核）

- 旧 `_VISIBLE_TAG_RE` 允许 `<b…>`、`<S…>` 这类「单字母标签名 + 任意内容到 `>`」，把数学/化学比较符整段吞掉：
  - `原子半径：Cl<S，得电子能力：Cl>S` → `原子半径：ClS`
  - `a<b<0，a2>ab>b2` → `aab>b2`
- 影响：正式链路上内容丢字 → Content Audit C 规则 fail-closed。D 阶段 20 个 unit 因此 `admit_failed`，其中 18 个此前已由首批通道发布（首批抽取不剥 HTML 标签，内容未受影响），2 个（化学 Q38、数学 Q3）从未发布。
- 修复（本轮）：标签名后必须是空白/`/`/`>`；原始单区间 Manifest 下两题 dry-run 均 `admitted`；新增 14 条回归测试通过。
- 该缺陷**只影响 strict_adapter 正式链**；`Preprocessing/exam_import/extract.py` 基于 python-docx 文本，不做 HTML 标签剥离，因此首批已发布内容不因该正则丢字。

### 5.2 多区间 `explanation_lines`（已收口）

- 多区间不是正式契约（`tuple[int,int] | None`）；临时扩展导致 `mapper.py:4408` `TypeError` 且 `PreprocessingUnitRef` 只取首区间。
- 本轮已回退多区间扩展，并在 `map_unit` 入口新增 `validate_unit_line_ranges`：多区间/非二元组/反向区间一律 `ManifestContractError`（map_failed，不进入发布）。
- 两题改用原始单区间 Manifest 即可通过——多区间并非必要方向。

---

## 6. 已发布题目的保真核验（已完成 L2 文本覆盖）

方法：对三科全部已发布 unit（36,209 distinct）取最新 Revision payload，把其中每个文本块（stem/options/explanation）与源卷 canonical text 比对；比对前按同一口径处理 `sub/sup → _/^`、剥离已知 HTML 标签与 `<img>`、剔除页脚装饰行、折叠空白。答案 statement 的 `value_text` 同样比对。

产物：`recon/published_fidelity_3subjects.json`。

| 科目 | 已发布题 | 文本块 | 块不可溯源 | 页脚块 | 图片答案 | 答案不可溯源 |
|---|---:|---:|---:|---:|---:|---:|
| 数学 | 7,008 | 80,461 | 0 | 175 | 0 | 0 |
| 语文 | 7,260 | 66,197 | 0 | 124 | 0 | 0 |
| 化学 | 21,941 | 155,833 | 4 | 134 | 7 | 1 |

结论：
1. **未发现正文静默丢字**。数学/语文 0 例；化学 4 例经逐题核对均为「公式/化学式以图片或 OMML 形式存在」导致的纯文本差异，内容仍在 ImageBlock/Asset 中，不是文本丢失。
2. **页脚污染 433 块**（数学 175 / 语文 124 / 化学 134）：几乎全部来自首批 exam-import 发布（`no_package` 阶段），Revision 正文里残留 `第N页/共M页`、`更多资料` 等装饰行；正式 D 阶段仅 5 块。这是展示/内容质量问题，不是内容丢失；修正需新 Revision，待 Owner 授权。
3. **图片答案 7 条**：答案值为 `<div><img…></div>`，属于既有 `CONTRACT_EXPRESSION_GAP`（AGENTS §4 化学 Q12），按源内容保留，不改写。
4. 答案值 `BD` 1 例：源文答案以分隔/表格形式呈现，属格式归一化差异，答案本身保留。

已发布来源：正式链 31,700 unit，首批通道 4,538 unit；上述页脚污染基本集中在首批通道。

5. **29,799 道已发布选择题没有 OptionItem（选项以图片形式存在）**：`content.bodies[].options` 为空，选项内容在 stem 的 image block/Asset 中（如历史地图、物理装置图、化学结构图）。这不是文本丢失，但学生端无法逐项选择，属**结构/可作答性缺口**（现有契约没有“图片选项”的独立表达）。分科：化学 8,157、物理 5,640、地理 3,938、历史 3,912、生物 3,268、数学 1,977、政治 1,593、英语 1,166、语文 148。需要 Owner 决策：新增图片选项表达，或明确此类题按“图片题干+图片选项”只读呈现。

---

## 7. 恢复路径（Part 3 备选，按影响面排序）

| 优先级 | 恢复通道 | 覆盖 unit（三科） | 前置工作 |
|---|---|---:|---|
| P1 | 正式 DOCX 提取器支持非选择题（fill_in / short_answer / essay / composite），生成正式 Manifest（含 image_assets / sub_questions / answer_evidence） | 45,122 | 扩展 package builder 的 unit 选取与 schema；复用 `generic_executor` |
| P2 | 取消 `gated` 前置：无 gated unit 的卷也建正式包（选择题 4,610 + 非选择题 13,398） | 18,008 | 同 P1（同一次 builder 改造可覆盖） |
| P3 | PDF-only 正式通道：文本型 PDF 提取器；扫描型走正式 OCR | 11,179 | 复用 `arch_pdf_text_full` 试点；OCR 走 PaddleOCR-VL API（token 从 User 环境变量注入） |
| P4 | DOCX 无配对 PDF：Word COM 派生 PDF 或扩展正式入口接受 DOCX | 1,619 | 派生 PDF 需新增 `extraction_meta` 记录 |
| P5 | DOC → DOCX（已有 67 个转换工件）并走 P4 | 361 | 复用 `artifacts/doc_converted/` |
| P6 | 修复后重跑 2 个 C 规则失败 + 110 个 OCR 门 unit | 112 | 直接重跑 dry-run → 定向持久化 |
| P7 | 155 个 incomplete/not_ready 逐题原因（答案缺失/复合子问未映射） | 155 | 读 Manifest `answer_completeness` 与 mapper log |

**约束**：P1–P5 必须走同一正式链路（Manifest → mapper → admission → persist → state），不得再用 `exam-import-manifest/1` 简化通道；生产写入需 Owner 授权，并先做隔离库全量 dry-run + 抽样比对。

---

## 8. 证据路径

| 内容 | 路径 |
|---|---|
| 逐题状态清单（103,408 行） | `Question Core/runs/grade10_exam_import_01/recon/three_subject_unit_audit_v2.jsonl` |
| 分层汇总 | `.../recon/three_subject_unit_audit_v2_summary.json` |
| 主因分类 | `.../recon/three_subject_reason_breakdown.json` |
| 全量正式试跑 | `.../arch_d_batch/out_full5/run_summary.json` |
| 过滤持久化 | `.../arch_d_persist/out_all/run_summary.json` |
| 两题复验 dry-run | `.../arch_d_fix3/out/run_summary.json` |
| 多区间拒绝复验 | `.../arch_d_fix3/out_multirange/run_summary.json` |
| 生产发布权威计数 | `.../tools/qcore_published_by_subject.py` |
