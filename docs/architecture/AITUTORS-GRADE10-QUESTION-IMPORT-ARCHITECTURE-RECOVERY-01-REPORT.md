# AITUTORS-GRADE10-QUESTION-IMPORT-ARCHITECTURE-RECOVERY-AND-DELIVERY-01 — 完整任务报告

- 日期：2026-12-07
- 状态：**部分交付；DOCX 已持久化；PDF-only OCR 修复输出路径后重启；2 条 explanation 已记录、暂停修复**
- 生产库：`qcore_six_subject_accept_01`

---

## 1. 执行摘要

| 项目 | 结果 |
|---|---|
| A 定向收口 | 完成：Published material 3,678（全库）/3,637（g10）；Preamble 0；多 Revision 题 body/answers 变化 0 |
| B1 代码审计 | 完成：正式链路、DOC/DOCX 入口缺口、简化 Manifest 差异已查清 |
| B2/B3 正式链路 | DOCX 选择题/图片/表格/填空/复合/简答均通过正式 `generic_executor`；PDF 文本与 PDF 图片有试点 |
| C 历史来源 | 78,537 行来源索引，标记 `HISTORICAL_NONSTANDARD_MANIFEST` |
| D 重评估 | 全量 DOCX 配对：30,934 个原 NEEDS_REVIEW 通过 admission 并已持久化；其中 30,449 已发布；485 条 incomplete 隐藏；2 条 explanation 已记录未修 |
| PDF-only | 首轮 OCR 因输出目录 ACL 全失败；已改到可写目录并重跑，单卷 7 页 OCR 验证成功；3,681 个源批次重启中 |
| 原始/历史数据 | 未修改原始文件；未回滚 78,537 已发布高一题；未 commit、未 push |

## 2. 生产库变化

| 指标 | 任务前 | 当前 |
|---|---:|---:|
| Questions | 78,712 | **109,646** |
| Revisions | 90,783 | **121,717** |
| Published | 78,706 | **109,155** |
| Unpublished | 6 | **491** |

491 = 485 条新增 incomplete（保留隐藏）+ 6 条历史 unpublished。

新增已发布：**30,449**（30,416 全量持久化 + 33 条 5 卷测试）。

备份：

- `qcore_pre_docx_persist.dump`（约 190 MB）
- `qcore_pre_withdraw_485.dump`（约 277 MB）

## 3. 工作包 A：定向收口

### A1 Preamble

- 行级重检 3,955 个已发布 material 单元；
- 纯 Preamble 删除；混合材料仅裁剪头/尾；
- 中间 Preamble 用 `material_skip_lines` 跳过 Material blocks；
- Revision 增量 **3,958**（DB 实测：86,825 → 90,783）；可复算工件覆盖 1,484（首轮）+ 2,451（次轮）= **3,935**，另 23 为测试/重复写入；
- `preamble_trim.jsonl` 仅保留末轮 2,451 个 qid（4,902 行 = 每 qid 的 `interior_fixed` + `ok` 两条），`preamble_trim_summary.json` 也是末轮 2,451，不是累计总数；
- 最终：Published 且有 material **3,678（全库）/ 3,637（g10）**；g10 以外的 41 条为历史题；仍含 Preamble 行 **0**；
- 11,985 个多 Revision 题 body/answers 变化 **0**。

### A2 统计修正

| 项目 | 修正 |
|---|---|
| Candidates | **78,737**（原报告 86,825 是 Revisions） |
| Published material | 3,678（全库）/3,637（g10）；41 条为历史题 |
| Explanation changes | 39（全部多 Revision）/ 22（material 子集），口径不同 |
| 287 条发布 | retry + line-plane + 直接修复组合；`retry_failed.py` 第二次对已存在题 continue，结果文件为空 |
| Restore 7 题 | 最新 Published content_hash 与原始 Revision 1 一致 |
| INVALID residual | 53 条合法相邻材料保留并记录 |

### A3 数学符号

`content_audit._strip_tags` 只剥已知 HTML 标签，保留 `a<b`、`a<b>c`、`x<0`；`test_strip_tags_math.py` 3 passed。

## 4. 工作包 B1：代码审计

报告：`AITUTORS-GRADE10-QUESTION-IMPORT-ARCHITECTURE-RECOVERY-01-B1-AUDIT.md`

结论：

- 正式链路：OCR → `reslice_pipeline.py` 正式 Manifest → `generic_executor` → mapper → admission → persist；
- 正式 Manifest 字段：`units/image_assets/source_content_sha256/annotation_meta/identity_version/...`；
- unit 契约支持 materials/sub_questions/figures/grouping_statements/answer_evidence/answers；
- DOC/DOCX 在正式链路中无入口；
- `exam-import-manifest/1` 只复用 Admission 后半段，缺 image_assets、图片/表格引用、sub_questions、answer_evidence 等。

## 5. B2/B3：正式链路实现与验证

已验证：

| 形态 | 结果 |
|---|---|
| DOCX 选择题 | mapped/admitted |
| DOCX 图片题 | Revision 含 Asset |
| DOCX 表格题 | Revision 含 TableBlock |
| DOCX 填空/多空 | mapped/admitted |
| DOCX 复合题/13 小问 | Revision 含 14 bodies |
| DOCX 简答 | mapped/admitted |
| PDF 文本 | mapped/admitted 试点 |
| PDF 图片/公式图 | PyMuPDF text/image block → image_assets → Asset 试点 |

修复的映射问题：

- `multi_choice → multiple_choice`、`fill_blank → fill_in`；
- 重复多选标签降级 `fill_in`，不静默去重；
- 多空答案拆分；
- 空/截断 HTML 表格补占位/闭合；
- 页脚剔除；
- 反向行区间规范化；
- 英语听力单行题干/选项行覆盖；
- 重复 unit_id 去重。

## 6. 工作包 C：历史来源

`remediation/historical_provenance.jsonl`：**78,537 行**

含 question_id/revision_id/原始路径/SHA256/格式（DOCX 71,459、PDF 6,589、DOC 489）/历史 Manifest 路径与 SHA/发布状态；`manifest_schema=exam-import-manifest/1`，`provenance_class=HISTORICAL_NONSTANDARD_MANIFEST`。未改 QCore schema、未重导。

## 7. 工作包 D：DOCX 重评估与持久化

### 7.1 重评估

全量 DOCX（有配对 PDF）正式包：

```text
papers=7,197
units=94,091
mapped=94,091  map_failed=0
admitted=94,071
原 NEEDS_REVIEW=30,936
admitted=30,934（99.99%）
未回收=2（explanation traceability）
```

30,934 占 152,792 的 **20.2%**。

### 7.2 持久化

只持久化“原 NEEDS_REVIEW 且 admission 通过”的过滤包（不重复写入 63k 已发布 gated 题）：

```text
过滤后：5,484 卷 / 30,934 units
mapped=30,934 / admitted=30,934
persist_committed=30,901
persist_skipped_duplicate=33
```

发布：

- 30,449 条新增已发布；
- 485 条新增为 `not_ready / incomplete / unpublished`，按 Owner 决策 **保留隐藏，不处理**。

### 7.3 未回收 2 条

已记录到 `remediation/explanation_traceability_issues.json`：

- 化学 Q38：详解内图片 line 580；原区间 576-588；报 `traceable=false on explanation[2] L581-588`；
- 数学 Q3：原区间 88-93；报 `traceable=false on explanation[0] L88-93`。

Mapper 已做最小多区间扩展（`explanation_lines=[[a,b],[c,d]]`），但仍有消费点把 `explanation_lines[0]` 当整数，报：

```text
TypeError: '<' not supported between instances of 'list' and 'int'
```

按 Owner 决策：**暂停修复，累计同类型问题后集中解决**；两条未入库、未删除图片、未关闭 traceability。

## 8. PDF-only OCR 批次

### 8.1 首轮失败（已确认）

- 首轮批次实际结束为：

```text
done ok=0 fail=3681
```

- 失败原因不是 PDF 内容，而是输出/日志路径权限：
  - `Preprocessing/logs/ocr_batch_log.txt`：`PermissionError: [Errno 13]`
  - `Preprocessing/Ocr-markdown/grade10-pdf-only/<subject>`：`PermissionError: [WinError 5]`
- 因此首轮 **0 个 md**，未进入 Reslice/Manifest/Admission。

### 8.2 修复

- 去掉代理，改为直连：

```python
B.session.proxies = {}
B.session.verify = False
```

- 直连提交测试成功：

```text
POST https://paddleocr.aistudio-app.com/api/v2/ocr/jobs
200 {"code":0,"msg":"Success","data":{"jobId":"123277816430559232"}}
```

- 日志和 OCR 输出改到可写目录：

```text
Question Core/runs/grade10_exam_import_01/ocr_pdf_only/<subject>/
Question Core/runs/grade10_exam_import_01/ocr_batch_internal.log
```

- 单卷验证（7 页 PDF）成功：

```text
[OK] 7 pages
(True, 7)
```

### 8.3 当前状态

- 3,681 个 PDF-only 源的批次已在修复后重新启动；
- 截至 2026-12-07 17:08，日志处理到 78/3680，已产出 15 个 md；部分图片版 PDF `pages=0` 失败，需逐卷区分 OCR 服务问题与源文件问题；
- 3 小时后需检查 `pdf_only_ocr.log` 的 ok/fail 与 `ocr_pdf_only/**.md` 数量；
- 在 ok>0 且完成 Reslice/Manifest/Admission 前，PDF-only 工作包仍未完成。

### 8.4 Reslice 的 LLM 配置问题（已定位）

`Preprocessing/data/.llm_config` 同时包含 MIMO 与 DeepSeek 两段配置，且有两个 `api_key` 行。`llm_provider.read_legacy_file()` 按 `k=v` 读入字典，后一个 `api_key` 覆盖前一个，导致：

- provider 名义是 MIMO；
- 实际把最后一段 DeepSeek key 发到 MIMO base_url；
- 返回 `HTTP 401 Unauthorized`。

修复方式（不写 token）：

- 读取 `.llm_config` 第一段 MIMO 的 `api_key/base_url/model`；
- 注入 `MIMO_API_KEY/MIMO_BASE_URL/MIMO_MODEL`，`LLM_PROVIDER=mimo`。

修复后 Reslice 的 LLM 调用成功，不再 401；首卷进入正式门禁，但因 **6 个不可靠单元** 被 JSON 双源门禁阻断：

```text
FAIL 整卷阻断：6 个不可靠单元 ['U14','U22','U23','U25','U26','U4']
```

这是正式门禁在起作用，不是绕过；该卷未生成正式 Manifest，也未进入 Admission。

## 9. 剩余风险与限制

1. 485 条 incomplete 新题仍在生产库，隐藏未发布；按 C 不处理。
2. PDF-only 首轮 OCR 因路径权限全失败；已改可写目录并重启，尚未完成；最终 D 回收率未统计。
3. 2 条 explanation 未修；Mapper 多区间契约只完成部分消费点，已记录 `explanation_traceability_issues.json`。
4. 全量 DOCX 正式结果只持久化了原 NEEDS_REVIEW，不包含原 gated 63k（避免重复）。
5. MIMO 已出只读复核：DOCX 子集 CONDITIONAL_ACCEPT；A1 报告数字勘误、PDF-only 失败状态已在本报告修正；未 commit/push。

## 10. 证据路径

- `remediation/preamble_trim.jsonl`
- `remediation/historical_provenance.jsonl`
- `remediation/explanation_traceability_issues.json`
- `arch_d_batch/out_full5/`
- `arch_d_persist/out_all/`
- `arch_pilot/PILOT_SUMMARY.json`
- `docs/architecture/AITUTORS-GRADE10-QUESTION-IMPORT-ARCHITECTURE-RECOVERY-01-B1-AUDIT.md`
- `Question Core/runs/grade10_exam_import_01/pdf_only_ocr.log`
