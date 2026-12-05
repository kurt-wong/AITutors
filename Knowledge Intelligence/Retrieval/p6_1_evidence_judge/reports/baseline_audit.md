# P6.1 环境与基线审计

## 1. Ollama 环境（2026-12-05 实测）

- Ollama 版本：`0.40.19`
- 服务：`http://127.0.0.1:11434`，实验开始时无模型驻留（`/api/ps` 为空）
- 运行设备：本机 RTX 4060 8GB（Ollama 自动分配；35B 需部分 CPU 卸载）

| 模型 | 参数 | 量化 | 上下文 | 备注 |
|---|---|---|---|---|
| `qwythos-9b:latest` | 9.2B | Q4_K_M | 1,048,576 | qwen35 架构，视觉/工具；主 Judge 候选 |
| `vibethinker-3b:q8_0` | 3.1B | Q8_0 | 131,072 | qwen2 架构；轻量对照 |
| `qwen3.6-35b-128k:latest` | 34.7B | IQ2_M | 262,144 | qwen35moe；11GB，8GB 卡无法全驻留 |
| `qwen3.5:0.8b` | 873M | Q8_0 | 262,144 | 格式/简单分类辅助（可选） |

实测：35B 一次最小生成（"回复OK"）约 **58s**（含加载）；9B 在 Judge 任务上平均 **10.2s/样本**（20 样本 204.7s）；3B 平均 **2.9s/样本**（58.5s）。

## 2. P6 基线复核

### 2.1 原始 82 条 Gold

| 项 | 状态 |
|---|---|
| 数量 | 82（72 正例 + 10 负例） |
| 正例来源 | 由 eligible unit 标题生成（`SYNTHETIC_FROM_UNIT`） |
| 标注 | 82/82 `NEEDS_HUMAN_REVIEW`，非人工确认 |
| 缺陷 1 | 标题派生 → 词面偏向词法检索，A 组指标偏高 |
| 缺陷 2 | 单金标（1 unit/query）→ Precision@5 上限 0.2，精度指标不可直接解读 |
| 缺陷 3 | 未覆盖 E2/E1/E0 语义分级，只有 E3 vs NO_EVIDENCE |
| 缺陷 4 | 页眉/目录型 unit 可能进入正例（如 P6 S01 类） |
| 可复用 | 检索代码、unit/chunk 来源、PDF 页、A3 负例、reranker 分数与失败记录 |
| 不可复用 | 82 条不能直接充当 P6.1 Judge 的 Gold（无 E2/E1/E0、无多证据、标题偏向） |

### 2.2 P6 其他可复用数据

- `p6_experiments/results.json`：A–E 排序与逐题结果；
- `a3_probe.json` / `a3_rerank.json`：A3 资料缺口与 reranker 分数；
- reranker 失败记录：56/2460 文档（2.3%），涉及 19 query；
- Sufficiency Gate 原型与阈值分析（0.5）。

### 2.3 本任务的数据策略

- 不直接沿用 82 条 Gold 作为 Judge 参考答案；
- 新建 20 条**真实来源**样本（`REAL_SOURCE_MANUAL_QUERY`），覆盖 E3/E2/E1/E0/NO_EVIDENCE/多证据；
- 参考等级由 DSH 阅读原文后人工标注，状态 `DSH_LABELED_NEEDS_MIMO`；
- 不采用“同一模型生成问题 + 生成证据 + 自评”的闭环。
