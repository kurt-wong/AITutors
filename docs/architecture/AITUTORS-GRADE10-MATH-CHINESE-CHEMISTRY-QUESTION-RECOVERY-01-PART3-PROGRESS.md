# AITUTORS-GRADE10-MATH-CHINESE-CHEMISTRY-QUESTION-RECOVERY-01 — Part 3 进展（非选择题正式通道）

- 日期：2026-12-07
- 状态：原型验证通过；全量 clean 子集 dry-run 进行中
- 约束：未写生产库、未 commit、未重启服务

---

## 1. 正式通道原型

输入：`Preprocessing/exam_import` 的 canonical lines（`artifacts/exams/<id>/source.md`）+ 该卷 manifest units。
输出：正式 schema 包（`source.md` + `source.pdf` + `manifest.json`，含 `units/image_assets/annotation_meta/source_content_sha256/identity_version`）。

转换规则（fail-closed，只做结构映射，不改内容）：

| 正式字段 | 来源 |
|---|---|
| `stem_lines / questions_lines` | exam-import unit 行区（单区间） |
| `answer_lines` | answer 区头部（若 explanation 从区间内开始，则截到 explanation 前一行） |
| `explanation_lines` | `segment.segment()` 的 `explanation_lines`（exam-import unit manifest 未持久化该字段，必须从同一 segment 产物取） |
| `answers[]` | exam-import `answers`（slot_id / value_text / status=resolved） |
| `original_question_type` | `fill_blank → fill_in`、`short_answer → short_answer`、`essay → essay` |
| `materials/sub_questions/figures` | 空（本批只处理 standalone 非选择题） |
| `image_assets` | 空（本批只处理无图/无表 unit） |

原型工具：`Question Core/runs/grade10_exam_import_01/tools/build_nonchoice_official_probe.py`

---

## 2. 抽样结果（18 卷 / 72 units）

| 指标 | 结果 |
|---|---|
| mapped | 72 |
| admitted | 72 |
| completeness | 72 complete |
| map_failed / admit_failed | 0 / 0 |
| ocr_source_defect | 0 |

抽检化学 Q22（fill_in）映射：stem 94–104、answer 320–323、explanation 324–337 均与 canonical source 一致；解析区完整进入 `explanation_blocks`（含【分析】【小问N详解】）。

证据：`arch_nc_probe/out/run_summary.json`（run `nc-probe-02`）、`arch_nc_probe/<exam_id>/manifest.json`。

---

## 3. clean 子集全量构建

筛选条件（严格）：
- 未发布、非选择题（fill_blank / short_answer / essay）
- 答案全为 resolved 且为**非字母文本**（排除 `C`、`ABC` 这类，避免把选项解析失败的选择题误判为非选择）
- unit 源行区间内无 `<img>` / `![]` / `<table>`
- stem 内无 `A.`/`B.`/`C.`/`D.` 形式选项行
- *lines 均为单区间
- DOCX 且配对 PDF 存在

结果：**1,443 卷 / 7,147 units**（数学 899 卷、语文 217 卷、化学 327 卷）。

全量 dry-run（`arch_nc_probe/out_full3/run_summary.json`，run `nc-probe-full3`，已含页脚溯源修复）：

| 指标 | 结果 |
|---|---:|
| papers | 1,439 |
| units_in | 7,006 |
| mapped | 7,006 |
| admitted | **6,994（99.83% of mapped）** |
| admit_failed | 12（0.17%） |
| map_failed | 0 |
| ocr_source_defect | 7 卷（27 units 未进入） |
| 分科 admitted | 数学 4,640 / 化学 1,393 / 语文 961 |

失败原因（均为 fail-closed 正确拦截，保持 pending）：
- `F: declared unit lines not covered`（10 例）：声明行域内有非空行未被任何内容块承载（文本丢失风险），不放宽。
- `D: empty text block in stem[0]`（2 例）：空题干块。

修复记录：
- 第一轮全量 dry-run 的 109 个 `map_failed` 全部由 `stem_lines=[170,169]` 这类空题干/反向区间造成；已在候选选取阶段显式排除，不静默规范化。
- 116 个 `admit_failed` 中 99 个是 `C: traceable=false`：Mapper 按 AF2-E 剔除页脚行（`第N页/共M页` 等），但 Content Audit 仍用含页脚的原始源行比对。已在 `content_audit._traceable` 按同一 `_FOOTER_RE` 口径剔除页脚行后再比对（不改变正文、不放松其他规则），并补 3 条回归测试；修复后 C 类失败归零。

隔离库持久化 + 发布验证（全量 clean 子集，`qcore_g10_pilot_01`，非生产）：

| 指标 | 结果 |
|---|---:|
| papers | 1,439 |
| units_in | 7,006 |
| mapped / admitted | 7,006 / 6,994 |
| persist_committed | 6,810 |
| persist_skipped_duplicate | 182（此前 subset40 已入库） |
| persist_revision_added | 2 |
| publish（按 paper 集合） | 7,554 命中 → 7,550 published，4 个 NOT_READY 被状态机正确拒绝 |
| 分科 published | 数学 4,802 / 化学 1,787 / 语文 961 |
| Student API 读取 | `build_student_detail` 正常：subject/题干/答案/explanation_blocks 均可见 |

证据：`arch_nc_probe/out_persist_all/run_summary.json`、`arch_nc_probe/out_persist_all/papers/<exam>/readback.json`、`tools/publish_nc_pilot.py`、`tools/verify_nc_published.py`。

---

## 4. 非选择题未发布部分的真实结构（重要）

对三科未发布非选择题（54,883 units）逐 unit 检查（`recon/nonchoice_feasibility.json`）：

| 形态 | 数学 | 语文 | 化学 | 合计 |
|---|---:|---:|---:|---:|
| 答案为空（无法发布，缺答案） | 20,321 | 6,084 | 6,471 | **32,876** |
| 答案为字母（疑似选择题误判/选项未解析） | 9,551 | 1,123 | 3,164 | **13,838** |
| 答案为文本且无图/表/选项混入（本批 clean 候选） | 5,199 | 1,051 | 1,584 | **7,834** |
| stem 内含选项标签（疑似选择题误判） | 11,297 | 1,434 | 3,694 | 16,425 |

结论：
1. **约 32,876 道非选择题没有答案**——不能通过「重跑 Admission」解决，必须先补答案提取/答案配对；这批应保持 pending，不得发布无答案题。
2. **约 13,838 道答案为字母**——大概率是选项解析失败的选择题，不是非选择题；应修复选项解析后按选择题走正式通道，而不是强行转 fill_in。
3. 本批 clean 7,834 道是当前可立即验证恢复能力的子集；全量 dry-run 用于测量 admission 通过率与剩余失败类型。

### 4.1 无答案 32,711 的进一步拆分（`recon/no_answer_split.json`）

| 情况 | 数量 |
|---|---:|
| 所在卷 canonical 文本含答案/解析标记（【答案】/参考答案/故选/【解析】） | 28,972 |
| 所在卷完全没有答案标记（需教师版配对） | 3,739 |
| unit 编号出现在答案样式行（强证据：答案存在但未绑定） | 9,676 |

抽样（`g10-数学-00060a462af4df` Q22）显示：答案区为
`22．` → `【分析】…` → `y =` → `故答案为：` → `6 .`，
答案值 `6` 在 `故答案为：` 的下一行，seg 的 `answer_lines` 只到 499 行、`answer` 为空。即**答案跨行/公式分片导致绑定失败**，不是源文缺答案。该类属可修复的 segment 缺陷，修复后才能把这 2.9 万道题纳入正式通道。

### 4.2 答案形状盘点（`recon/empty_answer_shapes.json`）

对 32,711 道无答案非选择题：

| 形状 | 合计 | 说明 |
|---|---:|---|
| 答案解析区首部（第一个【解析/分析/详解】之前）有答案文本 | **21,440** | 可确定性绑定；数学 15,783 / 语文 1,734 / 化学 3,923 |
| 其中多槽（（1）（2）…） | 9,040 | 需逐槽非空，否则 fail-closed |
| 无 answer_lines（答案区未定位） | 6,616 | 需修答案区定位 |
| answer_lines 存在但无解析标记 | 4,647 | 需其他绑定规则 |
| 仅解析无答案文本 | 8 | 源文无答案 |

### 4.3 答案绑定原型（fail-closed）

规则：只接受“答案解析区首部、第一解析标记之前”的答案文本；多槽按 `（n）` 切分，任一槽为空或含无意义标点即放弃（unit 保持 pending）；去掉题号前缀但保留题号行内的首个槽；无可归属的槽前导文本一律放弃。答案 `evidence_lines` 仍指向答案区。

覆盖变化：clean 集合从 1,439 卷 / 7,033 units 扩展到 **2,912 卷 / 14,700 units**（多解锁 1,473 卷 / 7,667 units）。
样本 30 卷 / 172 units dry-run：mapped 172 / admitted 172 / fail 0。

全量 dry-run（`arch_nc_probe/out_bind_full/run_summary.json`，run `nc-bind-full`）：

| 指标 | 结果 |
|---|---:|
| papers | 2,912 |
| units_in | 14,606（16 卷 OCR 门，94 units 未进入） |
| mapped | 14,606 |
| **admitted** | **14,591（99.90%）** |
| admit_failed | 15（全部 F 行未覆盖，其中 2 例同时 D 空题干；fail-closed） |
| map_failed | 0 |

对比：未启用答案绑定时 6,994 admitted；启用后 **14,591**（+7,597）。

保真修正（2026-12-07 晚）：pilot 已发布批 L2 抽检发现 35 条 answer_fail，追查为“无解析标记的整块解答文本被当作答案绑定”。规则收紧为：
1. 解析标记识别扩展到 `【小问N详解】` 等变体（`【[^】]{0,8}(解析|详解|分析|点睛|考点|解答)】`）；
2. 无解析标记时只接受 **≤80 字符且不含解答关键词** 的短文本，其余保持 pending；
3. 多槽答案仍要求每槽非空。

收紧后重跑：3,361 卷 / 21,715 units；dry-run **admitted 21,518（99.6%）**，87 fail-closed，16 卷 OCR 门（见 §7 覆盖表）。这是**保真优先**的结果：中文恢复数下降，是因为旧规则把解答段落绑成了答案。

PDF 文本卷上游污染：`exam-import segment` 在 PDF 文本上会把整块（含 `【分析】`）当作答案，导致 **881 条**答案值含解析标记。Builder 已拒绝这类 manifest answers（含解析标记即不信任），改为从答案区首部重新绑定；重建后污染答案为 **0**，21,707 units。

同步与复检：persist bind3（修正 Revision 871）+ persist mark（新增 1,059、修订 34）；随后按 persist run 的 **question_id 精确同步** pilot：**published 22,593 / NOT_READY 2 / unpublished 168 / withdrawn 4,647**。按“最新 published revision”重跑 L2：

| 来源 | 题数 | 文本块 | 块不可溯源 | 答案不可溯源 | 图片答案 |
|---|---:|---:|---:|---:|---:|
| 数学 DOCX | 14,119 | 31,036 | 0 | 12 | 0 |
| 数学 PDF | 1,846 | 4,902 | 0 | 0 | 0 |
| 语文 DOCX | 1,995 | 4,346 | 0 | 1 | 0 |
| 语文 PDF | 542 | 2,327 | 0 | 1 | 0 |
| 化学 DOCX | 3,322 | 8,997 | 1 | 6 | 1 |
| 化学 PDF | 769 | 4,127 | 0 | 5 | 0 |
| **合计** | **22,593** | **55,735** | **1** | **25** | **1** |

旧口径 259/104/35 条 answer_fail 已消除；剩余 25 条 answer_fail / 1 条 block_fail 属页脚/公式归一化与个别边界形态，已记录。

答案嵌入解析（`故答案为：`）：对答案区首部为空、且整块只出现一次 `故答案为[:：]` 的 unit，取标记后同行（或下一行）的值（≤120 字符、不含解析标记）。构建 **3,558 卷 / 22,792 units**；dry-run **admitted 22,595（99.6%）**、87 fail-closed、16 卷 OCR 门。
静态 L2（包内答案必须能在 source.md 中定位）：DOCX 答案 19,621 条 / 不可定位 20；PDF 3,213 条 / 不可定位 6；含解析标记答案 **0** 条。

多标记扩展：同一答案块出现多次 `故答案为：` 时，按出现顺序逐标记取“首个非空同行/下一行”为独立槽值（全部可用才接受，否则退回短答案规则）。构建 **3,586 卷 / 22,915 units**；dry-run **admitted 22,718（99.6%）**（+123）。静态 L2：DOCX 答案 20,171 / 不可定位 20；PDF 3,221 / 不可定位 6；含解析标记答案 0。

答案声明值的契约对齐：答案绑定的多槽值必须以**空格连接**写入 `answer_evidence.value`（契约 `fill_blank` 的 declared-value 比对是“有序槽值空格拼接全等”）；用分号连接会被判 `declared_answer_not_fully_represented` 而降为 incomplete。修正后复跑，339 个此前 NOT_READY 的 unit 全部映射为 `complete`（`tools/verify_notready_fix.py`）。

隔离库持久化/发布（pilot，非生产）：
- persist：新增 7,597，跳过重复 6,994（同一 identity 且 content hash 未变）。
- publish：paper 集合内 15,358 published（含此前 pilot 行）；本轮 14,250 published + 339 not_ready。
- 339 not_ready 的原因：首次 persist 用的是分号连接声明值，revision 已写成 incomplete；修正后 mapping 为 complete，但 executor 对“同一 identity + 同一 content hash”执行 `skipped_duplicate`，不会追加修正 Revision（`ingest.py:146`）。这是**既有幂等/修订追加机制的限制**，不是映射错误；在全新库或生产首次导入时不会出现。是否补“同内容、仅声明/完整性修正”的 Revision 追加通道，需 Owner 决策。

### 4.4 选项解析恢复（字母答案的“非选择题”）

盘点：13,020 道字母答案的“非选择题”stem 内带 A–D 选项；其中 10,820 为同行内联。样本显示多数选项为**图片占位**（`A． B． C． D．` 无文本），无法按文本恢复，必须跳过。

恢复规则（fail-closed）：
- stem 内必须出现有序 A–D 四个标签；
- 用与 Mapper 相同的 `extract_options` 解析，四个选项必须都有非空文本，否则放弃；
- 从 stem 中切出选项行区；按答案字母数决定 `single_choice` / `multiple_choice`；
- 生成正式 `options[]`（label/start_line/end_line），供 Mapper 逐项映射。

结果：恢复 **348** 道文本选项选择题；全量 clean 集合到 **2,936 卷 / 15,067 units**。
全量 dry-run（`out_opt_full`）：units_in 14,971 / mapped 14,971 / **admitted 14,939（99.79%）**；32 fail-closed（B 选项覆盖 17、F 行未覆盖 15、D 空题干 2）；17 卷 OCR 门。

**重要发现**：生产库中 **29,799 道已发布选择题的 Revision 没有 OptionItem**，选项以图片形式在 stem 中（分科：化学 8,157、物理 5,640、地理 3,938、历史 3,912、生物 3,268、数学 1,977、政治 1,593、英语 1,166、语文 148）。不是文本丢失，但学生端无法逐项选择；现有契约没有“图片选项”表达。已记入 Part 2 §6（已发布保真核验），待 Owner 决策。

### 4.5 文本型 PDF 通道

同一正式 Manifest 生成器扩展到 **PDF-only 文本卷**（source.md 用 exam-import 的 PDF 文本层 canonical text，source.pdf 用原 PDF；扫描卷因无文本层不进入）：

- 构建：DOCX 2,936 卷 / 15,067 units；PDF 412 卷 / 3,468 units；合计 3,348 卷 / 18,535 units。
- 全量 dry-run（`out_pdf_full`）：units_in 18,439 / mapped 18,439 / **admitted 18,335（99.44%）**；
  104 fail-closed（B 选项覆盖 85、F 行未覆盖 15、C 溯源 4、D 空题干 2）；17 卷 OCR 门（96 units 未进入）。
- PDF 通道净增 admitted 约 3,396（对比 14,939）。

B 类 85 例主要来自“恢复的选择题”逐选项行区与 Mapper 切分的边界差（多行选项尾部/空行），属可收紧的规格生成问题，保持 pending 不放宽。

隔离库持久化（PDF+选项批）：新增 3,744，跳过重复 14,591，累计 **18,335** committed（pilot）。
B 类根因已定位：stem 内残留上一题的 `A.  B.  C.  D.` 纯标签行被误当作选项起点。修复：拒绝「同行多标签且去掉标签后无有效字符」的候选行，并跳过 A–D 之间出现新题号行的候选组（样例 `g10-化学-0e7dbf2ef49155` Q3 起点由 13 修正为 15）。重建后 3,351 卷 / 18,551 units；dry-run（`out_pdf_full2`）：units_in 18,456 / mapped 18,456 / **admitted 18,366（99.51%）**；90 fail-closed（B 71、F 15、C 4、D 2）；16 卷 OCR 门。B 类由 85 降到 71、admitted +31。

---

## 5. 下一步

1. 决策：是否为“同内容、仅声明/完整性修正”增加 Revision 追加通道（当前 executor 按 content hash 跳过）。
2. 继续收紧恢复选择题的逐选项行区（B 类已由 85 降到 71，仍 pending）。
3. 扩展：复合题/图片/表格 → 扫描 PDF 正式 OCR → DOCX 无 PDF → DOC → 图片选项表达（待 Owner）。
4. 生产重导仍待 Owner 授权，且需先隔离库全量通过 + 抽样比对。

## 6. 证据

- `Question Core/runs/grade10_exam_import_01/arch_nc_probe/papers.json`（3,348 卷 / 18,535 units）
- `.../arch_nc_probe/out_full3/run_summary.json`（无答案绑定：admitted 6,994）
- `.../arch_nc_probe/out_bind_full/run_summary.json`（答案绑定：admitted 14,591）
- `.../arch_nc_probe/out_opt_full/run_summary.json`（选项恢复：admitted 14,939）
- `.../arch_nc_probe/out_pdf_full/run_summary.json`（含 PDF 文本：admitted 18,335）
- `.../arch_nc_probe/out_bind2_full/run_summary.json`（答案标记扩展 + 保真收紧：admitted 21,518）
- `.../recon/recovered_fidelity.json`（pilot 已发布恢复批 L2：block_fail 1、answer_fail 25、image_answer 1）
- `.../recon/pending_reason_detail.json`（仍 pending 非选择题的内部原因）
- `.../arch_nc_probe/out_persist_bind/run_summary.json`、`.../out_persist_bind2/run_summary.json`
- `.../recon/nonchoice_feasibility.json`、`.../recon/no_answer_split.json`、`.../recon/empty_answer_shapes.json`、`.../recon/recovery_coverage.json`
- `.../tools/build_nonchoice_official_probe.py`、`.../tools/publish_nc_pilot.py`、`.../tools/verify_nc_published.py`、`.../tools/verify_notready_fix.py`、`.../tools/compute_recovery_coverage.py`

## 7. 恢复覆盖（103,408 unit 口径）

`recon/recovery_coverage.json`：把每题归入「生产已发布 / 正式链恢复（隔离库）/ 仍 pending（按主因）」。

| 科目 | 总数 | 生产已发布 | 正式链恢复 | 仍 pending |
|---|---:|---:|---:|---:|
| 数学 | 45,325 | 7,020 | 15,997 | 22,308 |
| 语文 | 18,668 | 7,271 | 2,566 | 8,831 |
| 化学 | 39,415 | 21,947 | 4,216 | 13,252 |
| **合计** | **103,408** | **36,238** | **22,779** | **44,391** |

（最新 dry-run admitted 22,718；pilot 已同步到上一版 22,593，本批 +123 待 sync。）

仍 pending 的 44,391 按主因：

| 主因 | 数量 |
|---|---:|
| 非选择题未绑定答案（fill_blank 10,779 / short_answer 6,530 / essay 246） | 17,555 |
| 无 gated unit 的非选择题 | 8,001 |
| 纯 PDF 且未覆盖（扫描/无答案/混合） | 7,982 |
| 无 gated unit 的选择题 | 4,608 |
| 选项解析失败/被过滤的选择题 | 3,998 |
| DOCX 无配对 PDF | 1,619 |
| DOC | 361 |
| admitted 但 incomplete | 155 |
| OCR 截断门 | 110 |
| Content Audit C | 2 |

结论：三科已有 **59,017 / 103,408（57.1%）** 处于“生产已发布或正式链恢复”；剩余 pending 全部有明确主因与证据，无静默丢弃。

## 8. 仍 pending 非选择题的内部原因（`recon/pending_reason_detail.json`）

| 原因 | 数量 | 说明 |
|---|---:|---|
| `letter_answer` | 12,178 | 字母答案，实为选择题；选项为图片/无法解析，被选择题通道挡住 |
| `no_answer_lines` | 6,572 | segment 未定位到答案区 |
| `no_marker_solution_or_short` | 3,489 | 无解析标记且为长解答/带解答关键词，按 fail-closed 不绑定 |
| `head_empty_multiple_markers` | 2,730 | 多个解析标记、首标记前无答案文本 |
| `head_empty_marker_value_missing` | 2,673 | 单次 `故答案为：` 但值缺失/超长/含解析标记 |
| `head_present_unexpected_pending` | 1,495 | 首部有文本但仍 pending（多为 stem 内含 A–D 选项标记，按非选择题 fail-closed） |
| `slot_ok_unexpected_pending` | 1,288 | 多槽可切分但仍 pending（同上原因） |
| `slot_empty` | 1,006 | 多槽中至少一槽为空 |
| `manifest_answer_unexpected_pending` | 527 | manifest 答案可用但仍 pending（stem 含选项标记） |
| `slot_preamble_unattributable` | 73 | 首个（n）前有无归属文本 |
| `manifest_answer_contaminated` | 34 | 答案含解析标记（已按 fail-closed 拒绝） |
| `marker_without_expl` | 4 | 仅有 `故答案为` 无解析标记但值不可用 |

结论：剩余非选择题中，12,178 属“选择题误判 + 图片选项”问题（与已发布 29,799 的图片选项缺口同源）；6,572 属答案区未定位；其余为安全规则下的 fail-closed。继续提升需要图片选项契约或更强的答案区定位，而非放宽门禁。

### 8.1 答案可得性上限（`tools/survey_answer_section_fallback.py`）

对“无 answer_lines”的 pending 非选择题逐卷检查是否存在答案区：

| 情况 | 数量 |
|---|---:|
| 所在卷**完全没有答案区**（需教师版配对） | 4,081 |
| 有答案区但 segment 未绑定 | 2,491 |
| 其中：按题号能唯一定位答案块 | 750 |
| 其中：块内含解析标记（可绑首部） | 259 |
| 其中：块内含 `故答案为` | 21 |
| 其中：块内无标记（需更强规则） | 470 |

结论：答案源缺失是部分非选择题的硬上限——**4,081 道所在卷根本没有答案区**，只能配对教师版；有答案区的 2,491 道里约 750 道可按题号唯一定位，其中约 280 道有确定性绑定条件。
