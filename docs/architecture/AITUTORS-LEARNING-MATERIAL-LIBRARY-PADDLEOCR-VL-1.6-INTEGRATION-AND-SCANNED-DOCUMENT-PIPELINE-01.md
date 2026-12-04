# AITUTORS-LEARNING-MATERIAL-LIBRARY-PADDLEOCR-VL-1.6-INTEGRATION-AND-SCANNED-DOCUMENT-PIPELINE-01 — DSH 执行报告

- Task: `AITUTORS-LEARNING-MATERIAL-LIBRARY-PADDLEOCR-VL-1.6-INTEGRATION-AND-SCANNED-DOCUMENT-PIPELINE-01`
- Executor: DSH
- Date: 2026-12-05
- Baseline: P1/P2/P4.1 ACCEPTED; P3 CONDITIONAL_ACCEPT; scanned OCR trust revoked
- MIMO review: PENDING
- Owner acceptance: PENDING
- Overall: **CONDITIONAL_ACCEPT**（pipeline 已切换并落库，但 p30/p33 仍暴露模型边界）

```text
P0_FALLBACK_AUDIT          = PASS
P1_ENVIRONMENT             = PASS（PaddleOCR-VL-1.6 GPU）
P2_BENCHMARK               = PASS（23 页字段级 GT，非全文 CER）
P3_INTEGRATION              = PASS（版本化增量，不改旧 Unit）
P4_QUALITY_GATES            = PASS（公式 + p30 layout gate）
P5_REGRESSION               = PASS（41 material + 42 P4.1）
P5_DATA_SAFETY              = PASS
P6_GIT                      = PARTIAL（local only; no push）
DSH_FINAL                   = CONDITIONAL_ACCEPT
```

## 1. Executive Summary

扫描链路已从 Windows OCR 正式切到 **PaddleOCR-VL-1.6 完整 layout + VLM 流程**，并以**版本化增量方式**接入 Learning Material Library：

- 同一个 PDF 保留 P3 的 64 个旧 OCR Units（全部不可信，历史不变）；
- 新增 172 个 PaddleOCR-VL Units，带 `ocr_run_id=pvl16-425bfc`；
- 全库 201 → 373 Units，eligible 100 → 110；
- Chat 已能引用新的可信扫描内容（知识清单 p24）。

但 PaddleOCR-VL 并非万能：

- p33 的 `3O₂ → 2O₃` 仍被识别成 `30₂ ... 20₃`，对应 Unit 被公式 gate 拒绝；
- p30 的底部两栏阅读顺序仍错误，对应 4 个 Unit 被 layout gate 降级。

因此“引擎切换”完成了，“无条件下可信”没有完成；质量门禁必须保留。

## 2. P0 — Windows OCR fallback 审计

发现点：

| 文件 | 作用 |
|---|---|
| `Retrieval/material_ingest.py` | 原 `OCR_SCRIPT/use_ocr/extract_ocr_pdf` 生产入口 |
| `Retrieval/win_ocr_pages.ps1` | Windows.Media.Ocr 实现 |
| `Retrieval/material_library.py` | 旧 OCR 默认 metadata |
| `Teaching Materials/build_tm_0_1.py` | 早期 `windows_media_ocr` |
| `Teaching Materials/.../materials.py` | 旧 OCR 元数据 |

原状态：**没有 guard**，扫描导入可以静默使用 Windows OCR。现已改为：

- `--ocr` 必须提供 **PaddleOCR-VL v1.6** 工件；
- 缺失或 engine/version 不符 → `RuntimeError`，不 fallback；
- Windows OCR 仅保留 `--allow-windows-ocr-diagnostic` 诊断路径，不能成为 trusted 候选。

## 3. P1 — PaddleOCR-VL-1.6 环境

```text
Python 3.12.9
PaddlePaddle 3.2.1 GPU (cu126)
PaddleOCR 3.8.0 / PaddleX 3.8.0
PaddleOCR-VL-1.6 + PP-DocLayoutV3
RTX 4060 8GB
```

GPU 运行时通过 NVIDIA redistributable 补齐 `cudnn64_9.dll`、`cublasLt64_12.dll`、`cudart64_12.dll`；模型缓存 1.97GB。

批量 PDF 18–40 共 23 页：

```text
总耗时 1497.9s
平均 64.9s/页
```

## 4. P2 — 23 页字段级基准

Ground Truth 覆盖全部 23 页，字段包括：印刷页码、标题、关键术语、公式、阅读顺序。**不是全文 CER 转录**，报告中明确标注。

| 指标 | PaddleOCR-VL | Windows OCR |
|---|---|---|
| 标题命中率 | **1.0000** | 0.6250 |
| 关键术语命中率 | **1.0000** | 0.9565 |
| 公式检查 | **2/4** | 1/4 |
| 阅读顺序 | 1/2 | 1/2 |
| 文本量 | 58,540 chars | 47,565 chars |

关键失败：

- p33：`3O₂ → 2O₃` → `30₂ ... 20₃`（`O` → `0`），两个引擎都错，Paddle 未修复；
- p30：Paddle 把右栏“知识拓展”排在左栏“关键能力”之前；Windows 在该页反而正确。

证据：`Retrieval/p3_paddle_benchmark_gt.json`、`p3_paddle_benchmark_results.json`。

## 5. P3 — 版本化接入（不覆盖历史）

新增 schema：

```sql
material_ocr_run (
  run_id, material_id, engine, pipeline_version, model_dir,
  layout_model_dir, device, artifact_sha256, page_count, status, manifest, created_at
)
material_unit.ocr_run_id TEXT NULL
```

本次运行：

```text
run_id       = pvl16-425bfc
material_id  = lm-425bfc002d693273
engine       = PaddleOCR-VL
version      = v1.6
pages        = 18-40 (23)
units        = 172
chunks       = 194
trusted      = 10
```

Unit ID 使用 `tmu-pvl16-…` 前缀，避免覆盖旧的 `tmu-…`；旧 64 个扫描 Unit 保持原状态：

```text
old knowledge-list: 35 ocr_rejected + 29 ocr_unverified，trusted 0
old total units: 201
```

全库实测：

```text
units 373 / eligible 110 / chunks 480
index teaching_material 373
ocr_runs 1
```

Chat 浏览器验证：

```text
P: 胶体的介稳性是什么？
PASS: has_sources=true, cites_qingdan=true, page_24=true
```

即新的 Paddle 可信内容已经进入学生端引用链。

## 6. P4 — 质量门禁

1. **臭氧公式 gate**：`30...20` + 同素异形体/臭氧/一定条件 → `ocr_rejected`；p33-u08 已拒绝，原因 `formula_fact_risk`。
2. **p30 layout gate**：Paddle 的 p30 两栏顺序错误，4 个 p30 Unit 降级为 `ocr_unverified`，原因 `layout_order_risk_p30`，eligible=false。
3. **Windows OCR**：仅诊断，不可进入可信候选。
4. **旧 P3 trust revocation**：p30/p33 旧 Unit 仍 `ocr_unverified`，未被新 run 复活。

## 7. P5 — 回归与数据保护

```text
Paddle + 撤销 + material 测试   41 passed
P4.1 Chat/Orchestrator          42 passed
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
原始 PDF           SHA-256 未变（425bfc… / c0cc…）
```

## 8. P6 — Git

```text
Root code/evidence commit  60108373f
Root local commits ahead   10（无 push）
DeepTutor HEAD             b474be4be
```

本报告提交后 root 再增加一个本地 docs commit；不 push。

## 9. 仍存在的限制

1. **p33 公式仍错**：PaddleOCR-VL-1.6 对 `3O₂ → 2O₃` 的 `O→0` 识别未修复；只能靠 gate 拒绝。
2. **p30 阅读顺序仍错**：Paddle layout 对底部两栏的排序不正确；已用人工 gate 降级，但尚未形成通用自动检测。
3. **Benchmark 是字段级 GT**：标题/公式/阅读顺序/页码，不是全文 CER；不能宣称整体字符准确率。
4. **Windows OCR 代码仍保留**：作为诊断工具，不能用于 trusted 导入；未来可移到 diagnostics。
5. **本机 GPU 依赖 DLL**：`cudnn/cublas/cudart` 来自 `runs/`，未进仓库；换机需重新安装。
6. **生产扫描覆盖**：仅知识清单 18–40 页、23 页；其他扫描资料仍需逐本跑 pipeline。

## 10. 结论

任务目标中的“切换正式扫描处理链路”已完成，且旧 P1/P2/P3 历史没有被覆盖。由于 p30/p33 仍证明模型边界，最终状态为 **CONDITIONAL_ACCEPT**：工程可用，但必须保留公式/版面 gate，并等待 MIMO 独立复核。
