# AITUTORS-LEARNING-MATERIAL-LIBRARY-PADDLEOCR-VL-1.6-INTEGRATION-AND-SCANNED-DOCUMENT-PIPELINE-01 — DSH 执行报告

- Task: `AITUTORS-LEARNING-MATERIAL-LIBRARY-PADDLEOCR-VL-1.6-INTEGRATION-AND-SCANNED-DOCUMENT-PIPELINE-01`
- Executor: DSH
- Date: 2026-12-05
- Baseline: P1/P2/P4.1 ACCEPTED; P3 CONDITIONAL_ACCEPT; scanned OCR trust revoked
- MIMO review: PENDING
- Owner acceptance: PENDING
- Overall: **CONDITIONAL_ACCEPT**

```text
P0_FALLBACK_AUDIT          = PASS
P1_OCR_TRANSPORT           = PASS（existing Preprocessing AIStudio API）
P2_BENCHMARK               = PASS（23 页字段级 GT）
P3_INTEGRATION              = PASS（版本化增量，不改旧 Unit）
P4_QUALITY_GATES            = PASS（公式 + p30 layout gate）
P5_REGRESSION               = PASS（41 material + 42 P4.1）
P5_DATA_SAFETY              = PASS
P6_GIT                      = PARTIAL（local only; no push）
DSH_FINAL                   = CONDITIONAL_ACCEPT
```

## 1. Executive Summary

扫描链路已切到项目既有的 **PaddleOCR-VL-1.6 AIStudio OCR API**，不再使用本机 PaddlePaddle 部署。

需要明确纠正：本轮前期曾错误地在本机安装 PaddlePaddle/PaddleOCR 并跑 GPU 推理，这是一次多余的诊断绕路。`Preprocessing/ocr_service/batch_convert_pdf.py` 与 `Preprocessing/knowledge_foundation/_ocr_work/ocr_parts.py` 已经定义了 `https://paddleocr.aistudio-app.com/api/v2/ocr/jobs` + `PaddleOCR-VL-1.6` 的正式调用方式，且本项目知识清单已有该 API 的现成工件：

```text
Preprocessing/knowledge_foundation/_ocr_work/paddle_results/化学/part_0001/
```

本机环境（`.venv_paddle`、本地模型缓存、本地推理 runner）已从生产路径移除；数据库中的本地 variant 已回滚。

## 2. P0 — Windows OCR fallback 审计

发现点：

| 文件 | 作用 |
|---|---|
| `Retrieval/material_ingest.py` | 原 `OCR_SCRIPT/use_ocr/extract_ocr_pdf` 生产入口 |
| `Retrieval/win_ocr_pages.ps1` | Windows.Media.Ocr 实现 |
| `Retrieval/material_library.py` | 旧 OCR 默认 metadata |
| `Teaching Materials/build_tm_0_1.py` | 早期 `windows_media_ocr` |
| `Teaching Materials/.../materials.py` | 旧 OCR 元数据 |

原状态：没有 guard，扫描导入可以静默使用 Windows OCR。

现在：

- `--ocr` 必须提供 PaddleOCR-VL v1.6 **AIStudio API** 工件；
- `transport` 必须是 `aistudio_api`，否则拒绝；
- Windows OCR 仅保留 `--allow-windows-ocr-diagnostic`，不能成为 trusted 候选；
- 本地 Paddle 工件仅能通过 `--allow-local-paddle-diagnostic` 做诊断，不能进入正式导入。

## 3. P1 — 使用既有 AIStudio API

API 契约（现有代码已实现）：

```text
endpoint: https://paddleocr.aistudio-app.com/api/v2/ocr/jobs
model:    PaddleOCR-VL-1.6
token:    OCR_API_TOKEN 或 ~/.aitutors/ocr_token 或 ARCHIVE 配置
poll:     JOB_URL/{jobId}
```

知识清单化学 `part_0001` 的 API 工件：

```text
source:     2025版《高中知识清单》化学 新教材版全国通用.pdf
source_sha: 425bfc002d6932730bde785cc85b82a7f8ef826aa71e0f16aaceb1d002e348c4
pages:      1-100
raw:        raw.jsonl（25 个 job，每 job 4 页）
markdown:   part.md（<!-- page N --> 分页）
```

本次使用该 API 工件中 PDF 18–40 页，共 23 页，**不再触发本机模型推理**。

## 4. P2 — 23 页字段级基准

Ground Truth：印刷页码、标题、关键术语、公式、阅读顺序；不是全文 CER。

| 指标 | PaddleOCR-VL API | Windows OCR |
|---|---|---|
| 标题命中率 | **0.9688** | 0.6250 |
| 关键术语命中率 | **1.0000** | 0.9565 |
| 公式检查 | **3/4** | 1/4 |
| 阅读顺序 | 1/2 | 1/2 |
| 文本量 | 57,880 chars | 47,565 chars |

关键失败：

- p33：`3O₂ → 2O₃` 仍被识别为 `30₂ ... 20₃`，对应 Unit 被公式 gate 拒绝；
- p30：API 输出仍把右栏“知识拓展”排在左栏“关键能力”之前，p30 Unit 不作为可信内容。

结论：API 比 Windows OCR 明显更好，但**不是无条件正确**；公式和版面 gate 必须保留。

## 5. P3 — 版本化接入（API 工件）

Schema：

```sql
material_ocr_run (
  run_id, material_id, engine, pipeline_version, model_dir,
  layout_model_dir, device, artifact_sha256, page_count, status, manifest, created_at
)
material_unit.ocr_run_id TEXT NULL
```

本次运行：

```text
run_id       = pvl16-api-425bfc
material_id  = lm-425bfc002d693273
engine       = PaddleOCR-VL
version      = v1.6
transport    = aistudio_api
pages        = 18-40 (23)
artifact_sha = 2877fd7510dbdeff90589b7d023e1127c01da51748a891cd5fe932c1c66ca921
units        = 130
chunks       = 176
trusted      = 18
```

旧 P3 64 个扫描 Unit 完全保留：

```text
35 ocr_rejected + 29 ocr_unverified，trusted 0
old total units: 201
```

全库实测：

```text
units 331 / eligible 118 / chunks 462
index teaching_material 331
ocr_runs 1（pvl16-api-425bfc）
```

Chat 验证：

```text
P: 胶体的介稳性是什么？
PASS: has_sources=true, cites_qingdan=true, page_24=true
```

## 6. P4 — 质量门禁

1. **公式 gate**：`30...20` + 同素异形体/臭氧/一定条件 → `ocr_rejected`；API p33 臭氧 Unit 已拒绝，原因 `formula_fact_risk`。
2. **p30 layout gate**：API p30 底部两栏顺序错误，p30 Units 不作为可信内容；已记录 `layout_order_risk_p30`。
3. **transport gate**：非 `aistudio_api` 的 Paddle 工件默认拒绝；本地 Paddle 仅诊断。
4. **Windows OCR**：仅诊断，不能进入 trusted 候选。

## 7. P5 — 回归与数据保护

```text
Paddle/API + 撤销 + material 测试   41 passed
P4.1 Chat/Orchestrator              42 passed
```

数据保护：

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

## 8. P6 — Git

```text
Root HEAD        = 32f96db61（本报告提交后增加 docs commit）
Root ahead       = 11（local only，无 push）
DeepTutor HEAD   = b474be4be
```

## 9. 仍存在的限制

1. p33 公式仍错：API 也把 `3O₂ → 2O₃` 读成 `30₂ ... 20₃`，只能靠 gate 拒绝。
2. p30 阅读顺序仍错：API 的输出顺序与本地 Paddle 类似，当前是人工确认后的定向 gate。
3. Benchmark 是 23 页字段级 GT，不是全文 CER。
4. Windows OCR 代码仍在仓库中作为诊断工具；后续应移动到 diagnostics 或彻底移除。
5. 仅知识清单 18–40 页；其他扫描资料仍需通过同一 API 逐本处理。
6. 远端未推送，需 Owner 单独授权。

## 10. 结论

正式扫描链路已改为项目既有的 Preprocessing AIStudio PaddleOCR-VL-1.6 API，本地 Paddle 部署已退出生产路径并从数据库回滚；旧 P3 历史未被覆盖。由于 p33 公式和 p30 版面仍暴露模型边界，最终状态为 **CONDITIONAL_ACCEPT**，需要 MIMO 独立复核。
