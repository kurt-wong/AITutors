# AITUTORS-GRADE10-NINE-SUBJECT-PRODUCTION-PROVENANCE-AUDIT-01 — 审计报告

- 日期：2026-12-08
- 性质：**只读审计**（生产库零写入；原始文件只读；未 commit/push；服务未重启）
- 审计对象：生产库 `qcore_six_subject_accept_01` 全部九科题目 109,646 道（109,155 published / 491 unpublished）
- 审计问题：这些题目**实际经过哪条生产路径**、在每个节点留下了什么可验证证据

---

## 1. 执行摘要（结论先行）

1. **没有任何一道生产题目能证明完整走过“正式 Preprocessing（OCR→reslice Manifest）→Strict Adapter/Mapper→Content Audit→Admission→QCore→Publish”全链路并保留完整证据。**
2. 生产题库由三条路径构成：

| 生产路径 | 题目数 | 已发布 | 生产路径性质 |
|---|---:|---:|---|
| `HISTORICAL_SIMPLIFIED`（简化 `exam-import-manifest/1`，直接构造 Candidate） | **78,537** | 78,537 | **非正式/简化路径**；未经过 Mapper；Manifest 非官方 Schema |
| `D_OFFICIAL_SCHEMA`（确定性 DOCX 提取器 → 官方 Schema → `generic_executor`/mapper/admission） | **30,934** | 30,449 | **官方 Manifest/Adapter/Mapper/Admission 链路**，但提取器是非 OCR 原型（`deterministic-docx-extractor/1`） |
| `ACCEPTANCE_OCR`（`qcore_six_subject_accept_01` 高考真题验收集） | **175** | 169 | 证据路径指向 OCR 产物，但**当前磁盘不可达**；无法验证 |

3. **已发布题目中 71.95%（78,537/109,155）来自简化路径**，27.90% 来自 D 官方 Schema 链路，0.15% 来自验收 OCR 集（证据缺失）。也就是说，**此前“已发布 109,155”不能作为“正式管线合规”的证明**。
4. 其中 63,137 道简化路径题在 D 阶段被官方 Schema 重新 Mapper/Admission **dry-run 复验通过**（18 道失败），但**没有落成官方 Revision**；剩余 15,382 道从未被官方链路复验。
5. 未发布 491：485 道为 D 链路 `incomplete/not_ready`，6 道为验收集 `not_ready`；**没有一道“已进入 QCore 但发布状态机失败”**。
6. 另有 **121,856 个 NEEDS_REVIEW unit 从未进入正式包/Admission**（不是“发布失败”，而是根本未进入处理链），其 gate 原因以 `option_count / non_choice / answer_not_letter / missing_answer / non_text_source_line / contains_image` 为主。

---

## 2. 审计方法

1. **路径证据三重交叉**：
   - `remediation/historical_provenance.jsonl`（78,537 行，C1 生成）；
   - `arch_d_persist/out_all/run_summary.json`（5,484 卷 / 30,934 units，D 持久化集）；
   - 生产库 Revision payload 指纹（`created_by`、evidence locator）独立校验。
2. **路径分类**：
   - 历史 provenance 命中 → `HISTORICAL_SIMPLIFIED`；
   - D persist run 命中 → `D_OFFICIAL_SCHEMA`；
   - 其余按 evidence locator 指纹判断；175 道落在验收 OCR 集。
3. **DB 级复核**：`created_by` 分布与路径完全一致（78,537 个 UUID；30,934 个 `generic-exec-*`；175 个定制 repair run）。
4. **分层计数**：Original file / Exam / Unit / Distinct Question / Revision 分开统计。
5. **节点证据核验**：文件存在性、SHA256、Manifest Schema、字段、Adapter 运行日志、状态链。
6. **已发布与未发布均覆盖**，不以“有 QCore 记录”替代“经过正式链路”。

产物：
- `recon/provenance_index.jsonl`（109,646 行逐题路径）
- `recon/provenance_index_summary.json`
- `recon/provenance_audit_summary.json`
- `recon/provenance_layer_counts.json`
- `recon/provenance_evidence_summary.json`
- `recon/historical_official_revalidation.json`
- `recon/nine_subject_unit_audit.json`

---

## 3. 分层计数（原文件 / Exam / Unit / Question / Revision）

| 路径 | 原文件 | Exam/卷 | Unit（口径） | Distinct Question | Revision | 已发布 |
|---|---:|---:|---:|---:|---:|---:|
| HISTORICAL_SIMPLIFIED | 8,009 | 8,009 | 78,544（READY；解析总量 231,336 之一部） | **78,537** | **90,590** | 78,537 |
| D_OFFICIAL_SCHEMA | 5,484（DOCX 卷） | 5,484 | 94,091（官方 run 处理；本路径持久化 30,934） | **30,934** | **30,934** | 30,449 |
| ACCEPTANCE_OCR | 11 | 11 | 175 | **175** | **193** | 169 |
| **合计** | — | — | — | **109,646** | **121,717** | **109,155** |

说明：
- 历史路径 Revision 90,590 = 78,537 + 12,053 次后处理追加 Revision（A1 Preamble 修复等）。
- D 路径每个 Question 恰好 1 Revision；验收集 175 题有 193 个 Revision（含修复）。
- Unit 层：解析总量 231,336；READY 78,544；NEEDS_REVIEW 152,792；D 官方 run 处理 94,091 units（gate 63,155 + needs 30,936）；D 持久化 30,934 units。

---

## 4. 路径 × 学科（Distinct Question）

| 学科 | HISTORICAL_SIMPLIFIED | D_OFFICIAL_SCHEMA | ACCEPTANCE_OCR | 合计 |
|---|---:|---:|---:|---:|
| 化学 | 13,659 | 8,353 | — | 22,012 |
| 历史 | 13,178 | 3,916 | — | 17,094 |
| 地理 | 9,377 | 4,212 | — | 13,589 |
| 政治 | 10,311 | 1,619 | — | 11,930 |
| 数学 | 5,030 | 1,978 | — | 7,008 |
| 物理 | 5,551 | 5,967 | — | 11,518 |
| 生物 | 10,076 | 3,374 | — | 13,450 |
| 英语 | 4,315 | 1,211 | — | 5,526 |
| 语文 | 7,040 | 304 | — | 7,344 |
| 验收集（跨学科） | — | — | 175 | 175 |
| **合计** | **78,537** | **30,934** | **175** | **109,646** |

D 路径未发布：485 道（物理 165、语文 84、地理 81、生物 77、化学 71、政治 4、历史 3）；验收集未发布 6 道。

---

## 5. 节点证据矩阵（按 Owner 六类）

分类代码：1=已执行且有证据；2=已执行但证据不完整；3=执行失败；4=根本没进入；5=使用非正式/简化路径；6=无法确定。

| 节点 | HISTORICAL_SIMPLIFIED（78,537） | D_OFFICIAL_SCHEMA（30,934） | ACCEPTANCE_OCR（175） |
|---|---|---|---|
| Original Source | 1：8,009 文件均存在；抽样 786/786 SHA256 匹配 | 1：DOCX 抽样 50/50 SHA 匹配；派生 PDF 与 Manifest 绑定 | 2：OCR md 记录路径存在但磁盘不可达 |
| Preprocessing | 5：`exam_import`（PDF 文本/DOCX），无 OCR Run | 5：`deterministic-docx-extractor/1` 原型，非 OCR/reslice | 6：OCR 产物不可核验 |
| Manifest | 5：`exam-import-manifest/1`（非官方 Schema）；文件 78,537/78,537 存在、Schema 100%，但**记录 SHA 0/78,537 与当前文件一致** | 1：官方字段（units/image_assets/annotation_meta/identity_version）；md SHA 5,484/5,484 匹配，PDF 抽样 549/549 匹配 | 6：未定位 |
| Strict Adapter / Mapper | **4：未进入**；`candidate.build_unit` 直接构造 `UnitMapping`，无 `map_unit` 调用 | 1：`generic_executor` 运行，94,091 units mapped / 94,071 admitted，日志保留 | 6：未定位 |
| Content Audit | 2：经 `admission.admit` 强制（代码路径），无逐题审计记录 | 2：同上（admission 强制） | 2：仅有状态链 |
| Admission → QCore | 1：Question/Revision/Instance/State 均存在 | 1：存在；485 为 `not_ready` | 1：存在；6 为 `not_ready` |
| Publish → Student API | 1：78,537 published | 1：30,449 published | 1：169 published |

**关键证据缺口**：
1. 历史路径 Manifest 的 `manifest_sha256` 取自 `index.json`，与当前 `manifest.json` 字节哈希 **0/78,537 匹配**（文件本身存在且内容结构完整，但无法证明当前文件即当时消费的字节）。
2. 历史路径 **Mapper 未执行**（不是“失败”，是按设计绕过）。
3. 验收 175 的 OCR/Manifest/Mapper 证据目录 `D:\Project\AITutors\runs\qcore_six_subject_accept_01\...` **不存在**；在 `Question Core/runs`、`ARCHIVE` 候选位置也未找到。
4. 三条路径的 Content Audit 均只能由“admission 成功”推断，缺少逐题审计产物。

---

## 6. 已发布题目的生产链路偏离

| 已发布来源 | 数量 | 占 109,155 | 是否完整正式链路 |
|---|---:|---:|---|
| 简化路径（历史） | 78,537 | **71.95%** | 否（无 Mapper；非官方 Manifest） |
| D 官方 Schema（原型提取器） | 30,449 | 27.90% | 部分（Manifest/Adapter/Mapper/Admission 合规；Preprocessing 为原型提取器） |
| 验收 OCR | 169 | 0.15% | 无法验证（OCR 证据缺失） |
| **完整正式链且有完整证据** | **0** | **0%** | — |

简化路径中：
- **63,137** 道在 D 官方 run 中被重新 Mapper/Admission 并 dry-run 通过（18 道 admit_failed）；
- **15,382** 道从未被官方链路复验（多为 PDF-only/无官方包）；
- 但这些复验**没有落成官方 Revision**（QCore 中存储的仍是简化路径 Revision）。
- 匹配按 `(paper, printed_number, question_numbers)` 进行，存在少量重复题号碰撞，故 63,137/15,382 为近似值；D 持久化权威数为 30,934。

---

## 7. 未进入处理链的题目（未发布主因）

> **统计口径勘误（2026-12-08 修订）**：本节原先把两套不同统计对象混写为单一结论。现区分并保留两套口径，最终待生产量以身份对账结果为准（见 `provenance_audit_amendment.md`）。

解析总量与状态：

| 层 | 数量 | 来源/口径 |
|---|---:|---|
| 解析 Unit 总数 | 231,336 | `artifacts/exams/*/manifest.json` 全量 |
| READY_FOR_ADMISSION | 78,544 | 同上 |
| NEEDS_REVIEW | 152,792 | 同上 |
| 官方包实际处理（D `full5`） | 94,091 units | D run summary；其中 gate 63,155 + NEEDS_REVIEW 30,936（按包内 Unit 计） |
| 口径 A：NEEDS_REVIEW 在 D `full5` 包内 | **30,936 units** | 包生成/运行记录（按 Unit） |
| 口径 A：NEEDS_REVIEW 不在 D `full5` 包内 | **121,856 units** | 152,792 − 30,936（减法，非 JSON 直接统计） |
| 口径 B：按 `(paper, printed, qnums, section)` 匹配到 D `full5` | **20,400 units** | `nine_subject_unit_audit.json`；题号/section 碰撞导致匹配偏严 |
| 口径 B：按同法未匹配 | **132,392 units** | JSON 直接统计结果 |
| D 路径 QCore Question | **30,934** | 持久化 persist run（与 30,936 Unit 相差 2：2 个 Unit 未形成 Question/未持久化） |

两套口径差异原因：
- 口径 A 以 D `full5` 包内实际存在的 Unit 为对象（包生成时重新解析 DOCX，Unit 集合不是 exam-import Unit 的一一映射）。
- 口径 B 以 exam-import Unit 与 D run Unit 的 `(paper, printed, qnums, section)` 匹配为对象；重复题号与 section 文本差异会使部分实际已进入的 Unit 匹配失败。
- 因此：**121,856 不能标注为“JSON 直接统计结果”**；132,392 也不能替代实际包内计数。最终待生产数量必须由第 3 节的稳定身份对账（内容指纹 + 来源 + 题号 + Unit 身份）得出。

从未进入处理链的 NEEDS_REVIEW unit 的 gate 原因（可重叠，次数，基于口径 B 的未匹配集合；仅作原因分布参考）：

| 原因 | 次数 |
|---|---:|
| `option_count` | 89,353 |
| `non_choice` | 86,536 |
| `answer_not_letter` | 84,958 |
| `missing_answer` | 75,335 |
| `non_text_source_line` | 41,364 |
| `contains_image` | 34,355 |
| `answer_not_single_letter` | 21,875 |
| `single_answer_not_one` | 21,619 |
| `stem_too_short` | 3,255 |
| `options_less_than_4` | 2,539 |
| `no_stem` | 2,411 |
| `empty_option` | 1,864 |

题型分布（NEEDS_REVIEW unit）：single_choice 62,381 / short_answer 49,417 / fill_blank 35,161 / multi_choice 3,219 / essay 2,614。

**结论**：这 12 万余 unit 的“未发布”不是 Admission 拒绝，而是被前置 gate/builder 过滤在正式链之外；其中大量是“缺答案/缺解析/图片/非选择题”，按现行规则根本不会进入 Admission。

---

## 8. 三科恢复工作与本次审计的关系

此前三科（数学/语文/化学）恢复在隔离库完成 22,718 published，路径为 **D_OFFICIAL_SCHEMA 的后继原型**（同一确定性提取器 + `generic_executor`），证据链完整（Manifest SHA 绑定、Mapper/Admission dry-run、L2）。它证明正式契约链路可用，但**不改变生产库现有 109,646 题的路径事实**。

---

## 9. 是否属于“正式管线失效”？

按证据只能得出：

- **情况 A 成立**：正式 Preprocessing/Manifest/Mapper 架构本身没有被证明失效；失效的是**历史导入执行**——78,537 道题走了简化路径，121,856 个 unit 从未进入正式链。
- **D 官方 Schema 链路**证明“Manifest→Mapper→Audit→Admission→State”可用（94,091 mapped / 94,071 admitted），但其 Preprocessing 是 DOCX 原型提取器，不是 OCR/reslice 正式入口。
- **验收 OCR 集**的正式链路证据当前不可达，无法证明其为完整正式链。
- 因此，**“正式管线系统性失效（情况 B）”目前没有证据支持**；但不能把“最终进入 QCore”当作“经过正式管线”。

---

## 10. 与 Owner 要求的输出对照

| Owner 要求 | 本次结果 |
|---|---|
| 1. 九科生产链路覆盖率 | 见 §3/§4：78,537 简化 / 30,934 D 官方 Schema / 175 验收 OCR |
| 2. 正式管线完整通过数量 | **0**（无可验证的 OCR→reslice→Mapper 全链证据） |
| 3. 只经过部分正式管线 | 30,934（官方 Schema+Mapper+Admission，但提取器为原型）；63,137（后被官方链路 dry-run 复验的简化题） |
| 4. 简化/非正式路径 | 78,537 道存储于 QCore（其中 63,137 有官方复验） |
| 5. 从未进入正式管线 | 121,856 个 NEEDS_REVIEW unit；另 15,382 道 READY 题未被官方复验 |
| 6. 无法证明实际路径 | 175 道验收 OCR 题（证据目录缺失） |
| 7. 已发布题中的偏离数量 | **109,155 全部存在至少一项偏离**（简化 78,537；原型提取器 30,449；证据不可达 169） |
| 8. 未发布真实原因分布 | 491 道 `not_ready`（485 D incomplete + 6 验收）；121,856 unit 未进入处理链（gate 分布见 §7） |
| 9. 恢复分类 | 见 §11 |

---

## 11. 可恢复性分类（建议）

| 类别 | 数量 | 建议 |
|---|---:|---|
| 简化路径且已被官方链路 dry-run 复验通过 | 63,137 题 | 可通过正式链路生成官方 Revision 并追加（不删旧 Revision）；需 Owner 授权与 Revision 追加策略 |
| 简化路径且未被官方复验（PDF-only 等） | 15,382 题 | 需先补官方包（PDF 文本包/OCR），再走正式链路复验 |
| D 官方 Schema 已发布 | 30,449 题 | 契约链路合规；提取器原型问题另议（可选重提取，非必须） |
| D 官方 Schema not_ready | 485 题 | 逐题定位 incomplete 原因；补答案/结构后重导 |
| 验收 OCR 题 | 175 题 | 先找回/重跑 OCR 产物，再验证 Manifest/Mapper 证据；否则标记“无法证明” |
| 从未进入处理链的 NEEDS_REVIEW | 121,856 unit | 按 gate 原因分层：缺答案/缺解析、图片/表格、非选择题、PDF-only、DOCX 无 PDF 等；需契约/提取器/答案配对能力，不能靠重跑 Admission |
| 缺答案/缺详解的完整题目 | 待统计 | **需改规则**：不应阻断本体入库，应允许 `answer_pending/explanation_pending` 入库并标记 |

---

## 12. 需要 Owner 决策的规则问题

1. **缺答案/缺详解不得阻断本体入库**：现行 `core.completeness=complete requires declared answer` 会把无答案题降为 incomplete/not_ready。需契约/Admission 支持 `answer_pending` 与 `explanation_pending`，并允许发布为“答案待补”状态（或仅 review-only）。
2. **历史题的生产履历修正**：是否允许对 63,137 道已 dry-run 复验通过的简化题，通过正式链路追加官方 Revision（保留旧 Revision，不删除）？
3. **验收 175 题**：是否允许重跑 OCR / 从归档找回 `qcore_six_subject_accept_01` 产物？
4. **D 原型提取器定位**：`deterministic-docx-extractor/1` 是否作为正式 DOCX 入口保留；若保留，需纳入 Preprocessing 正式模块与版本治理。
5. **121,856 个未进入 unit 的恢复顺序**：按 gate 原因与源文件格式分层处理（缺答案配对 > 图片选项契约 > DOCX 无 PDF > 扫描 OCR > 复合题）。

---

## 13. 局限与未验证项

1. 历史 Manifest 记录 SHA 与当前文件 0/78,537 匹配：只能确认“文件存在、Schema 一致”，无法证明当前字节即当时消费内容。
2. 简化题与 D 官方 run 的匹配按 `(paper, printed_number, question_numbers)`，存在重复题号碰撞风险；63,137/15,382 为近似值。
3. 验收 175 的 OCR 证据目录未找到（已查候选位置，未做全盘搜索）。
4. Content Audit 只有“admission 成功”推断，没有逐题审计产物；未对历史题做逐题 audit 重放。
5. 未对 78,537 道历史题逐题验证 Revision 内容与 PDF 原文（此前三科已做 L2，九科未做）。
6. 未重跑九科正式 OCR/reslice；本报告是**履历审计**，不是重新生产。

---

## 14. 证据索引

**审计产物（`Question Core/runs/grade10_exam_import_01/recon/`）**
- `provenance_index.jsonl`（109,646 行逐题路径）/ `provenance_index_summary.json`
- `provenance_audit_summary.json`（路径×学科×发布、Revision 深度、created_by 分布）
- `provenance_layer_counts.json`（原文件/Exam/Unit/Question/Revision 分层）
- `provenance_evidence_summary.json`（Manifest/SHA/Schema/包证据核验）
- `historical_official_revalidation.json`（63,137/18/15,382）
- `nine_subject_unit_audit.json`（231,336 unit 的 gate/进入/未进入）

**源证据**
- `remediation/historical_provenance.jsonl`（78,537 行）
- `arch_d_persist/out_all/run_summary.json`（5,484 卷 / 30,934 units）
- `arch_d_batch/out_full5/run_summary.json`（94,091 units）
- `artifacts/exams/<exam>/manifest.json` + `source.md`（历史路径）
- `arch_d_persist/<exam>/manifest.json` + `source.md` + `source.pdf`（D 路径）

**工具（`runs/grade10_exam_import_01/tools/`）**
- `build_provenance_index.py`、`verify_provenance_evidence.py`、`check_manifest_sha_full.py`、`summarize_provenance_audit.py`、`count_provenance_layers.py`、`intersect_official_revalidation.py`、`audit_nine_subject_units.py`、`diagnose_manifest_hash.py`、`diagnose_provenance_gaps.py`

**相关报告**
- `...-PART2-AUDIT.md`、`...-PART3-PROGRESS.md`、`...-STATUS.md`、`...-PRODUCTION-PLAN.md`、`...-DETAILED-REPORT.md`
