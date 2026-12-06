# FINAL FUNCTIONAL ACCEPTANCE + REPOSITORY FREEZE + REMOTE PUSH

- Date: 2026-12-06
- Verdict: **ACCEPTED — READY FOR REAL-WORLD DAILY USE (WITH DOCUMENTED LIMITATIONS)**
- Push: DeepTutor ✅ / Preprocessing ✅ (up-to-date) / Root ✅

## A. 功能验收矩阵

| 功能 | 方式 | 结果 | 证据 |
|---|---|---|---|
| QCore 命中（化学题） | 浏览器 | PASS | footer “QCore 题目”；`browser_functional_acceptance.json` |
| 正式答案/解析展示 | 浏览器 | PASS | QCore 来源 + 官方内容 |
| Unknown AI 生成 | 浏览器 | PASS | AI 披露，无来源 footer |
| 未知题不建正式 Attempt | DB/API | PASS | QCore DELTA 0；无正式写入路径（仅 GET） |
| 图片上传 | 浏览器 | PASS（PATH-CHECK） | DataTransfer 注入 `problem.png`，AI 教学回答 |
| PDF 上传 | 浏览器 | PASS | `problem.pdf` 上传后 grounded，footer 存在 |
| LML 可信证据 | 检索+浏览器 | PASS | 仅 eligible 进入；跨学科/untrusted 泄漏 0 |
| 来源 Footer | 浏览器 | PASS | 页码/Source 标记 |
| 数学专项 | 浏览器 | PASS | QCore + LML 来源，无 AI 误标 |
| 连续对话（QCore 追问） | 浏览器 | PASS | 两轮均 grounded |
| LLM 不写 QCore | 代码+数据 | PASS | QCore API 仅 GET；DELTA 0 |

## B. 修复

1. **数学 unknown/Footer 缺失**：根因为归档 `web/.next` 后 dev server 路由 404（页面为 404 快照）。清除/重建缓存并重启 Web 后，数学 QCore 命中、footer、无 AI 误标；非产品代码缺陷。
2. **OCR 代理**：此前 `paddle_ocr_api` 隐式继承 127.0.0.1 代理导致 TLS EOF；已改 `trust_env=False`（上一轮完成）。
3. **MRR**：标准分母，Gold 版本绑定（上一轮完成）。

## C. 数据完整性

- QCore DELTA 0：175/193/175/375/424/193/796/133/585；published 169/6。
- LML：**141 Materials / 9723 Units / 5048 Eligible / 14006 Chunks**。
- MinIO：141/142 与 DB hash 一致（1 个历史孤儿）。
- KFC / V0.1 未变；Preprocessing 8 dirty 保留。
- 评估：R@1 0.906 / R@5 0.957 / R@10 0.983 / MRR 0.933（run scq-0cca0a25581f，Gold d43250bd3a5a）。

## D. 代码审计

- KEEP：正式代码/测试/迁移/文档；96 + 10 项回归通过。
- ARCHIVE：`ARCHIVE/2026-12-06-learning-material-closeout/`（`_docx_convert`、DeepTutor 临时/旧 Edge 目录）；`.gitignore` 已排除。
- REVIEW：`web/next-env.d.ts`（生成文件，1 行删除，未提交）、DeepTutor `runs/`（14636 个浏览器/测试工件，未提交）、`_p5_e2e` 诊断脚本、`_ocr_gap` OCR 原始工件、`p6_experiments/corpus_stats.json`。
- Preprocessing 8 dirty：均为用户既有 OCR/管线工作（`bugs.md`、`prd.md`、`log.md`、`data/ocr_page_usage.json`、`logs/ocr_batch_log.txt`、`ocr_service/batch_convert_pdf.py`、`scripts/pac_ocr_runner.py`、`scripts/reslice_pipeline.py`），**未提交、未 reset、未 stash**。

## E. Git / Push

| 仓库 | Branch | Before | Final | Remote | Push | Ahead/Behind |
|---|---|---|---|---|---|---|
| DeepTutor | aitutor/deeptutor-integration | ed65fbf68 | ef08a6476 | fork | ✅ fast-forward | 0/0 |
| Preprocessing | main | 5c3f4d38 | 5c3f4d38 | origin | up-to-date | 0/0 |
| Root | main | aa7e8747 | 本轮提交 | origin | ✅ | 0/0 |

- Root gitlink = ef08a6476（与已推送 DeepTutor commit 一致）。
- 未 force push；未推送密钥/凭据。

## F. 服务状态

- 验收前重启：Retrieval 8810、DeepTutor 18010、Web 3000；健康检查 200（QCore 8801 业务 GET 正常）。
- 验收结束后停止：8810/18010/3000/9333 均已关闭。

## G. 遗留限制

1. 图片上传为 DataTransfer 注入 + AI 回答；未验证“图片内文字识别”与 QCore 命中的组合路径。
2. PDF 上传仅验证 1 份文本型 PDF；扫描型 PDF 未测。
3. QCore `/health` 返回 404（业务接口正常），未改 QCore。
4. DeepTutor `runs/` 大量历史工件未归档（REVIEW），不影响运行。
5. 语文病句仍为 E1+AI（保守策略，保留）。

## H. 下一阶段边界（不执行）

高一上九科教师版 DOCX（约 9,000）/PDF（约 12,000）双格式导入：先 SHA256 盘点、去重、双格式配对（DOCX 结构化解析，PDF 版式核验），统一 Manifest/Candidate/Admission 写 QCore；本任务未启动。
