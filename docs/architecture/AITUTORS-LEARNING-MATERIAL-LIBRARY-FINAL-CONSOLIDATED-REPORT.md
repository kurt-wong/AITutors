# AITUTORS Learning Material Library — 完整交付报告

## 1. 报告范围

本报告汇总 Learning Material Library 从 P1 到真实语料扩充的完整状态，覆盖：

- P1：材料库最小真实样本与端到端接入；
- P2：代表性真实语料扩充与质量验证；
- P3：可信 OCR、跨页问答关系、检索与 Chat 健壮性；
- P4.1：Unified Retrieval 与教学集成；
- PaddleOCR-VL-1.6 AIStudio API 正式接入；
- OCR Run 元数据与 provenance 收尾；
- 学生真实使用验证；
- 真实语料扩充与 9 学科覆盖；
- Git 提交、推送与远端固化。

本报告只陈述当前仓库、数据库、工件与已验证结果；不把本地提交当作已推送，不把单测通过当作学生端已验证。

---

## 2. 当前总体状态

```text
P1                      ACCEPTED
P2                      ACCEPTED
P3                      ACCEPTED
P4.1                    ACCEPTED
PaddleOCR-VL-1.6 集成   ACCEPTED
学生真实使用验证        ACCEPTED
真实语料扩充             ACCEPTED（语料本体）
MIMO 最终复读           ACCEPTED（R-01–R-04 全 CLOSED）
OWNER 终裁              ACCEPTED（2026-12-05）
```

当前资料库：

```text
materials   25
units       6975
eligible    2395
chunks      9578
学科        9 / 9
```

---

## 3. 技术链路

```text
原始 PDF
  → PaddleOCR-VL-1.6 AIStudio API（扫描件）
     或 PDF text（原生文本）
  → 版本化 OCR Run / OCR 工件
  → Learning Material Unit / Chunk
  → 质量门禁（trusted / unverified / rejected）
  → SQLite FTS Retrieval
  → Unified Retrieval
  → DeepTutor Chat
  → 来源 footer（书名/章节/unit/PDF页）
```

正式 OCR 入口：

```text
endpoint: https://paddleocr.aistudio-app.com/api/v2/ocr/jobs
model:    PaddleOCR-VL-1.6
```

Windows OCR 和本地 Paddle 仅诊断，不进入正式生产链路。

### OCR token 规则

`OCR_API_TOKEN` 位于 Windows User 环境变量，不在 DSH 进程环境。调用 API 前必须：

```powershell
$env:OCR_API_TOKEN = [Environment]::GetEnvironmentVariable('OCR_API_TOKEN','User')
```

不使用 ARCHIVE `.ocr_config` 旧 token，不记录 token 值。该规则已固化到 `AGENTS.md` §5.1 与 `.agents/memory/MEMORY.md`。

---

## 4. 资料规模

### 4.1 当前基线

| 项 | 数值 |
|---|---|
| materials | 25 |
| units | 6975 |
| eligible | 2395 |
| chunks | 9578 |
| 学科 | 化学、历史、地理、政治、数学、物理、生物、英语、语文 |
| 旧扫描知识清单 | 64 units（35 rejected + 29 unverified + 0 trusted） |
| p30/p33 撤销单元 | 仍 `ocr_unverified / eligible=false` |

### 4.2 本轮新增 18 份 PDF

- 8 份「2025版 高中知识清单」AIStudio API 工件（数学、语文、英语、物理、生物、历史、地理、政治）；
- 3 份原生文本 PDF（数学 58 讲、化学知识点总结、化学知识串讲）；
- 1 份数学回归教材（学军中学）；
- 6 份扫描《通关宝典》（语文阅读、英语语法、物理思维导图、生物图解、历史图解、政治模板）；
- 另有化学知识清单 p41–100 版本化扩展，不覆盖旧 Units。

资料库从：

```text
331 units / 118 eligible / 462 chunks
```

扩展到：

```text
6975 units / 2395 eligible / 9578 chunks
```

---

## 5. OCR 与质量门禁

### 5.1 OCR Run 记录

`material_ocr_run` 记录真实 transport：

```text
engine            PaddleOCR-VL
pipeline_version  v1.6
transport         aistudio_api
endpoint          https://paddleocr.aistudio-app.com/api/v2/ocr/jobs
device            NULL
model_dir         NULL
layout_model_dir  NULL
```

扫描批次同时记录 `page_count`（PDF 页数）与 `unit_count`（生成 Unit 数），不把 Unit 数当页数。

### 5.2 质量结果

- 数学知识清单 473 units → 9 eligible；
- 英语知识清单 441 units → 4 eligible；
- 英语语法扫描 194 units → 1 eligible；
- 物理思维导图 8 units → 0 eligible；
- 扫描件中大量表格、公式、图解被 `ocr_unverified` / `ocr_rejected`；
- 文本 PDF 的 accepted 来自 PDF text，不是 OCR；
- 未因扩容降低 gate，未把 rejected 内容自动恢复 trusted。

### 5.3 已知模型边界

- p33：`3O₂ → 2O₃` 仍会被识别成 `30₂ ... 20₃`，对应 Unit 被公式 gate 拒绝；
- p30：底部两栏阅读顺序仍错误，相关 Unit 不作为可信内容；
- 这两类边界没有被“换引擎”掩盖。

---

## 6. 检索与 Chat 验证

### 6.1 P3 Chat

- 13 个浏览器场景 A–M 通过；
- 慢响应/超时提示、刷新恢复、无匹配拒答、来源 footer 均验证；
- H strict 在无材料时明确说明证据不足。

### 6.2 学生真实使用验证（7 场景）

```text
V1-V7 = 7/7 PASS
来源页码 13/13 一致
console errors 0
```

覆盖：

- 扫描知识清单 p24；
- 知识清单 + 5·3B 跨资料；
- QCore/教学资料；
- p30/p33 不可信边界；
- 无材料严格拒答 + AI 标注；
- 连续追问来源保持；
- 完成后刷新。

### 6.3 语料扩充后的检索抽查

```text
数学、语文、物理、化学、生物、历史、地理、政治 = 命中
英语 = 未命中（覆盖缺口）
```

学生端 fresh-page：

```text
辛亥革命             PASS 20s，历史知识清单 p92/96/97
三角函数诱导公式     PASS 15s，高中数学58讲 p124
新民主主义革命       PASS 16s，历史知识清单 p92
```

已知限制：

- 同一会话先历史后政治，政治问题会沿用历史来源；
- 首次数学冒烟曾 247s 无 footer，fresh page 15s PASS；
- 英语普通语法查询仍可能无 trusted 命中。

---

## 7. 数据保护

```text
QCore production   175 / 193 / 175 / 375 / 424 / 193 / 796 / 133 / 585
Published          169 / 6，DELTA 0
Learning records   10 / 10 / 0
KFC manifest       9cbc31c3d7a8f8ba（未变）
V0.1 usable        56076aee5556b3dc（未变）
MinIO              25/25 materials hash 一致
原始 PDF           SHA-256 未变
Preprocessing      5c3f4d3 + 恰 8 modified（未动）
Chat sessions      119 / messages 251（真实测试产生）
```

---

## 8. Git 与远端

### 8.1 已推送基线

```text
Root origin/main       = f692ce213（finalization 报告提交）
DeepTutor fork branch   = ed65fbf68348690395a2863858201b958b0a65a3
Root Gitlink DeepTutor  = ed65fbf68348690395a2863858201b958b0a65a3
Preprocessing           = 5c3f4d388b01b38b9a06eafef7ae4cde1dd925f0 + 8 modified
```

DeepTutor 与 Root Gitlink 一致；Preprocessing 未提交、未推送。

### 8.2 语料扩充后的本地提交

语料扩充、OCR token 规则、R-01/R-02/R-03 修正均为本地提交，未 push：

```text
MIMO 复核快照      6159cbb23（ahead 3）
R-01               816444930
R-02/R-03          95dcc001a
测试修复            d1173dca9
MIMO 复核时 HEAD   d1173dca9（ahead 6）
```

本报告与 R-02 更正为 docs-only 提交；最终 HEAD/ahead 以 `git log` 为准。

**远端 Root 尚未包含语料扩充与 R-01–R-04 提交；Push = NOT PUSHED。**

---

## 9. MIMO 复核状态

### 已闭合

```text
R-01 paddle_ocr_api.py 未提交          CLOSED（816444930）
R-03 证据 artifact 路径/status          CLOSED
R-04 首次数学 247s 失败披露             CLOSED
```

### 本轮更正

```text
R-02 报告 Git 终态                     已改为
                                        HEAD=d1173dca9 / ahead=6
                                        R-01=816444930
                                        R-02/R-03=95dcc001a
                                        测试修复=d1173dca9
                                        Push=NOT PUSHED
```

2026-12-05 MIMO 复读结论：R-01–R-04 全部 **CLOSED**；真实语料扩充与完整交付报告均 **ACCEPTED**（回归 52 passed 由 MIMO 实跑）；`OWNER_ACCEPTANCE = PENDING` 交 Owner。

**OWNER_ACCEPTANCE = ACCEPTED（2026-12-05）。**

终裁时现场：HEAD `46e6b4b8f` / ahead 7 / local-only；远端基线 live 复核 Root `f692ce213`、DeepTutor `ed65fbf68`、Preprocessing `5c3f4d3`。终裁记录见 `AITUTORS-LEARNING-MATERIAL-LIBRARY-PHASE1-OWNER-CLOSURE-01.md`。**Push = NOT AUTHORIZED。**

---

## 10. 当前 OPEN

1. 英语 trusted 覆盖不足；
2. 跨学科同会话来源切换策略；
3. 剩余 10 份扫描《通关宝典》未导入；
4. 扫描公式/图表模型边界（p30/p33 类）；
5. 语料扩充提交未 push，等待 MIMO/Owner 授权；
6. P4.1 Chat 本轮仅采信既有 42 项回归，未单列复跑（MIMO 注）。

---

## 11. 证据索引

| 内容 | 路径 |
|---|---|
| P1 报告 | `docs/architecture/AITUTORS-LEARNING-MATERIAL-LIBRARY-P1-END-TO-END-INTEGRATION-01.md` |
| P2 报告 | `docs/architecture/AITUTORS-LEARNING-MATERIAL-LIBRARY-P2-REPRESENTATIVE-CORPUS-EXPANSION-AND-QUALITY-01.md` |
| P3 报告 | `docs/architecture/AITUTORS-LEARNING-MATERIAL-LIBRARY-P3-TRUSTED-OCR-CROSS-PAGE-RETRIEVAL-AND-CHAT-ROBUSTNESS-01.md` |
| Paddle 集成报告 | `docs/architecture/AITUTORS-LEARNING-MATERIAL-LIBRARY-PADDLEOCR-VL-1.6-INTEGRATION-AND-SCANNED-DOCUMENT-PIPELINE-01.md` |
| 学生验证报告 | `docs/architecture/AITUTORS-LEARNING-MATERIAL-LIBRARY-STUDENT-REAL-USAGE-VALIDATION-01.md` |
| 语料扩充报告 | `docs/architecture/AITUTORS-LEARNING-MATERIAL-LIBRARY-REAL-CORPUS-EXPANSION-AND-COVERAGE-01.md` |
| 最终固化报告 | `docs/architecture/AITUTORS-LEARNING-MATERIAL-LIBRARY-FINALIZATION-PUSH-AND-REMOTE-VERIFICATION-01.md` |
| 语料证据 | `Knowledge Intelligence/Retrieval/p4_corpus_expansion.json` |
| 学生验证证据 | `Knowledge Intelligence/Retrieval/p4_student_validation.json` |
| OCR provenance | `Knowledge Intelligence/Retrieval/p3_paddle_integration.json` |

---

## 12. 结论

Learning Material Library 已完成从技术链路到真实语料、学生端验证和远端固化的第一阶段闭环：

- P1/P2/P3/P4.1 通过并固化；
- PaddleOCR-VL-1.6 走正式 AIStudio API；
- 25 materials / 6975 units / 2395 eligible / 9578 chunks，9 学科覆盖；
- 质量门禁未放宽，未验证内容不进入 trusted；
- 数据保护无异常；
- 已推送基线为 Root `f692ce213` / DeepTutor `ed65fbf68`；
- 语料扩充与 R-01–R-04 修正为本地提交（终裁时 ahead 7），MIMO 复读与 Owner 终裁均已完成（ACCEPTED，2026-12-05）；**未 push**，等待单独推送授权。

下一阶段重点不是继续堆底层技术，而是英语覆盖、跨学科上下文策略和剩余扫描资料；在这些真实缺口有证据前，不引入 Embedding/Reranker。
