# AITUTORS-LEARNING-MATERIAL-LIBRARY-REAL-CORPUS-EXPANSION-AND-COVERAGE-01

## DSH 任务报告

- Task: `AITUTORS-LEARNING-MATERIAL-LIBRARY-REAL-CORPUS-EXPANSION-AND-COVERAGE-01`
- Executor: DSH
- Date: 2026-12-05
- Baseline: Learning Material Library P1/P2/P3/P4.1 ACCEPTED；PaddleOCR-VL-1.6 ACCEPTED；学生真实使用验证 ACCEPTED
- Independent review: MIMO（PENDING）
- Owner acceptance: PENDING
- Overall: **PARTIAL**（12 份新 PDF 已导入；16 份新增扫描件因 OCR API token 401 未能处理）

```text
CORPUS_EXPANSION        = PARTIAL
SUBJECT_COVERAGE        = 9 / 9
NEW_PDFS_IMPORTED       = 12
CHEMISTRY_EXTENSION     = 1（p41-100）
RETRIEVAL_PROBES        = 8 / 9
BROWSER_SMOKE           = PASS（fresh-page math/history/politics）
QUALITY_GATE            = PASS（未放宽）
DATA_PROTECTION         = PASS
MIMO_REVIEW             = PENDING
```

---

## 1. 执行摘要

按 Owner 指示，本轮从 `Knowledge Intelligence/tests/教辅书` 和 Preprocessing 既有 AIStudio OCR 工件中导入代表性真实资料，未引入新的 OCR/Embedding/RAG 技术。

本轮新增：

- 8 份「2025版 高中知识清单」API OCR 工件（数学、语文、英语、物理、生物、历史、地理、政治），每份前 100 页；
- 3 份原生文本 PDF（数学 58 讲、化学知识点总结、化学知识串讲）；
- 1 份数学回归教材（学军中学，文本 PDF）；
- 1 个化学知识清单 p41–100 版本化扩展（同一 PDF 的新 OCR run）。

当前资料库：

```text
materials   19
units       6333
eligible    2276
chunks      8851
```

9 个学科全部覆盖：数学、语文、英语、物理、化学、生物、历史、地理、政治。

**关键限制：** 新增的 16 份扫描版《通关宝典》未导入。AIStudio OCR API 当前返回：

```text
HTTP 401 Unauthorized
```

因此本轮没有重跑 PaddleOCR，也没有把 16 份扫描新书写入资料库；只使用了已有 API 工件与文本 PDF。

---

## 2. 新增资料清单

| 学科 | 资料 | 类型 | 页/范围 | Units | Eligible |
|---|---|---|---|---|---|
| 数学 | 高中数学【58讲大招390例】解析版 | solution_book | 416 | 416 | 400 |
| 数学 | 学军中学 高中数学回归教材 | reference | 109 | 54 | 0 |
| 数学 | 2025版 高中知识清单 数学 | knowledge_notes | 1–100 | 473 | 9 |
| 语文 | 2025版 高中知识清单 语文 | knowledge_notes | 1–100 | 521 | 128 |
| 英语 | 2025版 高中知识清单 英语 | knowledge_notes | 1–100 | 441 | 4 |
| 物理 | 2025版 高中知识清单 物理 | knowledge_notes | 1–100 | 477 | 56 |
| 化学 | 2026高考化学知识点考点归纳总专题 | knowledge_notes | 500 | 800 | 699 |
| 化学 | 备战2025高考 化学知识串讲 | knowledge_notes | 347 | 522 | 480 |
| 化学 | 知识清单 化学 p41–100 扩展 | knowledge_notes | 41–100 | 346 | — |
| 生物 | 2025版 高中知识清单 生物 | knowledge_notes | 1–100 | 596 | 82 |
| 历史 | 2025版 高中知识清单 历史 | knowledge_notes | 1–100 | 459 | 93 |
| 地理 | 2025版 高中知识清单 地理 | knowledge_notes | 1–100 | 428 | 73 |
| 政治 | 2025版 高中知识清单 政治 | knowledge_notes | 1–100 | 469 | 112 |

说明：

- 「知识清单」使用 Preprocessing 已有的 PaddleOCR-VL-1.6 AIStudio 工件（`part_0001/part.md`），未调用新 API；
- 化学 p41–100 是对既有化学知识清单的版本化扩展，不覆盖旧 Units；
- 文本 PDF 走 PDF text 抽取，不经过 OCR；
- 16 份新增扫描《通关宝典》未导入（token 401）。

---

## 3. OCR 与质量门禁

未放宽质量门禁：

- API 知识清单中有大量 `ocr_unverified` / `ocr_rejected`，没有自动提升为 trusted；
- 数学 473 Units 中只有 9 个 eligible；
- 英语 441 Units 中只有 4 个 eligible；
- 文本 PDF 的 accepted 状态来自 PDF text，不是 OCR；
- p30/p33 旧撤销状态未改变。

这说明扩充后仍然遵守“未验证内容不进入可信检索”。

---

## 4. 跨学科检索抽查

使用真实检索服务，按学科查询：

| 学科 | 查询 | 命中 | 结果 |
|---|---|---|---|
| 数学 | 三角函数的诱导公式 | 高中数学 58 讲 p124 等 | PASS |
| 语文 | 常见俗语 | 语文知识清单 p32 | PASS |
| 英语 | 形容词排列顺序 | 无 | **FAIL（覆盖不足）** |
| 物理 | 带电粒子在磁场中运动 | 5·3A 物理 p12 等 | PASS |
| 化学 | 化学平衡 | 化学知识串讲 p179 等 | PASS |
| 生物 | 基因分离定律 | 5·3B 生物 p5 | PASS |
| 历史 | 辛亥革命 | 历史知识清单 p96/p97 | PASS |
| 地理 | 等高线 | 地理知识清单 p21 + 5·3B | PASS |
| 政治 | 新民主主义革命 | 政治知识清单 p30/p32/p35 | PASS |

```text
8 / 9 discipline probes hit
```

英语是当前最明显的覆盖缺口：新知识清单的语法内容大多被质量门禁判为 unverified/rejected，可信 Unit 只有 4 个，普通语法查询可能无命中。

---

## 5. 学生端冒烟

真实入口：`http://127.0.0.1:3000/student/chat`

| 查询 | 结果 | 耗时 | 来源 |
|---|---|---|---|
| 辛亥革命的意义是什么？ | PASS | 20s | 历史知识清单 p92/96/97 |
| 三角函数的诱导公式是什么？（fresh page） | PASS | 15s | 高中数学 58 讲 p124 等 |
| 新民主主义革命是什么？（fresh page） | PASS | 16s | 历史知识清单 p92 |

注意：

- 在同一会话中先问历史、再问政治时，政治问题沿用了历史来源（跨学科上下文污染）；
- fresh page 后数学/政治均正常返回；
- 这说明跨学科连续追问需要明确学科切换策略，当前不应把同会话跨学科结果当作稳定能力。

---

## 6. 数据保护

```text
QCore production   175/193/175/375/424/193/796/133/585
Published          169 / 6，DELTA 0
Learning records   10/10/0
KFC manifest       9cbc31c3d7a8f8ba（未变）
V0.1 usable        56076aee5556b3dc（未变）
MinIO              19/19 materials hash 一致
原始 PDF           SHA-256 未变
Preprocessing      5c3f4d3 + 8 dirty（未动）
Chat sessions      117 / messages 247（本轮真实测试产生）
```

新增 MinIO 对象均为本轮新增资料；旧 7 份资料未被覆盖。

---

## 7. 未完成与阻塞

### 7.1 新增 16 份扫描《通关宝典》未导入

原因：

```text
AIStudio OCR API -> HTTP 401 Unauthorized
```

现有 token 来源（ARCHIVE 配置）已失效；`~/.aitutors/ocr_token` 不存在。没有使用本地 Paddle fallback，也没有把未 OCR 文件伪装为已处理。

需要 Owner/MIMO 提供：

- 有效的 `OCR_API_TOKEN`，或
- 已 OCR 的对应工件。

拿到 token 后，按同一 API + fail-closed 管道逐本处理这 16 份文件，不需要改代码。

### 7.2 英语覆盖不足

英语知识清单 441 Units 只有 4 个 eligible；普通语法查询无命中。需要后续检查 unitization/quality gate，而不是降低门槛。

### 7.3 跨学科连续追问

同一会话内跨学科切换会沿用上一学科来源；需要明确“切换学科/新会话”策略。

---

## 8. 结论与建议

本轮完成了 12 份新 PDF 的导入和 9 学科覆盖，资料库从 331 Units 扩展到 6333 Units / 2276 eligible / 8851 chunks，质量门禁未被放宽。

但整体只能 **PARTIAL**：

1. 16 份新增扫描件因 API token 401 未导入；
2. 英语检索覆盖明显不足；
3. 跨学科连续追问存在上下文污染。

建议 Owner/MIMO 先提供有效 OCR API token，再补齐扫描件；之后再做英语和跨学科策略的定向整改，不要在本轮直接引入 Embedding/Reranker。

证据：

- `Knowledge Intelligence/Retrieval/p4_corpus_expansion.json`
- `Knowledge Intelligence/runs/p4_corpus/expansion_summary.json`
- `DeepTutor/runs/p4_corpus_smoke/fresh_summary.json`
