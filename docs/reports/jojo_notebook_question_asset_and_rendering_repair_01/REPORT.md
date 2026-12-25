# AITUTORS-JOJO-NOTEBOOK-QUESTION-ASSET-AND-RENDERING-REPAIR-01 最终报告

**最终状态：COMPLETED WITH DOCUMENTED LIMITATIONS**

任务范围：修复 DeepTutor Notebook 练习题库（834 条）与错题库（80 条）的原始题干、配图、配表、题型展示，并在生产投影和真实浏览器中验证。所有原始 PDF/JPG 只读，未写 QCore，未重跑 Judge/OCR，未新建图片服务或第二套 Manifest，未改评分规则、历史答题或错题归属，未 Git commit/push。

## 1. 结论摘要

- T1 展示链路已修复：题干/选项/解析图片投影为现有 `/files/outputs/workspace/notebook/assets/...` 可访问 URL；HTML 表格受控渲染；id=2132 表格与 A–D 选项恢复；`multiple_choice` 映射固定为 `multi_choice`。
- T2 有边界修复：18 条「源 Markdown 有图、Manifest figures 为空」全部恢复；20 条「不可用 figure 引用」全部恢复；8 条「题干文字引用图」中 4 条恢复（另 1 条为无须图片的数学排版假阳性，3 条保留为未恢复）；id=2804 经原始 PDF 核对，源文件本身没有表格，保留未恢复并记录为 `SOURCE_DOCUMENT_DEFECT`。同时修正了 3 份 Manifest 中 9 个 Unit 的跨题/共享图绑定。
- T3 生产投影与浏览器实测通过：49 套卷、834 条 Notebook、80 条错题、152 条多选、18 条表格、310 条含图条目（524 个图片引用 / 519 个唯一资产文件）全部对账；浏览器实际加载 key 样例图片、2132 表格及解析图片，全部 HTTP 200 且 `naturalWidth > 0`。

## 2. T1 实施内容

### 2.1 后端媒体投影（`DeepTutor/deeptutor/services/preprocessed_papers.py`）

- `_BANK_TYPES` 增加 `multiple_choice -> multi_choice`；`_PIPELINE_TYPES` 同步增加别名。
- 新增可选的 `asset_url` 回调；仅在传入时构建媒体投影，不传时保持既有 `stem/options` 行为，避免影响旧消费方。
- 新投影逻辑：
  - 从源 Markdown 行范围解析并保留题干、选项、解析中的图片；
  - 选项图片按 A–H 正确绑定，图片直接内嵌选项 Markdown；
  - 修复选项标记误切分（例如选项文本内的 `A、B之间` 不再被误判为新选项）；
  - HTML 表格保留为 HTML 并通过现有前端 sanitizer/allow-list 渲染，表格内图片重写为可访问 URL；
  - 解析区相对路径 `imgs/...` 改写为可访问 URL；
  - 表格选项（2132）恢复表格结构并从表格单元提取 A–D 选项；
  - 多选即使 OCR 未能解析出 A–H 选项也保留条目，避免从 Notebook 丢失或退回简答题。
- 仅在 user context 下启用资产存储；测试/离线无账号上下文时不会写入开发/生产工作区。

### 2.2 现有静态资源复用（不新增图片服务）

- 新文件 `DeepTutor/deeptutor/services/notebook_assets.py`：按内容 SHA256 将源图片复制到 `<user>/workspace/notebook/assets/q_<hash>.jpg`，返回现有 `/files/outputs/workspace/notebook/assets/<name>?dt_workspace=` URL；幂等、去重、不改原始图片。
- `DeepTutor/deeptutor/services/path_service.py`：在现有 `resolve_public_output_path` allow-list 中增加 `workspace/notebook/assets` 分支，复用现有认证与 `/files/outputs` 路由。
- `DeepTutor/deeptutor/services/student_paper/grading_worker.py`：在用户上下文下把 `store_notebook_asset` 传入 `load_preprocessed_paper(asset_url=...)`。

### 2.3 前端受控表格渲染

- `DeepTutor/web/lib/practice-content.ts` 新增 `hasHtmlTable()`。
- `QuestionCard.tsx`、`PracticeSession.tsx` 仅在内容包含 `<table>` 时将 `allowHtml` 设为 true；复用现有 `MarkdownRenderer` sanitizer/allow-list，普通题目仍走非 HTML 路径，未无条件放开 HTML。
- 解析区继续由现有 renderer 自动识别 HTML，并可渲染 Markdown 图片。

## 3. T2 边界修复与缺口核对

### 3.1 修复方式

- 源 Markdown/`image_assets` 绑定逻辑修复：18 条 figures 为空、20 条 figure 引用不可用的条目，通过源 Markdown 图片 + `image_assets` 解析恢复，不重写原始 OCR/Manifest 生成器。
- 修正现有 Manifest 中 9 个 Unit 的图片归属（3 份 Manifest，原始文件已备份到 run 目录 `manifest_backups/`）：
  - `国庆统练二`：U4 恢复 ETC 图（line 53），U5 仅保留其 v-x 图（line 56）；原 line 53 被误归 U5。
  - `实验-探究弹簧弹力与形变量的关系`：U2 共享已有实验装置图（line 25，U1 同样引用）。
  - `十月物理统练`：U11/U12 重新归属 Q11/Q12 图片并移除 Q12 选项区的学生手写小图（line 162）；U18 补第 2 张图；U19/U20/U21 的图片分别回到 343/346/349，U21 不再携带 Q19/Q20 图片。

### 3.2 覆盖结果（生产投影后）

| 类别 | 审计数量 | 恢复 | 未恢复 | 说明 |
|---|---:|---:|---:|---|
| 源 Markdown 有图、Manifest figures 为空 | 18 | 18 | 0 | 经源 Markdown + image_assets 绑定恢复 |
| 不可用 figure 引用（空 asset_ref / 不在 image_assets） | 20 | 20 | 0 | 对应源图片均存在并恢复 |
| 题干文字引用图但无图片标记 | 8 | 4 | 4 | 见 3.3 |
| 题干要求填表但未识别表格结构 | 1 | 0 | 1 | id=2804，见 3.3 |

### 3.3 已记录限制（未臆造、未越界）

- **id=2804 `高一-物理-26高一期中物理:U16`**：核对原始 PDF 第 6 页（8 页）后确认，源 PDF 本身在“填在下面的表格中”之后没有实际表格；7 张题图已恢复，表格保留 `UNRESOLVED`，根因 `SOURCE_DOCUMENT_DEFECT`。
- **id=7573 `高一-物理-十月物理统练:U4`**：OCR 派生图 line 54 将 Q4 图与 Q5 弹簧图合并在同一裁剪图中；没有独立 Q4 资产，未做新增裁剪/生成，Q4 图片保留未恢复。Q5 仍按现有 source crop 显示（其中包含 Q4 图）。
- **id=7599 `高一-物理-期中复习练习二:U11`**：原始 PDF 第 3 页有五力示意图，但 OCR Markdown、OCR raw image blocks 与 image_assets 均无对应派生资产；按边界不新建图片/裁剪，保留未恢复。
- **id=2697 `高一-数学-期中复习热身卷:U18`**：“如图，A是n行n列的数表”指题内数学矩阵排版，并非缺失图片；按非图片假阳性记录。
- **id=2866 `高一-物理-实验-探究弹簧弹力与形变量的关系:U7`**：OCR 派生图是带实线作答的图像答案（manifest 标为 answer_area image answer），按“不得把答案解析区图片错误绑定为题干图片”未回绑；题内表格结构保留，图像行留空。
- **多选选项 OCR 限制**：152 条 `multiple_choice` 全部显示 `多选题`；其中 31 条因源 OCR 丢失 A–H 标签或只有选项图片，无法解析出完整选项映射，未伪造选项字母；已把可见选项内容保留在题干 fallback 中，题型标签正确。
- 另有 3 条 manifest figure 引用实际上是表格而非图片（id 2192/2231/2487），对应表格均已正常渲染。

## 4. T3 生产投影与全量对账

### 4.1 备份与命令

- 生产写入前备份：
  - `Question Core/runs/jojo_notebook_question_asset_and_rendering_repair_01/backups/20261216-122644/mastery.sqlite3`（SHA256 `a381f2f69d36153125e6c6e64d7154ec6d5d836d6a3d8556b6ec83cdaf366562`）
  - 同目录 `chat_history.db`（SHA256 `222ea85b9f56168810c029733253c3108796b05ac39884dd84d99f5cc62fa516`）
  - 两个备份均通过 SQLite `integrity_check=ok` 验证。
- 执行命令：`python -m deeptutor.services.student_paper sync-notebook --user u_e02297ea16394d7a96f3adf051ade093`
- 返回：`{"ok": true, "papers": 49, "written": 834, "failed": []}`

### 4.2 对账结果（`production_reconciliation.json`）

| 检查 | 结果 |
|---|---|
| Notebook 条目 | 834（写入 834，无失败） |
| ID 保留 / 唯一 | 834 个 ID 与 question_id 全部保留、无重复、无新增 |
| 题型分布 | single_choice 350 / multi_choice 152 / fill_blank 175 / short_answer 157 |
| 多选映射 | 152 条全部 `multi_choice` |
| Notebook 错题 | 80 条（result=incorrect），归属不变 |
| PRS 活跃错题 | 80 条 `is_mistake=1` 集合不变 |
| 学生答案 / result / is_correct / confidence 等 | 全部未变 |
| 状态计数 | correct 524 / incorrect 80 / ungraded 230 |
| 正文更新 | 370 条；question 299、options_json 39、question_type 152、correct_answer 14、explanation 19（仅媒体/表格/空白格式变化） |
| 图片覆盖 | 310 条含图；524 个图片引用；519 个唯一资产文件（约 48.6 MB）；无缺失 URL |
| HTML 表格 | 18 条题干含真实 `<table>` |
| 相对路径/div 残留 | 0 条 `imgs/...` 相对图；0 条 `<div>` 残留 |
| `mastery.sqlite3` | 逻辑全表哈希、文件 SHA、student-papers revision 623、state hash、attempts 均未变 |
| LearningStore 历史 | 未写入；`student-papers` state 与 revision 不变 |
| PRS | 除 33 条错题因题目内容变化触发既有 `practice_invalidate_question` 使 version+1 外，is_mistake/first_wrong_at/due_at/interval_days/ease/streak/lapses/review_count/last_review_at 全部未变 |
| 其他 chat_history 表 | 行数未变 |
| QCore | Questions 228,506 / Instances 228,506 / Revisions 246,164 / alembic `9f4a1c2d3e5b`，未变 |
| Git HEAD | root `abe9fbc2...` / DeepTutor `7dab9a07...` / Preprocessing `5c3f4d38...`，未变 |
| 资产 HTTP | 519/519 唯一 URL 在 Jojo 登录会话下 HTTP 200 且 `image/jpeg` |
| Git 变更 | 未 commit/push；既有 dirty working tree 保留 |

## 5. 浏览器实测（真实生产数据）

使用系统 Microsoft Edge + agent-browser 登录 Jojo 本地账号，打开 `http://127.0.0.1:3782/space/questions`；页面“题库834 / 错题80”页签存在。

- **id=8432 `期中复习练习一:U12`**：显示“多选题”；3 张图片全部加载完成（781×487、770×643、1040×533），截图 `browser/8432_images.png`。
- **id=8433 `期中复习练习一:U13`**：显示“多选题”；该题 2 张图片加载完成（687×498、655×504），截图 `browser/8433_images.png`。
- **id=7610 `期中复习练习二:U22`**：题干恢复 1 张图片（887×763），展开“答案与解析”后 5 张解析图片全部加载完成（最大 956×2000），截图 `browser/7610_images.png`、`browser/7610_explanation.png`。
- **id=2132 `26高一期中化学:Q13`**：题干 HTML 表格实际渲染为 1 个 `<table>`，表格内 4 张图片全部加载完成；选项 A–D 内容恢复为“对比 Na₂CO₃ 和 NaHCO₃ 的热稳定性 / 分离水中的泥沙 / 证明 H₂O₂ 具有氧化性 / 除去 CO₂ 中混有的 HCl 气体”；截图 `browser/2132_table.png`。
- **错题页签**：`错题80` 页签选中并分页显示（第 1/2 页）；上述 8432/8433/7610 均作为 `incorrect` 错题出现且图片正常。
- 资产全量 HTTP 验证：`assets_http_verification.json` 记录 519 个唯一 URL 全部 200 / `image/jpeg`。

## 6. 自动化测试

- 新增/更新测试：
  - `tests/services/test_preprocessed_papers.py`：媒体投影、表格结构、选项图片、`A、B` 不误切分、解析图片、`multiple_choice` 保留。
  - `tests/services/test_notebook_assets.py`：现有 `/files/outputs` 路径存储与幂等复用。
  - `tests/services/test_student_paper_real_jpg_e2e.py`：按新多选保留规则更新期望（多选缺选项时不再被静默跳过）。
- 回归结果：**300 passed, 2 deselected**（deselect 为已知与本次无关的 Windows 环境既有失败：`test_sqlite_store_migrates_legacy_chat_history_db`、`test_old_submission_retry_cannot_overwrite_newer_answer`）。
- 日志：`Question Core/runs/jojo_notebook_question_asset_and_rendering_repair_01/pytest_final.log`。

## 7. 变更文件

代码：
- `DeepTutor/deeptutor/services/preprocessed_papers.py`
- `DeepTutor/deeptutor/services/notebook_assets.py`（新增）
- `DeepTutor/deeptutor/services/path_service.py`
- `DeepTutor/deeptutor/services/student_paper/grading_worker.py`
- `DeepTutor/web/lib/practice-content.ts`
- `DeepTutor/web/components/space/question-bank/QuestionCard.tsx`
- `DeepTutor/web/components/learning/practice/PracticeSession.tsx`
- `DeepTutor/tests/services/test_preprocessed_papers.py`
- `DeepTutor/tests/services/test_notebook_assets.py`（新增）
- `DeepTutor/tests/services/test_student_paper_real_jpg_e2e.py`

数据修复（已备份）：
- `Question Core/runs/jojo_practice_preprocessing_01/resliced_learning/高一/物理/国庆统练二/国庆统练二.manifest.json`
- `Question Core/runs/jojo_practice_preprocessing_01/resliced_learning/高一/物理/实验-探究弹簧弹力与形变量的关系/实验-探究弹簧弹力与形变量的关系.manifest.json`
- `Question Core/runs/jojo_practice_preprocessing_01/resliced_learning/高一/物理/十月物理统练/十月物理统练.manifest.json`

生产投影：
- `chat_history.db` 的 834 条 `notebook_entries` 媒体/题型字段更新；新增 `workspace/notebook/assets/` 519 个资产文件；`mastery.sqlite3` 与 QCore 未写。
- 前端生产产物已按源 fingerprint 重建并重启现有 DeepTutor 单栈；当前 `/api/health` 为 ready。

## 8. 证据与产物

目录：`Question Core/runs/jojo_notebook_question_asset_and_rendering_repair_01/`

- `production_reconciliation.json`、`pre_snapshot.json`、`post_snapshot.json`
- `sync_command.log`
- `t2_post_audit.json`、`t2_unresolved.json`、`t2_manifest_repairs.json`、`manifest_backups/`
- `assets_http_verification.json`
- `browser/verification_summary.json`、`browser/*.png`、`browser/*_evidence.json`
- `pytest_final.log`

审计依据：`docs/reports/jojo_notebook_missing_figures_tables_audit_01/`。

## 9. 最终状态

**COMPLETED WITH DOCUMENTED LIMITATIONS**：T1 全部完成；T2 可恢复资产全部恢复，4 条题图与 1 条表格按证据保留未恢复并明确记录（其中 1 条为源 PDF 自身缺表）；T3 生产投影完整对账且浏览器实际显示通过。

## 10. 可读性/布局复查（Owner 反馈后追加，2026-12-16 15:xx）

Owner 反馈“配图可见，但尺寸和整道题中的位置结构打乱布局”。复查确认：首版媒体投影虽已加载图片，但沿用了原图自然尺寸（实际渲染宽度可达 1026px、解析图高度可达 2000px），且选项 / 表格图片没有独立尺寸约束；多选未解析选项的 fallback 文本与图片顺序也不一致。

本次追加修复：

- **尺寸约束（仅限 Notebook 题库/错题本媒体，不影响聊天等其它 Markdown）**：
  - 题干/解析区图片：`max-height: 220px`（题干）、`240px`（解析），`width:auto; max-width:100%; object-fit:contain`，居中显示；
  - 选项图片：`max-height: 120px`，与选项字母左对齐，避免图片漂在选项行中间；
  - 表格内图片：`max-height: 140px`，并给含图表格加 `min-width: 560px`，复用已有 `overflow-x-auto` 容器在窄屏横向滚动；
  - Notebook 资产图片可点击在新标签页打开原图（全分辨率），兼顾紧凑布局与可读性。
- **位置/顺序**：
  - 选择题统一为「题干 → 相关配图/图注 → 选项」；fallback options 文本位于配图之后，与已解析选项题一致；
  - 题干、选项、解析、参考答案分别使用独立媒体作用域（`notebook-media-md` / `notebook-option-md` / `notebook-explanation-md`），不会互相放大或溢出。
- **生产投影**：
  - 追加投影前再次备份（`backups/20261216-152346/`，integrity ok），最新对账仍为 834 条、ID/题型/80 错题/学生答案/PRS 归属/mastery/QCore 全部保持；相对首版，9 条题干仅有排版/空白差异（媒体与选项顺序一致），受影响的 2 条既有错题（id 2896、8432）因内容更新由既有触发器递增 PRS version，`is_mistake` 等归属字段未变。
- **浏览器复测（1440×1000）**：
  - 8432：卡片高度 2278 → **1181px**；3 图 352×220 / 263×220 / 427×220，居中、可点击原图；
  - 8433：卡片 989px；2 图 303×220 / 285×220；
  - 7610：卡片 825px；题干图 255×220；展开解析后 5 张图均加载，最大高度 240px；
  - 2132：卡片 607px；1 个表格，4 张表内图高度 140px，A–D 选项显示正常；
  - 选项图片题（数学“图象大致为”）：卡片 757px；4 张选项图 120px 高、左对齐；
  - 窄屏 390×844：无页面横向溢出（scrollWidth=390）；2132 表格在 298px 容器内横向滚动，表格宽 560px，表内图片 71–115px 宽 / 119–140px 高；8432 卡片宽 332px，3 图均不超过容器宽度。
- **测试**：`300 passed, 2 deselected`（日志 `pytest_final_layout.log`）；519/519 资产 URL 仍为 HTTP 200 / `image/jpeg`。
- **新证据**：`browser/layout_followup_verification.json`，截图 `browser/layout3_8432_card.png`、`browser/layout2_8433_card.png`、`browser/layout2_7610_card.png`、`browser/final_7610_explanation.png`、`browser/layout2_2132_card.png`、`browser/final_2132_table.png`、`browser/layout3_option_images.png`、`browser/final_mobile_8432.png`、`browser/final_mobile_2132_table.png`。
