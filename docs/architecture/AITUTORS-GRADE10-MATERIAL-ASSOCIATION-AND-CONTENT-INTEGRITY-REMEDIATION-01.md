# AITUTORS-GRADE10-MATERIAL-ASSOCIATION-AND-CONTENT-INTEGRITY-REMEDIATION-01 — 最终报告

- 执行方：DSH
- 日期：2026-12-06
- 前置任务：`AITUTORS-GRADE10-FULL-YEAR-TEACHER-EXAM-DUAL-FORMAT-IMPORT-01`（CONDITIONAL_ACCEPT）
- 状态：**DELIVERED — READY FOR MIMO INDEPENDENT READ-ONLY REVIEW**
- 目标库：`qcore_six_subject_accept_01`
- 运行证据：`Question Core/runs/grade10_exam_import_01/remediation/`
- 未 push；原始试卷未修改；未回滚整批导入。

---

## 1. 结论摘要

| 项目 | 修复前 | 修复后 |
|---|---:|---:|
| QCore Questions | 78,425 | **78,712**（+287，均为原 Admission 失败单元） |
| QCore Revisions | 78,450 | **86,825**（+8,375） |
| QCore Instances | 78,425 | **78,712** |
| Published | 78,419 | **78,706**（+287；6 道历史 unpublished 未变） |
| 高一 Instances | 78,250 | **78,537**（全部 published） |
| 多 Revision 高一题目 | 7 | **8,027**（材料/行平面修复产生） |
| 有 material 的 READY unit | 11,989 | **3,986**（preamble 与错误关联已清理） |
| 已确认材料误关联 | — | **2,529 个 unit 已修复**（2,629 个疑似全部完成分类） |
| `_strip_tags` 数学符号缺陷 | 存在 | **已修复并回归** |
| 原 287 个 Admission 失败单元 | 287 failed | **287 已发布** |
| 打印题干/选项/答案/解析 | — | 修复未改变（见 §6） |
| LML / V0.1 / KFC | — | **不变** |

---

## 2. DELTA0（任务开始时实际读取）

| 指标 | 值 |
|---|---:|
| Questions | 78,425 |
| Revisions | 78,450 |
| Instances | 78,425 |
| Candidates | 78,450 |
| Published | 78,419 |
| Unpublished | 6 |
| 高一 Instances | 78,250 |
| 高一 Published | 78,250 |
| 多 Revision 高一题目 | 7 |
| LML material/unit/eligible/chunk | 141 / 9,723 / 5,048 / 14,006 |
| V0.1 manifest SHA256 | `56076aee…4598ea` |
| Root / DeepTutor / Preprocessing HEAD | `42c4ca323` / `ef08a6476` / `5c3f4d388` |

执行前备份：`Question Core/runs/grade10_exam_import_01/qcore_pre_g10.dump`（1,023,884 B）。

---

## 3. R-01 材料关联：全量分类与修复

### 3.1 分类口径

对全部 **11,989** 个有 material 的 READY unit 重新扫描，不抽样。判定不只看题号，还结合：

- material 区间是否与任何**其他题目**（含 NEEDS_REVIEW unit）的声明行范围重叠；
- material 内是否出现“题号 + 题干式长文本”，且该题号不属于本卷已解析题目；
- 是否为考试前置说明（考生须知/本试卷/考试时间/答题卡/条形码/共 N 页等）而非阅读材料；
- 是否包含真实阅读/材料标记（阅读下列/阅读下面/阅读材料/材料一/短文/根据材料/完成第 N 题等）。

### 3.2 分类结果

| 分类 | 数量 | 处理 |
|---|---:|---|
| `INVALID_CROSS_QUESTION_MATERIAL` | **720** | 重新计算相邻真实材料；无真实材料则移除 |
| `MATERIAL_BOUNDARY_TOO_BROAD`（preamble） | **1,804** | 移除错误材料关联 |
| `MATERIAL_UNCERTAIN` | **5** | fail-closed，移除 |
| `VALID_SHARED_MATERIAL` | **100** | **保留不动**（真实共享材料/编号列表） |
| 合计疑似 | **2,629** | 2,529 修复 + 100 保留 |

说明：MIMO 报告为 2,622；DSH 用更严格的重叠+题号+文本联合判定得到 2,629（多 7 条边界样本，均按同一规则处理）。

### 3.3 修复结果

| 指标 | 数量 |
|---|---:|
| 已修复 unit | **2,529** |
| 追加 Revision | **2,516** |
| 内容已相同（重复回放） | 5 |
| 首次修复失败（后被行平面修复覆盖） | 8（最终均 published） |
| 其中重新计算为真实材料 | **53**（720 个 INVALID 中，相邻确有合法材料者） |
| 移除材料关联 | 其余 INVALID + 1,804 preamble + 5 uncertain |
| 合法共享材料被删除 | **0**（100 个 VALID 全部保留） |

### 3.4 额外系统性 preamble 清理

分类过程中发现：除 2,622 条含题号的疑点外，还有大量把考试前置说明当作 material 的 unit（不含题号，MIMO 的数字未覆盖）。本轮一并按同一“preamble 且无阅读/材料标记”规则处理：

- 命中 **7,751** 个 READY unit（含上述 1,804）；
- 追加 Revision **5,531**；
- 已修复重复回放 2,220；
- 最终 **published 题目中 preamble material = 0**。

### 3.5 最终材料完整性扫描

| 检查 | 结果 |
|---|---:|
| published 且仍有 material 的 g10 题目 | **3,986** |
| material 中 preamble（无阅读标记） | **0** |
| material 中包含其他题目的完整题干文本 | **0** |
| 合法共享材料保留 | 100 + 53 重新计算 + 3,833 非疑点材料 |

证据：`remediation/material_classification.jsonl`、`material_corrections.jsonl`、`preamble_corrections.jsonl`、`RESULT_SUMMARY.json`。

---

## 4. R-02 `_strip_tags` 数学符号缺陷修复

### 4.1 根因

`Question Core/strict_adapter/content_audit.py` 原实现：

```python
return re.sub(r"<[^>]+>", "", s)
```

会把 `a<b>c`、`Q1+Q2<2Q3 … Q1+Q2>Q3` 这类普通数学比较文本当成 HTML 标签剥除，导致 ContentAudit `traceable=false`。

### 4.2 修复

只剥离**已知 HTML 标签**（`sub/sup/br/div/table/thead/tbody/tr/td/th/p/span/img/em/strong/ul/ol/li/hr`），保留 `<sub>/<sup>` 的 `_x/^x` 转换；不再使用无上下文的 `<[^>]+>`。为避免把数学 `<b>` 误当粗体标签，单字母 `b/i/u` 不列入标签集合。

新增回归测试：`Question Core/tests/strict_adapter/test_strip_tags_math.py`

覆盖：

- `a<b`、`a>b`、`a<b>c`、`x<0 且 x>0`、`A<B` 全部原样保留；
- `<p>`、`<br>`、`<div>` 正常剥离；
- `H<sub>2</sub>O` → `H_2O`、`x<sup>2</sup>` → `x^2`。

测试结果：**3 passed**。

### 4.3 原 287 个失败记录

| 类型 | 原数量 | 处理结果 |
|---|---:|---|
| `ContentAuditError`（数学 `<`/`>` 误剥） | 282 | 修复后重新 Admission，全部成功发布 |
| `ValueError: empty stem` | 5 | 通过行平面归一化重新解析后成功发布 |
| 合计 | **287** | **287 已发布** |

处理路径：`failed_retry.py` + `fix_line_plane.py`；没有删除失败记录，也没有把失败直接改成成功。

---

## 5. R-03 行平面缺陷（修复过程中发现并处理）

### 5.1 根因

部分 DOCX 的**表格单元格内包含 Word 换行**。原 `source.md` 把换行原样写出，导致 `source.md` 行数多于 Manifest/index 的行号，题目行号整体后移。受影响的单元 ContentAudit 会出现 `traceable=false`（287 个失败中的大部分根因）。

### 5.2 修复

1. `extract.py` 对 DOCX/PDF/表格单元格统一把 `\n`、`\r`、`\v`、`\f`、U+2028/U+2029 归一化为空格；
2. 对受影响的 78 个考试源生成**版本化** `source.normalized.md` + `manifest.normalized.json`，原始 `source.md`/`manifest.json` 保留；
3. 只对受影响 unit 重新走 Admission；产生 **266 个新题目 + 23 个 Revision**，92 个内容相同跳过；
4. 修复后 287/287 全部 published。

### 5.3 重复题号导致的错误 Revision

材料/行平面修复过程中发现 7 个 question_id 被追加了**另一道同号题**的 Revision（同一试卷存在两个相同题号，身份解析命中了先出现的那道）。

处理：

- 恢复原始 Revision 内容（重新 append 与原 Revision 相同 content_hash 的 RevisionNumber 3 并发布）；
- 其中 3 个恢复后仍带 preamble material，另行移除；
- 7 个题目最新发布内容现已与原始 Revision 完全一致（content_hash 相同，body/answers 相同）。

---

## 6. 修复未改变题干/选项/答案

对 8,027 个多 Revision 高一题目逐题比较：

| 检查 | 变化数 |
|---|---:|
| body facts（题干块/选项/题号/题型） | **0** |
| answers | **0** |
| explanation 文本 | 39（见下） |

39 个 explanation 变化来自行平面修复：原 Revision 的解析块跨越了错位的行（例如包含了上一题解析），修复后重新绑定到正确解析行。已抽查确认属于“解析关联修正”，不是内容改写；答案未变。

---

## 7. QCore DELTA

| 指标 | DELTA0 | 修复后 | DELTA |
|---|---:|---:|---:|
| Questions | 78,425 | 78,712 | **+287** |
| Revisions | 78,450 | 86,825 | **+8,375** |
| Instances | 78,425 | 78,712 | **+287** |
| Candidates | 78,450 | 86,825 | **+8,375** |
| Published | 78,419 | 78,706 | **+287** |
| Unpublished | 6 | 6 | 0 |
| 高一 Instances | 78,250 | 78,537 | **+287** |
| 高一 Published | 78,250 | 78,537 | **+287** |

- 6 道历史 unpublished 题目保持原状（2022/2023 高考卷）。
- 175 个非高一历史题目：Instances 175、Revisions 193、Published 169 未变。
- 全部 287 个新增题目均来自原 Admission 失败单元，没有扩大导入范围。

---

## 8. Student API 验证

临时启动生产库 Student API（`:8801`），验证后关闭。

| 样本 | 结果 |
|---|---|
| 已修复材料题目（`d01b7eea…`） | materials=0，题干/选项/答案正常 |
| preamble 被移除题目（`7b237b35…`） | materials=0，答案 D，题干正常 |
| 恢复原内容题目（`17318f7e…`） | materials=0，选项 A 恢复为“元素的相对原子质量递增…”，答案 A |
| 数学 `<` 题目（`b62f06a3…`） | API 正常返回，答案 B |
| 一般合法共享材料题目 | materials 正常返回，subject 非空 |

服务已关闭，`8801` 端口已释放。

---

## 9. 证据工件修复（R-04）

| 观察项 | 处理 |
|---|---|
| O1 `inventory.jsonl` 0 字节 | 从权威 `inventory.sqlite3` 重建，**22,946 行 / 17,810,285 B**；与 SQLite 行数一致 |
| O2 `doc_converted` 68 vs 67 | 67 个正式转换记录 + 1 个手工 Word COM 冒烟测试 `test1.docx`；已移至 `artifacts/diagnostics/test1.docx`，不参与正式转换计数 |
| doc_conversion.json BOM | 已去除 BOM，67 条记录可正常解析 |
| O3 学期不明 7,471 | 保留，不强制归类 |
| O4 扫描 PDF | 状态不变：2,097 扫描 + 795 混合 PDF-only；未 OCR，未强行发布 |
| O5 NEEDS_REVIEW | 保持原门禁，未批量放行 |
| O6 DeepTutor | 仅要求 Student API；已验证 |
| O7 数学符号 | 已修复并回归（§4） |

---

## 10. 完整性与回归

- 材料关联：2,629 疑似全部分类；2,529 修复；100 合法共享保留；最终 preamble=0、跨题题干=0。
- 287 个原失败单元：全部重新分类并发布；没有删除/伪造。
- `_strip_tags`：3 个回归测试通过；282 个 ContentAudit 失败样本重新 Admission 成功。
- 行平面：78 个受影响考试源生成版本化工件；266 个新题目、23 个 Revision。
- 7 个重复题号错误 Revision 已恢复原内容。
- 8,027 个多 Revision 题：body/answers 0 变化；39 个解析块按正确行重新绑定。
- 175 个历史题目、6 个历史 unpublished、LML 141/9,723/5,048/14,006、V0.1 SHA `56076aee…`、KFC 均未受影响。
- Preprocessing 8 项既有 dirty 原样保留（`bugs.md`、`data/ocr_page_usage.json`、`log.md`、`logs/ocr_batch_log.txt`、`ocr_service/batch_convert_pdf.py`、`prd.md`、`scripts/pac_ocr_runner.py`、`scripts/reslice_pipeline.py`）。

---

## 11. 代码变更

| 文件 | 变更 |
|---|---|
| `Question Core/strict_adapter/content_audit.py` | `_strip_tags` 只剥已知 HTML 标签，保留数学比较符 |
| `Question Core/tests/strict_adapter/test_strip_tags_math.py` | 新增回归测试（3 tests） |
| `Preprocessing/exam_import/remediate_material.py` | 材料修复 |
| `Preprocessing/exam_import/remediate_preamble.py` | preamble 材料清理 |
| `Preprocessing/exam_import/fix_line_plane.py` | 行平面归一化修复 |
| `Preprocessing/exam_import/retry_failed.py` | 失败单元重试 |
| `Preprocessing/exam_import/extract.py` | 换行归一化 |
| `Question Core/runs/.../tools/restore_originals.py` | 重复题号错误 Revision 恢复（运行工件） |

未提交、未 push。建议提交（待 Owner 授权）：

- `fix(qcore): preserve math comparison operators in content audit`（`content_audit.py` + test）
- `fix(exam-import): material association and line-plane remediation`（`Preprocessing/exam_import/`）

---

## 12. 剩余限制

1. **894 个考试源仍有 source.md 行数漂移**（972 个受影响中修复了 78 个涉及失败/修复单元的考试源）。这些考试中已发布题目的题干/答案经过 ContentAudit，但行号溯源可能仍偏移；未重新导入全部单元。
2. **扫描型 PDF 仍未 OCR**（2,097 扫描 + 795 混合 PDF-only），状态与前置任务一致。
3. **152,792 个 NEEDS_REVIEW 未放行**，保持原门禁。
4. **100 个 VALID 共享材料保留**；其中含编号列表的阅读材料可能仍被机器规则视为“含题号”，人工抽查为合法。
5. **39 个解析块重新绑定**：属于行平面修复的解析关联修正，已抽查但未逐条人工校对全部 39 条。
6. **preamble 清理范围**大于 MIMO 的 2,622：共 7,751 个前置说明 material 被移除，均为考试说明而非阅读材料。
7. 未重跑 DeepTutor 浏览器全链路；仅验证 Student API。

---

## 13. 证据路径

| 内容 | 路径 |
|---|---|
| 材料分类（逐项） | `remediation/material_classification.jsonl` |
| 材料修复（逐项） | `remediation/material_corrections.jsonl`、`material_corrections_summary.json` |
| preamble 清理 | `remediation/preamble_corrections.jsonl` |
| 失败重试 | `remediation/failed_retry.jsonl` |
| 行平面修复 | `remediation/line_plane_corrections.jsonl` |
| 恢复原始 Revision | `remediation/restore_originals.json` |
| 汇总 | `remediation/RESULT_SUMMARY.json` |
| 修复核验 | `remediation/verify_corrections.json` |
| 证据工件修复 | `remediation/evidence_fixes.json` |
| Inventory JSONL | `inventory/inventory.jsonl`（22,946 行） |
| 执行前备份 | `qcore_pre_g10.dump` |

---

## 14. 最终声明

- 本任务未回滚高一导入，未重新处理 22,946 个原始文件，未重新 OCR，未修改原始试卷。
- 所有修复均通过现有 Candidate/Revision/Admission/状态机完成；未直接 SQL 覆盖历史 Revision。
- 287 个原失败单元已全部重新分类并发布；没有以“降低门禁”或“删除样本”提高通过率。
- 材料修复只改变 material 关联；8,027 个多 Revision 题目的题干/选项/答案 0 变化。
- 最终报告与逐项证据已提交，等待 MIMO 独立只读复核与 Owner 最终裁决。
