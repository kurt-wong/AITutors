# p6_evidence_judge

P6.1 的**离线**证据评审工具：读取 JSONL 样本 → 调用 Ollama → 保存原始输出 → 确定性校验 → 指标汇总。
它不是生产服务，不接入 DeepTutor / 检索链路，不写 QCore 或任何正式数据。

## 目录

```
p6_1_evidence_judge/
├── prompts/evidence_judge_v1.txt      # 统一 Judge 协议
├── schemas/evidence_judge.schema.json # 输出 Schema
├── data/p6_1_gold_20.jsonl            # 20 条真实来源样本
├── results/                           # 模型原始输出 + 校验结果（JSONL）
├── reports/                           # 基线/质量/对照/结论
├── scripts/build_samples.py           # 从真实 eligible unit 构建样本
├── scripts/judge.py                   # 主工具（run 子命令）
├── scripts/metrics.py                 # 指标独立复算
├── scripts/reranker_fallback.py       # Reranker 失败降级（仅离线）
└── tests/test_judge.py                # 16 项确定性校验测试
```

## 用法

```bash
python scripts/judge.py run \
  --input data/p6_1_gold_20.jsonl \
  --model qwythos-9b:latest \
  --output results/qwythos_9b.jsonl

python scripts/metrics.py \
  --gold data/p6_1_gold_20.jsonl \
  --results results/qwythos_9b.jsonl results/vibethinker_3b.jsonl \
  --out reports/model_metrics.json
```

## 确定性校验（独立于模型判断）

- JSON 可解析、必填字段与类型、grade 枚举；
- `source_id` 必须来自本次输入；
- `quote` 必须是对应原文的连续片段（仅忽略空白差异）；
- 输入证据必须 `eligible`；
- 一致性：E3 必须有引用且无 `missing_claims`；`NO_EVIDENCE` 不得带引用；矛盾标记必须有引文。

失败分类：`INVALID_JSON` / `INVALID_SOURCE_ID` / `INVALID_QUOTE` / `UNTRUSTED_SOURCE` /
`INCONSISTENT_OUTPUT` / `MODEL_ERROR` / `RETRY_EXHAUSTED`。仅重试一次，原始输出全部保留。

## 缓存

结果按 `(model, prompt_sha, sample_sha)` 缓存于 `results/.cache.jsonl`；同模型、同 Prompt、
同输入的重复运行直接复用，不重复调用模型。

## 边界

- 仅离线实验；不改生产检索、不改 QCore、不改资料信任状态；
- 不把模型输出当作 Gold；参考等级为 DSH 标注、待 MIMO 复核；
- 20 条样本只用于可行性验证，不代表生产准确率。


## v3（2026-12-05）

E1 重定义为“相关拓展材料”（RELATED_EXPANSION）。`scripts/judge_v3.py` 只接收四类 assessment，
由程序派生 E0–E3；`prompts/evidence_judge_v3.txt` 为对应协议。
