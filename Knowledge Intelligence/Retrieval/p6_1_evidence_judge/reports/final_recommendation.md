# AITUTORS-P6.1-LLM-ASSISTED-EVIDENCE-JUDGE-VALIDATION-AND-OFFLINE-TOOLING-01-FINAL-REPORT

- Task: `AITUTORS-P6.1-LLM-ASSISTED-EVIDENCE-JUDGE-VALIDATION-AND-OFFLINE-TOOLING-01`
- Executor: DSH
- Date: 2026-12-05
- Independent review: MIMO（PENDING，只读）
- Owner: PENDING
- Push: **NOT AUTHORIZED / NOT PUSHED**

---

## 1. 最终裁决

```text
CONDITIONAL ACCEPT（仅限离线开发阶段）
```

允许作为**离线**开发质量工具的条件性使用：
- 若 Owner 允许资料外发：**DeepSeek-flash API 为首选**（20/20 校验通过、17/20 判对，E2 4/4）；
- 不允许外发时：本地 9B 回退，仅用于 E3 / NO_EVIDENCE / E0 预筛；
- MIMO-v2.6-flash 次之（17/20 通过、12/17 判对，E1 全错）；
- **E1 一律人工**；E2 仅 DeepSeek/MIMO 可考虑自动预填；
- 3B 不可用；35B 无增益、成本高；
- 工具与结果不进入生产检索、不写 QCore。

不满足 `ACCEPT FOR OFFLINE DEVELOPMENT` 的无条件条件：E2 全部未通过校验、E1 仅 1/4 正确、引用保真失败率约 30%。

---

## 2. 环境核查

| 项 | 实测 |
|---|---|
| Ollama | 0.40.19，`127.0.0.1:11434`，实验开始时无模型驻留 |
| `qwythos-9b:latest` | 9.2B，Q4_K_M，ctx 1,048,576，视觉/工具 |
| `vibethinker-3b:q8_0` | 3.1B，Q8_0，ctx 131,072 |
| `qwen3.6-35b-128k:latest` | 34.7B，IQ2_M，11GB（8GB 卡需部分 CPU）；最小生成约 58s |
| `qwen3.5:0.8b` | 873M，Q8_0（未纳入主实验，见 §5） |
| 资源 | 9B Judge 平均 10.2s/条；3B 2.9s/条；35B 36.4s/条（5 条疑难） |

---

## 3. P6 基线复核

- 82 条 Gold：72 条由 unit 标题生成，全部 `NEEDS_HUMAN_REVIEW`，无 E2/E1/E0 分级，单金标导致 Precision@5 不可直接解读；
- 可复用：检索代码、unit/chunk 来源、PDF 页、A3 负例、reranker 分数与失败记录；
- 不可复用：82 条本身不能作为 P6.1 Judge 的 Gold；
- 本任务新建 20 条真实来源样本，未沿用 82 条标签。

详见 `p6_1_evidence_judge/reports/baseline_audit.md`。

---

## 4. 20 条样本质量

| 项 | 值 |
|---|---|
| 样本数 | 20 |
| 等级分布 | E3 8 / E2 4 / E1 4 / E0 2 / NO_EVIDENCE 2 |
| 多证据 | 2（S17、S18） |
| 真实矛盾样本 | 0（未找到可复核的真实矛盾，记录为缺口） |
| 来源 | 全部 eligible unit；含 material/unit/PDF 页/原文 |
| 标注 | DSH 阅读原文后人工标注；`DSH_LABELED_NEEDS_MIMO` |
| 探针校验 | 每条声明记录关键词是否出现；S05/S06 曾因探针发现标签不符而改正为 E3 |
| 负例 | S15（政治 A3）、S16（英语定语从句），证据为空 |

质量报告：`reports/gold_quality_report.md`。

---

## 5. 模型对照

| 模型 | VALID | 有效样本准确率 | E3 | E1 | E0 | NO_EVIDENCE | 平均耗时 |
|---|---|---|---|---|---|---|---|
| 9B | 14/20 | 0.786 | 1.00 | 0.25 | 1.00 | 1.00 | 10.2s |
| 3B | 5/20 | 0.000 | 0.00 | 0.00 | — | 0.00 | 2.9s |
| 35B（5 条疑难） | 4/5 | 0.250 | 1.00 | 0.00 | — | — | 36.4s |
| 0.8B | 未运行（非核心；3B 已显示小模型不可用） | — | — | — | — | — | — |

- **E2 全部未通过校验**（引用被改写），因此 E2/E3 边界误差无法用有效样本统计；
- 9B 的 3 个 E1→E0 误判是主要语义错误；
- 35B 在 E1/E0 边界无改善，且慢 3.5 倍。

详见 `reports/model_comparison.md` 与 `reports/model_metrics.json`。

---

## 6. 确定性校验结果

- 16 项单元测试全部通过（`tests/test_judge.py`）；
- 校验独立于模型：JSON/Schema、source_id、quote 原文连续片段（仅忽略空白）、trust=eligible、一致性（E3 需引用且无 missing、NO_EVIDENCE 不得带引用、矛盾需引文）；
- 9B：6/20 被隔离（5 引用失败、1 JSON 不可解析）；3B：15/20 被隔离；
- 原始输出、重试原因、最终状态全部保留；仅重试一次。

---

## 7. 工具实现

- `p6_evidence_judge/`：prompt v1、schema、20 条样本、`judge.py`、`metrics.py`、`reranker_fallback.py`、16 项测试、README；
- 命令：`python scripts/judge.py run --input ... --model ... --output ...`；
- 缓存：`(model, prompt_sha, sample_sha)` → `results/.cache.jsonl`（不重复调用）；
- 指标可独立复算：`scripts/metrics.py`。

---

## 8. 人工工作量变化

| 指标 | 9B |
|---|---|
| 程序可直接确认（来源/引用/信任/Schema） | 100% 输出都经过校验 |
| 通过确定性校验 | 70%（14/20） |
| 有效输出中判对 | 78.6%（11/14） |
| 全部样本中可预填 | 55%（11/20，且仅 E3/NE/E0） |
| 必须人工/隔离 | 45%（6 无效 + 3 误判） |
| 每条平均调用 | 1（仅失败重试 1 次） |

结论：可减少 E3/NO_EVIDENCE/E0 的初筛工作量，但 **E1/E2 与引用保真仍需人工**；相较逐条人工，净节省约一半，而非接近全自动。

---

## 9. P6 相关问题复核

- **Gold 缺陷**：确认 82 条存在标题偏向、单金标、无分级；已在新 20 条中规避；
- **A3 资料缺口**：S15 空证据 → 9B/3B 均输出 NO_EVIDENCE（9B 正确）；资料缺口未因 Judge 改变；
- **Reranker 失败降级**：`reranker_fallback.py` 实现“成功项按分数、失败项保留 RRF 顺序、全失败回退 RRF”，并有单元测试；**未接入生产**，也未重跑 P6 全量指标。

---

## 10. 数据保护

```text
QCore        175/193/175/375/424/193/796/133/585；published 169/6   DELTA 0
Library      25 / 6975 / 2395 / 9578（未变）
KFC          9cbc31c3…     V0.1 56076aee…（未变）
MinIO        本轮未写
Preprocessing 5c3f4d3 + 8 modified（未动）
生产检索      service.py / chat_orchestrator.py 无 diff；未接入 Judge/BGE-M3/Reranker
```

---

## 11. Git

Root `ea1be9874`（feat(p6.1)）新增 `p6_1_evidence_judge/` 与本报告；`origin/main..HEAD` = 0 / 17；
DeepTutor / Preprocessing 未修改（Preprocessing 8 dirty 保留）。**NOT PUSHED**。

---

## 12. MIMO 独立审查

PENDING。MIMO 应重点核查：20 条样本来源与标签、9B/3B 对照公平性、引用校验是否独立、E1/E0 误判、人工工作量口径。

---

## 13. 后续建议

1. 只在**离线**、且 E3/NO_EVIDENCE/E0 的初筛场景使用 9B；E1/E2 禁用自动结论；
2. 若继续，优先改进“引用逐字复制”的提示与解析（当前 30% 无效主要来自此），而不是换更大模型；
3. 3B 停止使用；35B 仅在单条疑难上按需人工触发；
4. 不进入生产检索；不启动 P6.2 全量 Gold 重建，除非人工 Gold 与 MIMO 复核完成；
5. A3 类资料缺口仍属覆盖问题，不得用 Judge 判定“已解决”。


---

## 14. 追加：托管 API 对照（2026-12-05，Owner 要求）

| 模型 | VALID | 准确率 | E3 | E2 | E1 | E0 | NE | 平均耗时 |
|---|---|---|---|---|---|---|---|---|
| DeepSeek-flash | 20/20 | 0.850 | 7/8 | 4/4 | 2/4 | 2/2 | 2/2 | 7.1s |
| MIMO-v2.6-flash | 17/20 | 0.706 | 6/6 | 3/3 | 0/4 | 1/2 | 2/2 | 11.8s |

- **DeepSeek 首轮 9 条因网络重置失败**（`WinError 10054`），对这 9 条单独重跑全部成功；首轮记录保留于 `results/deepseek_flash_run1.jsonl`。
- MIMO 的 3 条失败：1 条网络（S07）、1 条 E3 与 missing_claims 冲突（S17）、1 条引用不符（S18）。
- 结论：若允许外部 API，DeepSeek 可把“可直接预填”从 55% 提升到 85%；**E1 仍是所有模型的共同盲区**（全部 E1→E0）。
- 数据边界：托管 API 会将教材文本发送至第三方；是否允许需 Owner 决策，不得默认为生产方案。


---

## 15. P6.1.1 追加：E1 双维度协议实验（2026-12-05）

- 协议：模型输出 `topic_relation` + `claim_support`，程序派生等级；`RELATED` 必须给出可校验的 `relevance_basis`，空证据强制 `NO_EVIDENCE`。
- 样本：原 20 条不变，新增 4 条同科候选；复核后 S23/S24 由 E1 改标 E0（同学科≠同主题），最终 24 条：E3 8 / E2 4 / E1 6 / E0 4 / NE 2。
- 结果：DeepSeek 双维度 22/24 有效、总准确率 0.818，但 **E1 仅 2/6（E1→E0 4 条）**；本地 9B 11/24 有效、E1 3/4，但总有效率 46%。
- 结论：**双维度没有修复 E1**；E1 应永久保留为人工类别。DeepSeek 仍是最佳离线候选（E2 4/4、E3 8/8、E0 4/4），但 E1 不得自动裁决。
- 详见 `reports/p6_1_1_e1_boundary.md`；数据 `data/p6_1_gold_24.jsonl`，结果 `results/dual_*.jsonl`，指标 `reports/dual_metrics.json`。


---

## 16. P6.1.2 追加：E1 重定义为“相关拓展”后的 v3 验证（2026-12-05）

Owner 新定义：E1 = RELATED_EXPANSION（相关拓展材料），不要求支持具体答案、不判断帮助程度。
Judge v3 只输出 `SUFFICIENT / PARTIAL / RELATED_EXPANSION / UNRELATED`，程序派生 E3/E2/E1/E0，空证据强制 NO_EVIDENCE。

- 样本：沿用 24 条（原 20 + 4 条新增；S23/S24 已在 P6.1.1 改标 E0），历史 Gold 未改；
- 结果：DeepSeek **24/24 通过校验、准确率 0.917**，E1 **4/6**、E2 4/4、E3 8/8、E0 4/4、NE 2/2；
- 本地 9B v3 仅 8/24 有效、E1 0/3，仍不可用；
- E1 剩余误差（S11/S12）属跨主题较大的边界，不是“支持程度”误判；
- 建议：E1 展示为“相关 · 拓展学习”；可在 DeepSeek + 严格引用校验下做离线预标注，边界样本人工复核；不接生产。
