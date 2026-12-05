# P6.1 模型对照结果（Evidence Judge）

样本：`data/p6_1_gold_20.jsonl`（20 条真实来源；E3 8 / E2 4 / E1 4 / E0 2 / NO_EVIDENCE 2）。
统一 Prompt `prompts/evidence_judge_v1.txt`、统一 Schema、temperature 0、`think=false`、`format=json`。

## 1. 汇总

| 模型 | 参数/量化 | VALID | 校验失败 | 有效样本准确率 | E3 recall | E1 recall | E0 recall | NO_EVIDENCE | 平均耗时 |
|---|---|---|---|---|---|---|---|---|---|
| qwythos-9b:latest | 9.2B / Q4_K_M | 14/20 | 6 | 0.786（11/14） | 1.00（6/6） | 0.25（1/4） | 1.00（2/2） | 1.00（2/2） | 10.2s |
| vibethinker-3b:q8_0 | 3.1B / Q8_0 | 5/20 | 15 | 0.000（0/5） | 0.00 | 0.00 | — | 0.00 | 2.9s |
| qwen3.6-35b-128k:latest（5 条疑难） | 34.7B / IQ2_M | 4/5 | 1 | 0.250（1/4） | 1.00（1/1） | 0.00（0/3） | — | — | 36.4s |

> 准确率只在 `VALID` 输出上计算；E2 全部因引用校验失败，未形成有效 E2 判断。
> 20 条样本仅用于可行性验证，不代表生产准确率。

## 2. 9B 逐样本

| 样本 | 参考 | 9B | 状态 |
|---|---|---|---|
| S01–S06 | E3 | E3 | VALID（6/6） |
| S07 | E2 | E2 | INVALID_QUOTE |
| S08 | E2 | E3 | INVALID_QUOTE |
| S09 | E1 | E1 | VALID |
| S10–S12 | E1 | E0 | VALID（E1/E0 边界错误） |
| S13–S14 | E0 | E0 | VALID |
| S15–S16 | NO_EVIDENCE | NO_EVIDENCE | VALID |
| S17 | E3(多证据) | E3 | INVALID_JSON |
| S18 | E3(多证据) | E3 | INVALID_QUOTE |
| S19 | E2 | E2 | INVALID_QUOTE |
| S20 | E2 | E3 | INVALID_QUOTE |

## 3. 3B 与 35B

- 3B：15/20 失败（缺字段、grade 非法、伪造/改写 quote、未知 source_id）；5 条有效输出全部判错，**不具备可用性**。
- 35B：5 条疑难样本中 4 条有效；S05(E3) 正确，S09/S10/S12(E1) 全部误判为 E0；S17 quote 失败。**未见对 E1/E0 边界的改善，且平均 36s/条**，与 9B 相比无可接受增益。

## 4. 失败模式（确定性校验捕获）

| 模式 | 9B | 3B | 说明 |
|---|---|---|---|
| 引用改写/拼接 | 5 | 7 | 模型把原文“整理”后引用，被严格校验拒绝 |
| JSON 不可解析 | 1 | 0 | 输出含额外文本 |
| 缺字段/类型 | 0 | 5 | 3B 常省略 `unsupported_claims`/`grade` |
| 非法 grade/未知 source | 0 | 3 | 3B 偶发 |
| E1→E0 误判 | 3 | — | 9B 把“相关但不充分”判成“无关”，影响拒答与部分引用 |

## 5. 结论

- 9B 能稳定处理 **E3、NO_EVIDENCE、E0**；
- 但 **E1/E2 边界与引用保真**是明显短板：E2 无一通过校验，E1 仅 1/4 正确；
- 3B 不可用；35B 无增益且成本高；
- 严格引用校验会把约 30% 的 9B 输出隔离，这是“安全但降低自动化率”的取舍。
