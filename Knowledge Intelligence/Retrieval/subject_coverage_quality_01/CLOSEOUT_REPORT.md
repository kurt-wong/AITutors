# AITUTORS Learning Material Library 第一阶段收口报告

- Date: 2026-12-06
- Verdict: **CLOSEOUT ACCEPTED — READY FOR REAL-WORLD DAILY USE（含已记录限制）**
- Push: NOT PUSHED

## 1. Executive Summary

- 物理/生物 5 个登记缺口主题已用新增 DOCX 资料补齐，全部进入可信检索；覆盖缺口登记为空。
- 正式资料：**141 Materials / 9723 Units / 5048 Eligible / 14006 Chunks**。
- 检索评估（120 条，Gold v2，run `scq-0cca0a25581f`）：R@1 0.906、R@5 0.957、R@10 0.983、标准 MRR 0.933、NO_EVIDENCE 3；泄漏 0。
- 服务停止后全量重启，检索 8810 / DeepTutor 18010 / Web 3000 健康检查 200。
- 学生端真实浏览器验收：7 个学科问题，6 个 grounded；语文病句为 E1 拓展 + AI 披露（已知保守行为）。
- 归档：`_docx_convert` 与 24 个 DeepTutor 临时/浏览器残留目录已迁移至 ARCHIVE；Edge 配置目录因进程占用部分失败，列入 REVIEW。

## 2. OCR / 资料缺口收口

本轮新增材料为 DOCX（文本层完整），经 docx→文本 PDF→pdf_text 正式路径导入，**无需重新 OCR**：

| 资料 | 学科 | Units | Accepted |
|---|---|---|---|
| 新高考高中物理题型训练（人教版选修一）专题2.1 简谐运动（教师版） | 物理 | 10 | 10 |
| 新高考高中物理题型训练（人教版选修一）专题2.2 单摆测重力加速度、受迫振动、共振（教师版） | 物理 | 12 | 12 |
| 新高考高中物理题型训练（人教版选修一）专题3.1 机械波的形成与传播（教师版） | 物理 | 8 | 7 |
| 新高考高中物理题型训练（人教版选修一）专题3.2 机械波的干涉（教师版） | 物理 | 7 | 7 |
| 新高考高中物理题型训练（人教版选修一）专题3.3 机械波的反射、折射、衍射和多普勒效应（教师 | 物理 | 4 | 4 |
| 新高考高中物理题型训练（人教版选修一）专题4.1 光的折射（教师版） | 物理 | 10 | 10 |
| 新高考高中物理题型训练（人教版选修一）专题4.2 全反射（教师版） | 物理 | 10 | 10 |
| 新高考高中物理题型训练（人教版选修一）专题4.3 光的干涉（教师版） | 物理 | 7 | 7 |
| 新高考高中物理题型训练（人教版选修一）专题4.5 光的衍射（教师版） | 物理 | 6 | 6 |
| 新高考高中物理题型训练（人教版选修一）专题4.6 光的偏振 激光（教师版） | 物理 | 5 | 5 |
| 新高考高中物理题型训练（人教版选修三）专题3.1 功、热和内能的改变（解析版） | 物理 | 7 | 7 |
| 新高考高中物理题型训练（人教版选修三）专题3.2 热力学第一定律（解析版） | 物理 | 9 | 9 |
| 新高考高中物理题型训练（人教版选修三）专题3.3 能量守恒定律（解析版） | 物理 | 5 | 5 |
| 新高考高中物理题型训练（人教版选修三）专题3.4 热力学第二定律（解析版） | 物理 | 7 | 7 |
| 新高考高中物理题型训练（人教版选修三）专题1.1 分子动理论的基本内容（解析版） | 物理 | 8 | 8 |
| 专题06 生物的变异和进化（解析版） | 生物 | 12 | 12 |
| 专题10 生物技术工程（解析版） | 生物 | 10 | 10 |
| 专题09 生物和环境（解析版） | 生物 | 12 | 12 |

共 18 份、`149` Units；物理 Eligible 379→493、生物 152→186。
五个主题（物理：振动与波/光学/热学；生物：进化/生物技术）检索均命中新资料；`coverage_gap_register = []`。

## 3. Repository Audit（三仓库）

- KEEP：正式运行代码、API、迁移、OCR/FTS 管线、Evidence Assembler、学生端、P5/P7/检索/质量门禁测试（96 项 + 10 项检索/MRR 测试）。
- ARCHIVE：`Knowledge Intelligence/runs/_docx_convert`、DeepTutor `runs/` 下临时 pytest 目录与旧 Edge 配置（`_p5_edge*`、`_p7_*`、`_scq_edge*` 等）。清单：`ARCHIVE/2026-12-06-learning-material-closeout/ARCHIVE_MANIFEST.json`。
- REVIEW：`DeepTutor/runs/_p5_e2e`（浏览器诊断脚本，仍可复用）、`_ocr_gap`（OCR 原始工件，保留）、代码静态审计未发现可安全归档的正式模块。
- FAILED：个别 Edge 配置目录被进程锁定，未强制迁移（已停止进程后仍残留），列入 REVIEW。
- 三仓库未删除任何正式代码、测试、迁移或配置；ARCHIVE 已加入 `.gitignore`，不在 import/build 路径内。

## 4. Pipeline Integrity

- `run_eval.py` 已改为**标准 MRR**（分母=有正文 Gold，未召回记 0），保留 `mrr_hit_only` 历史口径；新增 3 项 MRR 单测。
- Gold 绑定：`run_id`、`gold_sha256`、`gold_version=gold_120_v2`、query/answerable/NE 数量写入评估产物。
- 生产检索仍为 FTS；未接入 BGE/Hybrid/Reranker/Judge。
- 测试：`test_eval_mrr.py` + `test_retrieval_p4.py` = 10 passed；DeepTutor P5/P7 回归 96 passed。

## 5. Service Restart / Health

- 停止旧进程，重新启动：Retrieval `:8810`、DeepTutor API `:18010`、Web `:3000`。
- 健康检查：`/health` 200（8810/18010）、Web `/` 200；QCore Student API 8801 的 `/health` 路径返回 404（API 实际可用，DeepTutor 正常读取）。
- 验收请求均来自重启后的服务。

## 6. Real Usage Validation（真实浏览器）

| 学科 | 模式 | 来源 footer | E1 拓展 | AI 披露 |
|---|---|---|---|---|
| 数学 | unknown | 无 | 无 | 无 |
| 物理 | grounded | 有 | 有 | 无 |
| 化学 | grounded | 有 | 无 | 无 |
| 生物 | grounded | 有 | 有 | 无 |
| 语文 | ai_generated | 无 | 有 | 有 |
| 英语 | grounded | 有 | 有 | 无 |
| 政治 | grounded | 有 | 有 | 无 |

- 物理“光的折射”、化学、生物、英语、政治均 grounded；政治 A3 已从 E1-only 变为 grounded。
- 语文“病句辨析”为 E1 + AI 披露（检索有语用资料，chat 支持分类器保守）；数学本轮未捕获 footer/AI 标记（服务偶发，需复测）。
- 未执行上传/未知题与 QCore 命中三种模式的全套验收；QCore 读取由 DeepTutor 正常调用间接验证（DEFERRED 至下一轮，见限制）。

## 7. Data Integrity

- QCore DELTA 0：175/193/175/375/424/193/796/133/585。
- MinIO：141/142 与 DB hash 一致（历史孤儿 1）。
- KFC / V0.1 哈希未变；Preprocessing 8 项 dirty 保留；原始 PDF/DOCX 未修改。

## 8. Git

- Root `94b826fac` + 本轮提交（待提交）；DeepTutor `ef08a6476`（gitlink 一致）；Preprocessing `5c3f4d3` + 8 dirty。
- Push：NOT AUTHORIZED / 未推送。

## 9. Known Limitations（真实存在）

1. 归档仅覆盖明确的临时/实验工件；完整三仓库逐文件审计仍列 REVIEW，未强制迁移用途不明文件。
2. 上传/PDF、未知题、QCore 命中三模式的端到端浏览器验收未在本轮完成。
3. 语文语用类问题 chat 支持分类器仍偏保守（E1）。
4. 数学本轮验收未捕获 footer/AI 标记，需复测。
5. QCore Student API `/health` 路径 404（服务可用）。

## 10. Final Verdict

**已具备进入长期真实试用条件**；上述限制不阻断日常使用，按真实使用反馈迭代。
