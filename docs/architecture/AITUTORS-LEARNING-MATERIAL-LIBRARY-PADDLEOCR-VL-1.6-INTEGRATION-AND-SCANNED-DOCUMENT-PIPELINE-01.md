# AITUTORS-LEARNING-MATERIAL-LIBRARY-PADDLEOCR-VL-1.6-INTEGRATION-AND-SCANNED-DOCUMENT-PIPELINE-01

## DSH 任务报告（修订版）

- Task: `AITUTORS-LEARNING-MATERIAL-LIBRARY-PADDLEOCR-VL-1.6-INTEGRATION-AND-SCANNED-DOCUMENT-PIPELINE-01`
- Executor: DSH
- Date: 2026-12-05
- Baseline: P1 ACCEPTED / P2 ACCEPTED / P4.1 ACCEPTED / P3 ACCEPTED
- Independent review: MIMO（PENDING）
- Final acceptance: Owner（PENDING）
- Overall: **CONDITIONAL_ACCEPT**

```text
P0_FALLBACK_AUDIT       = PASS
P1_OCR_TRANSPORT        = PASS（项目既有 AIStudio API）
P2_BENCHMARK            = PASS（23 页字段级 GT）
P3_INTEGRATION           = PASS（版本化增量）
P4_QUALITY_GATES         = PASS（公式 + p30 layout gate）
P5_REGRESSION            = PASS
P5_DATA_SAFETY           = PASS
P6_GIT                   = PARTIAL（local only; no push）
DSH_FINAL                = CONDITIONAL_ACCEPT
```

---

## 1. 执行摘要

扫描资料链路已经从 Windows OCR 切换到项目既有的 **PaddleOCR-VL-1.6 AIStudio OCR API**，并以版本化增量方式接入 Learning Material Library。

需要明确纠正本轮前期的一个错误方向：**本机 PaddlePaddle/PaddleOCR 部署是不必要的绕路。** 项目在 `Preprocessing/ocr_service/` 和 `Preprocessing/knowledge_foundation/_ocr_work/` 中已经有正式的 API 调用和现成工件；本机部署已从生产路径移除并从数据库回滚。

当前生产数据：

```text
ocr_run_id     pvl16-api-425bfc
material       lm-425bfc002d693273
transport      aistudio_api
pages          18-40（23 页）
units          130
chunks         176
trusted        18
```

旧 P3 的 201 个 Units 未被覆盖；全库由 201 增至 331 Units，eligible 100 增至 118。

---

## 2. P0 — Windows OCR fallback 审计

### 2.1 继承点

| 文件 | 作用 |
|---|---|
| `Knowledge Intelligence/Retrieval/material_ingest.py` | 原 `OCR_SCRIPT` / `use_ocr` / `extract_ocr_pdf` 生产入口 |
| `Knowledge Intelligence/Retrieval/win_ocr_pages.ps1` | Windows.Media.Ocr 实现 |
| `Knowledge Intelligence/Retrieval/material_library.py` | 旧 OCR 默认 metadata |
| `Knowledge Intelligence/Teaching Materials/build_tm_0_1.py` | 早期 `windows_media_ocr` 来源 |
| `Knowledge Intelligence/Teaching Materials/teaching_materials/materials.py` | 旧 OCR 元数据 |

原状态没有硬性 guard：扫描导入可以静默沿用 Windows OCR 工件。

### 2.2 修复后的规则

- `--ocr` 必须提供 PaddleOCR-VL v1.6 工件；
- `transport` 必须是 `aistudio_api`；
- 缺失或版本不符 → 直接报错，无静默 fallback；
- Windows OCR 仅保留 `--allow-windows-ocr-diagnostic`，不能成为 trusted 候选；
- 本地 Paddle 工件仅能通过 `--allow-local-paddle-diagnostic` 做诊断，不能进入正式导入。

---

## 3. P1 — 使用既有 AIStudio API

### 3.1 API 契约

```text
endpoint: https://paddleocr.aistudio-app.com/api/v2/ocr/jobs
model:    PaddleOCR-VL-1.6
提交:     multipart PDF + model + optionalPayload
轮询:     GET JOB_URL/{jobId}
结果:     resultUrl.jsonUrl → raw JSONL
```

Token 来源：

1. `OCR_API_TOKEN`；
2. `~/.aitutors/ocr_token`；
3. `ARCHIVE/Aitutors-preprocessing/data/.ocr_config`。

### 3.2 现成工件

```text
Preprocessing/knowledge_foundation/_ocr_work/paddle_results/化学/part_0001/
├── raw.jsonl     25 个 job × 4 页 = 100 页
├── part.md       <!-- page N --> 分页
└── part_meta.json
```

源 PDF：

```text
2025版《高中知识清单》化学 新教材版全国通用.pdf
sha256: 425bfc002d6932730bde785cc85b82a7f8ef826aa71e0f16aaceb1d002e348c4
```

本次使用其中 PDF 18–40 页，共 23 页，不触发本机模型推理。

### 3.3 本地部署的处理

本机 `.venv_paddle`、`runs/paddlex_cache`、`runs/cudnn`、`runs/cuda12` 已删除；数据库中本地 variant 已回滚。`paddle_ocr_pipeline.py` 与 `paddle_batch_runner.py` 仅保留为诊断代码，并在模块说明中标注不得用于生产。

---

## 4. P2 — 23 页字段级基准

### 4.1 Ground Truth 范围

GT 覆盖全部 23 页，字段包括：

- 印刷页码；
- 页面标题；
- 关键术语；
- 公式；
- 阅读顺序。

**说明：这是字段级基准，不是全文逐字 CER 转录。** 报告不宣称整体字符准确率。

### 4.2 结果

| 指标 | PaddleOCR-VL API | Windows OCR |
|---|---|---|
| 标题命中率 | **0.9688** | 0.6250 |
| 关键术语命中率 | **1.0000** | 0.9565 |
| 公式检查 | **3/4** | 1/4 |
| 阅读顺序 | 1/2 | 1/2 |
| 文本量 | 57,880 chars | 47,565 chars |

### 4.3 关键失败

**p33 化学式**

PDF 原文：

```text
3O₂ → 2O₃
```

API 输出：

```text
30₂ ... 20₃
```

`O` 被读成 `0`，对应 Unit 被 `formula_fact_risk` gate 拒绝。

**p30 阅读顺序**

API 输出仍把右栏“知识拓展”排在左栏“关键能力”之前；p30 不作为可信内容。

结论：API 明显优于 Windows OCR，但**不是无条件正确**。

---

## 5. P3 — 版本化接入

### 5.1 Schema

```sql
material_ocr_run (
  run_id, material_id, engine, pipeline_version, model_dir,
  layout_model_dir, device, artifact_sha256, page_count,
  status, manifest, created_at
)

material_unit.ocr_run_id TEXT NULL
```

### 5.2 本次运行

```text
run_id        pvl16-api-425bfc
material_id   lm-425bfc002d693273
engine        PaddleOCR-VL
version       v1.6
transport     aistudio_api
pages         18-40
artifact_sha  bb4d7c3c497cd875c9e2c473b059408877144a91664c8e6e645a63cebfee71f6
payload_sha   2877fd7510dbdeff90589b7d023e1127c01da51748a891cd5fe932c1c66ca921
units         130
chunks        176
trusted       18
```

Unit ID 使用 `tmu-pvl16-…` 前缀，避免覆盖旧的 `tmu-…`。

### 5.3 历史数据

```text
旧 P3 知识清单 Units   64
旧状态                 35 ocr_rejected + 29 ocr_unverified
旧 trusted             0
旧全库 Units           201
```

新 run 只新增自己的 Units/Chunks；旧 Units 未删除、未改状态。

### 5.4 全库结果

```text
units            201 → 331
eligible         100 → 118
chunks           286 → 462
index            331 teaching_material
ocr_runs         1（pvl16-api-425bfc）
```

### 5.6 运行记录元数据修正（MIMO D-01 / D-02）

MIMO 复核发现运行记录把 Unit 数量当成了页面数量，并把 API 运行记录成了本地 GPU：

| 字段 | 修正前 | 修正后 |
|---|---|---|
| `page_count` | 130 | **23** |
| `unit_count` | 不存在 | **130** |
| `pdf_page_start/end` | manifest 缺失 | **18 / 40** |
| `transport` | 缺失 | **aistudio_api** |
| `endpoint` | 缺失 | **https://paddleocr.aistudio-app.com/api/v2/ocr/jobs** |
| `device` | `gpu` | **NULL** |
| `model_dir` | 本地 Paddle 路径 | **NULL** |
| `layout_model_dir` | 本地 Paddle 路径 | **NULL** |

数据库实测行：

```text
run_id       pvl16-api-425bfc
engine       PaddleOCR-VL
version      v1.6
transport    aistudio_api
endpoint     https://paddleocr.aistudio-app.com/api/v2/ocr/jobs
device       NULL
model_dir    NULL
layout_dir   NULL
page_count   23
unit_count   130
status       completed
```

`material_ocr_run` 新增 `transport`、`endpoint`、`unit_count` 列；`page_count` 改为 `len(distinct unit.page)`，`unit_count` 为 Unit 数。API 运行不再记录任何本地模型路径。manifest 同步保存 `page_count=23`、`unit_count=130`、`pdf_page_start/end=18/40`，不写 token 或认证信息。

**哈希口径（R-01）：** `artifact_sha256` 现在标识当前工件文件的实际字节：

```text
artifact_sha256 = bb4d7c3c497cd875c9e2c473b059408877144a91664c8e6e645a63cebfee71f6
artifact_path   = Knowledge Intelligence/runs/p3_paddle/api_ocr.json
payload_sha256  = 2877fd7510dbdeff90589b7d023e1127c01da51748a891cd5fe932c1c66ca921
```

`payload_sha256` 是文件内部对 `pages` 内容载荷的哈希（历史字段 `sha256`），因此与文件字节哈希不同；DB、manifest、integration JSON 三处均记录两者，外部可直接对盘上文件计算 `artifact_sha256` 复核。

P0 快照已标注 `superseded_by: p3_paddle_p1_environment.json`，并记录本地 Paddle 安装为 `rolled_back` 的历史状态。

### 5.7 Chat 引用验证

```text
场景 P：胶体的介稳性是什么？
结果：PASS
has_sources=true
cites_qingdan=true
page_24=true
```

证据：`DeepTutor/runs/p3_chat_e2e/P.json`、`P.png`。

---

## 6. P4 — 质量门禁

| Gate | 规则 | 结果 |
|---|---|---|
| 公式 gate | `30...20` + 同素异形体/臭氧/一定条件 → rejected | API p33 Unit 已拒绝，`formula_fact_risk` |
| p30 layout gate | p30 底部两栏顺序错误 → 不暴露 trusted p30 Unit | 已记录 `layout_order_risk_p30` |
| transport gate | 非 `aistudio_api` 拒绝 | 本地 Paddle 工件不能进入正式导入 |
| Windows OCR | 仅诊断 | 不能成为 trusted 候选 |
| 旧 trust 撤销 | 旧 p30/p33 保持不可信 | 未被新 run 复活 |

---

## 7. P5 — 回归与数据保护

### 7.1 回归

```text
Paddle/API + 撤销 + material 测试   44 passed
P4.1 Chat/Orchestrator              42 passed
```

覆盖：

- API transport / fail-closed guard；
- 本地 Paddle 工件拒绝；
- 旧 OCR trust 撤销；
- P3 跨页关系；
- P1/P2 material；
- P4.1 Chat/Orchestrator。

### 7.2 数据保护

```text
QCore production   175/193/175/375/424/193/796/133/585
published          169 / 6，DELTA 0
Learning records   10/10/0
KFC manifest       9cbc31c3d7a8f8ba（未变）
V0.1 usable        56076aee5556b3dc（未变）
MinIO              7/7 hash 一致
Preprocessing      5c3f4d3 + 8 dirty（未动）
原始 PDF           SHA-256 未变
```

---

## 8. P6 — Git 与证据

```text
Root at MIMO review  = cd925c68d（ahead 13，local only）
Post-review commits   = 3f9845e 根目录清洁；9b53638 gitignore；元数据最终整改紧随其后
Root final           = 1d1f2b8b2（ahead 16，local only）
DeepTutor            = b474be4be
```

主要证据：

| 文件 | 内容 |
|---|---|
| `Retrieval/p3_paddle_integration.json` | API run、130 Units、旧历史不变、库统计 |
| `Retrieval/p3_paddle_api_benchmark_results.json` | API vs Windows 23 页字段级结果 |
| `Retrieval/p3_paddle_benchmark_gt.json` | 23 页 Ground Truth |
| `Retrieval/p3_paddle_p1_environment.json` | API transport 与本地部署撤销说明 |
| `Retrieval/p3_paddle_p0_audit.json` | Windows OCR fallback 审计 |
| `Retrieval/paddle_ocr_api.py` | API 提交/轮询/解析客户端 |
| `Retrieval/material_ingest.py` | transport guard + 版本化 variant 插入 |
| `DeepTutor/runs/p3_chat_e2e/P.json` | Chat p24 引用证据 |

---

## 9. 仍存在的限制

1. **p33 公式仍错**：API 也把 `3O₂ → 2O₃` 读成 `30₂ ... 20₃`，只能靠 gate 拒绝。
2. **p30 阅读顺序仍错**：当前是人工确认后的定向 gate，不是通用自动检测。
3. **Benchmark 是字段级 GT**：不是全文 CER，不能宣称整体字符准确率。
4. **Windows OCR 代码仍保留**：仅诊断，不能进入 trusted；后续可移到 diagnostics。
5. **扫描覆盖有限**：仅知识清单 18–40 页；其他扫描资料仍需逐本走 API。
6. **远端未推送**：需 Owner 单独授权。
7. **P3 历史虽未覆盖，但库总量已变化**：201 → 331 Units 是版本化新增，不是历史重写。

---

## 10. 验收清单

| ID | 检查项 | 状态 |
|---|---|---|
| P0 | Windows OCR fallback 审计 | PASS |
| P1 | 使用既有 AIStudio PaddleOCR-VL-1.6 API | PASS |
| P2 | 20–30 页真实基准（23 页字段级 GT） | PASS |
| P3 | fail-closed、版本化、旧历史不变 | PASS |
| P4 | 公式/版面/transport gate | PASS |
| P5 | 回归测试 | PASS |
| P5 | 数据保护 | PASS |
| P6 | 本地提交 | PASS |
| P6 | 远端推送 | NOT DONE（按约束不 push） |
| — | MIMO 独立复核 | PENDING |
| — | Owner 最终裁决 | PENDING |

---

## 11. 结论

扫描链路已改为项目既有的 **PaddleOCR-VL-1.6 AIStudio API**，本地部署已撤销；版本化增量接入保留了 P3 历史，同时让新的可信扫描内容进入 Chat 引用链。

由于 p33 公式和 p30 版面仍暴露模型边界，且基准为字段级 GT，本任务结论保持 **CONDITIONAL_ACCEPT**；D-01/D-02 已完成修正，等待 MIMO 对元数据最终整改做独立复核，再由 Owner 裁决。
