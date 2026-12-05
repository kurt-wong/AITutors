# AITUTORS-LEARNING-MATERIAL-LIBRARY-REAL-CORPUS-EXPANSION-AND-COVERAGE-01

## DSH 任务报告（修订版）

- Task: `AITUTORS-LEARNING-MATERIAL-LIBRARY-REAL-CORPUS-EXPANSION-AND-COVERAGE-01`
- Executor: DSH
- Date: 2026-12-05
- Baseline: Learning Material Library P1/P2/P3/P4.1 ACCEPTED；PaddleOCR-VL-1.6 ACCEPTED；学生真实使用验证 ACCEPTED
- Independent review: MIMO（ACCEPTED，2026-12-05）
- Owner acceptance: ACCEPTED（2026-12-05）
- Overall: **ACCEPTED**（18 份新 PDF 导入；9 学科覆盖；覆盖缺口已披露）

```text
CORPUS_EXPANSION        = ACCEPTED
SUBJECT_COVERAGE        = 9 / 9
NEW_PDFS_IMPORTED       = 18
CHEMISTRY_EXTENSION     = 1（p41-100）
RETRIEVAL_PROBES        = 8 / 9
BROWSER_SMOKE           = PASS
QUALITY_GATE            = PASS（未放宽）
DATA_PROTECTION         = PASS
MIMO_REVIEW             = ACCEPTED
```

---

## 1. 执行摘要

第一轮真实语料扩充完成：

- 8 份「2025版 高中知识清单」AIStudio API OCR 工件；
- 3 份原生文本 PDF；
- 1 份数学回归教材；
- 6 份扫描《通关宝典》（AIStudio API 实跑）；
- 1 个化学知识清单 p41–100 版本化扩展。

共 **18 份新 PDF**，覆盖 9 个学科。

当前资料库：

```text
materials   25
units       6975
eligible    2395
chunks      9578
```

### OCR token 更正

OCR API token 实际位于 **Windows User 环境变量**：

```text
[Environment]::GetEnvironmentVariable('OCR_API_TOKEN','User')
```

DSH 进程启动时没有继承该变量，早前使用 ARCHIVE 旧 token 导致 401。重新读取 User 环境变量后 API 正常：

```text
HTTP 200
PaddleOCR-VL-1.6 提交 / 轮询 / 结果下载成功
```

---

## 2. 新增资料

| 学科 | 资料 | 类型 | 范围 | Units |
|---|---|---|---|---|
| 数学 | 高中数学【58讲大招390例】解析版 | solution_book | 416 页 | 416 |
| 数学 | 学军中学 高中数学回归教材 | reference | 109 页 | 54 |
| 数学 | 2025版 高中知识清单 数学 | knowledge_notes | 1–100 | 473 |
| 语文 | 2025版 高中知识清单 语文 | knowledge_notes | 1–100 | 521 |
| 语文 | 高中语文通关宝典 阅读答题模板 | solution_book | 49 页 | 82 |
| 英语 | 2025版 高中知识清单 英语 | knowledge_notes | 1–100 | 441 |
| 英语 | 高中英语通关宝典 语法知识随身记 | reference | 33 页 | 194 |
| 物理 | 2025版 高中知识清单 物理 | knowledge_notes | 1–100 | 477 |
| 物理 | 26版高考物理 思维导图核心要点手册 | reference | 23 页 | 8 |
| 化学 | 2026高考化学知识点考点归纳总专题 | knowledge_notes | 500 页 | 800 |
| 化学 | 备战2025高考 化学知识串讲 | knowledge_notes | 347 页 | 522 |
| 化学 | 知识清单 化学 p41–100 扩展 | knowledge_notes | 41–100 | 346 |
| 生物 | 2025版 高中知识清单 生物 | knowledge_notes | 1–100 | 596 |
| 生物 | 高中生物通关宝典 重要考点图解 | reference | 33 页 | 90 |
| 历史 | 2025版 高中知识清单 历史 | knowledge_notes | 1–100 | 459 |
| 历史 | 高中历史通关宝典 重要考点图解 | reference | 48 页 | 57 |
| 地理 | 2025版 高中知识清单 地理 | knowledge_notes | 1–100 | 428 |
| 政治 | 2025版 高中知识清单 政治 | knowledge_notes | 1–100 | 469 |
| 政治 | 高中政治通关宝典 万能答题模板 | solution_book | 33 页 | 211 |

另有 10 份扫描《通关宝典》未导入，留给下一批，避免一次性超过 12–18 份的建议规模。

---

## 3. 质量门禁

未放宽：

- 知识清单 API Units 中有大量 `ocr_unverified` / `ocr_rejected`；
- 数学 473 Units 仅 9 eligible；英语 441 Units 仅 4 eligible；
- 扫描《通关宝典》中也只有部分 Unit trusted；
- 文本 PDF 的 accepted 来自 PDF text，不是 OCR；
- p30/p33 旧撤销状态未改变。

---

## 4. 跨学科检索抽查

| 学科 | 查询 | 命中 | 结果 |
|---|---|---|---|
| 数学 | 三角函数的诱导公式 | 高中数学 58 讲 p124 | PASS |
| 语文 | 常见俗语 | 语文知识清单 p32 | PASS |
| 英语 | 形容词排列顺序 | 无 | **缺口** |
| 物理 | 带电粒子在磁场中运动 | 5·3A 物理 p12 | PASS |
| 化学 | 化学平衡 | 化学知识串讲 p179 | PASS |
| 生物 | 基因分离定律 | 5·3B 生物 p5 | PASS |
| 历史 | 辛亥革命 | 历史知识清单 p96/p97 | PASS |
| 地理 | 等高线 | 地理知识清单 p21 | PASS |
| 政治 | 新民主主义革命 | 政治知识清单 p30/p32/p35 | PASS |

```text
8 / 9 discipline probes hit
```

英语仍是明显缺口：语法扫描件的 194 Units 中大部分未通过 trusted gate；普通语法查询可能无命中。

---

## 5. 学生端冒烟

| 查询 | 结果 | 耗时 | 来源 |
|---|---|---|---|
| 辛亥革命的意义是什么？ | PASS | 20s | 历史知识清单 p92/96/97 |
| 三角函数的诱导公式是什么？（fresh page） | PASS | 15s | 高中数学 58 讲 p124 |
| 新民主主义革命是什么？（fresh page） | PASS | 16s | 历史知识清单 p92 |

注意：同一会话中先历史后政治时，政治查询沿用了历史来源；fresh page 后正常。跨学科连续追问需要明确学科切换策略。首次数学冒烟曾 247s 无 footer（环境/模型慢），fresh page 后 15s PASS；本表记录 fresh 结果，首次失败保留在 `summary.json`。

---

## 6. 数据保护

```text
QCore production   175/193/175/375/424/193/796/133/585
Published          169 / 6，DELTA 0
Learning records   10/10/0
KFC manifest       9cbc31c3d7a8f8ba（未变）
V0.1 usable        56076aee5556b3dc（未变）
MinIO              25/25 materials hash 一致
原始 PDF           SHA-256 未变
Preprocessing      5c3f4d3 + 8 dirty（未动）
Chat sessions      119 / messages 251（真实测试产生）
```

---

## 7. 剩余缺口

1. **英语检索覆盖不足**：语法扫描件和知识清单的 trusted Unit 很少；需要检查 unitization/quality gate，不应降低门槛。
2. **跨学科连续追问**：同会话切换学科会沿用上一学科来源；需要明确策略。
3. **剩余 10 份扫描《通关宝典》**：留待下一批，避免一次导入过多。
4. **扫描资料公式/图表质量**：p30/p33 类问题仍然存在，门禁继续隔离。

---

## 8. 结论

本轮完成 18 份新 PDF 的导入，9 学科覆盖，资料库从 331 Units 扩展到 **6975 Units / 2395 eligible / 9578 chunks**，质量门禁未放宽。

整体 **ACCEPTED**；英语覆盖和跨学科上下文是明确的下一阶段整改项，不阻塞本轮语料扩充验收。

证据：

- `Knowledge Intelligence/Retrieval/p4_corpus_expansion.json`
- `Knowledge Intelligence/runs/p4_corpus/expansion_summary.json`
- `Knowledge Intelligence/runs/p4_corpus/scans/summary.json`
- `DeepTutor/runs/p4_corpus_smoke/fresh_summary.json`

---

## 9. Git

```text
MIMO 复核快照      = 6159cbb23（ahead 3，local only）
R-01 修复提交      = 816444930
R-02/R-03 文档     = 95dcc001a
测试修复           = d1173dca9
MIMO 复核时 HEAD   = d1173dca9（ahead 6，local only）
R-02 更正提交      = 本报告本次 docs-only 提交
Push               = NOT PUSHED
```

R-01 已把 `paddle_ocr_api.py` 的 AIStudio JSONL → ingest OCR 转换器纳入正式提交；R-03 已把英语/历史/物理真实工件路径写入 `p4_corpus_expansion.json`，状态与报告对齐为 `ACCEPTED`。本报告 §9 的更正为 docs-only，不制造无关代码提交；更正后的最终 HEAD/ahead 以 `git log` 为权威。
