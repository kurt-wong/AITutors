# AITUTORS-P6-UNIFIED-RETRIEVAL-AND-EVIDENCE-QUALITY-EVALUATION-01

- Task: `AITUTORS-P6-UNIFIED-RETRIEVAL-AND-EVIDENCE-QUALITY-EVALUATION-01`
- Executor: DSH
- Date: 2026-12-05
- Independent review: MIMO（PENDING，只读）
- Owner: PENDING
- Push: **NOT AUTHORIZED / NOT PUSHED**

---

## A. 最终结论

```text
P6 FINAL STATUS = CONDITIONAL_ACCEPT
```

- 生产检索未改动，实验全部隔离在 `Knowledge Intelligence/Retrieval/p6_experiments/`。
- **技术建议：OPTION A（保留当前 FTS）**，不引入 BGE-M3 Dense 作为生产检索，不引入 Reranker（当前不可用）。
- 真正的短板是**证据相关性/充分性判定**与**语料覆盖边界**，不是词法召回不足：FTS 的 Recall@5 已达 0.889。
- 政治 A3 的本质是**资料覆盖缺口**（政治 135 个 eligible 单元中 0 个含“人民代表大会”），A/B/C 均找不到支持性证据，正确结果应为 `NO_TRUSTED_EVIDENCE`；现有规则 Gate 仍误判为 `PARTIALLY_SUFFICIENT`，故 Gate 不具生产准入条件。

---

## B. 生产检索架构审计（实测代码）

| 项 | 实测 |
|---|---|
| 索引 | SQLite FTS5，`tokenize='trigram'`，`documents` 表 7,262 行 |
| 检索对象 | **`material_unit`（6,975 篇）**，不是 `material_chunk`（9,578 行）；chunk 表不参与 FTS 检索 |
| 排序 | 先用 `bm25(docs_fts)` 取候选，再用自定义分 `0.65*coverage + 0.35*lexical + 类型/标题加成` 重排；**不是纯 BM25** |
| 召回闸门 | 2-gram 覆盖率 `_passes_coverage`（5 个以上词要求 ≥50% 或 ≥3 个命中） |
| 学科过滤 | `subject = ?` 精确过滤，检索前生效 |
| 可信过滤 | `eligible = 1`，检索前生效 |
| 候选 | `top_k*8`（最少 24），返回 `top_k+2`（含 related 扩展） |
| 证据组装 | `[S#]` 来源标签 + footer；无 sources 时 AI-generated 披露 |
| 其他路径 | Chat 走 `unified_retrieval`，另有 material ingest/索引构建脚本，无第二套在线检索实现 |

数据规模与基线一致：25 materials / 6,975 units / 2,395 eligible / 9,578 chunks；FTS 文档 7,262（含 169 QCore + 118 KFC）。

---

## C. 模型环境

| 项 | BGE-M3 | Reranker |
|---|---|---|
| 版本/来源 | `bge-m3:567m`（Ollama，F16，context 8192） | **无本地模型** |
| 调用 | `POST /api/embed` | — |
| 维度 | 1024（L2 归一化） | — |
| 已知性能 | 2,395 units 批量 16 嵌入 **56.5s**；82 queries **3.9s**；首批冷启动 3.1s | — |
| 显存 | 689 MB（VRAM 驻留） | — |
| 不可用原因 | — | 无 `bge-reranker-v2-m3`、无 torch/transformers/FlagEmbedding、无 HF 缓存；未尝试联网安装 |

**D 组实验 = NOT_RUN（INCONCLUSIVE）**；因此“Reranker 是否值得”本轮无法用真实数据回答，不得推断。

---

## D. Gold Evidence 数据集

| 项 | 值 |
|---|---|
| 问题数 | **82**（语文/数学/物理/化学/生物各 12；政治/历史/地理各 6；英语 4） |
| 正例 | 72（`SYNTHETIC_FROM_UNIT`：从 eligible unit 标题生成问题，gold 为该 unit，E3） |
| 负例 | 10（每科 1–2 个，含政治 A3；`NEGATIVE_DESIGNED`） |
| 标注 | 82/82 `NEEDS_HUMAN_REVIEW`（自动生成，未人工确认） |
| 可追溯 | 每条含 material / unit / PDF 页 |

**方法学限制**：正例由 unit 标题生成，与资料共享词面，**偏向词法检索**；不得据此宣称“FTS 已足够”是最终结论，只能作为当前基线证据。人工确认前，指标均为“候选金标”口径。

---

## E. 四组对照结果（Top-30 候选，teaching_material only）

| 指标 | A: FTS | B: BGE-M3 Dense | C: RRF Hybrid |
|---|---|---|---|
| Evidence Recall@5 | **0.889** | 0.819 | 0.917 |
| Recall@10 | 0.903 | 0.861 | **0.958** |
| Recall@30 | 0.917 | 0.889 | **0.986** |
| MRR | **0.867** | 0.731 | 0.814 |
| nDCG@5 | **0.871** | 0.747 | 0.834 |
| Precision@5（单金标口径） | **0.396** | 0.164 | 0.183 |
| hit@1 | **0.847** | 0.667 | 0.736 |
| Top-1 错误率 | **0.153** | 0.333 | 0.264 |
| 无答案问题仍返回证据 | **40%** | 100% | 100% |
| 平均查询耗时（82 题） | **1.05s**（1.28 ms/题） | 0.03s（纯向量） | ~0.03s（不含嵌入） |

- **D = NOT_RUN**（无 reranker）。E（FTS+Reranker）同样无法执行。
- 分学科（Recall@5，A）：语文 1.00、生物 1.00、政治 1.00、物理 0.909、历史 0.80、地理 0.80、英语 1.00、**数学 0.636**；数学是唯一明显弱项。
- C 提升 Recall@10/30（+5.5 / +6.9 个百分点），但 **hit@1 下降 11.1 个百分点**，且对无答案问题 100% 返回证据；对教学场景（首条即证据、无答案须拒答）反而更危险。
- B 单独使用全面弱于 A，且无答案问题 100% 返回证据。

---

## F. Evidence Sufficiency Gate（实验原型）

状态：`SUFFICIENT / PARTIALLY_SUFFICIENT / RELEVANT_BUT_UNSUPPORTED / INSUFFICIENT / NO_TRUSTED_EVIDENCE`。

规则（v2）：去模板词 → 规范化文本 → 主题 2-gram 覆盖率 + 稀有 3/4-gram 短语支持 + 语料未见短语判定。

| 方法 | 正例支持率 | 负例拒绝率 | 状态分布 |
|---|---|---|---|
| A | 91.7% | 100% | 66 SUFFICIENT / 1 PARTIAL / 2 RELEVANT_UNSUPPORTED / 13 NO_TRUSTED |
| C | 94.4% | 90% | 69 / 1 / 4 / 8 |

- **误判案例**：政治 A3 被判 `PARTIALLY_SUFFICIENT`（coverage 0.455），而资料实际不支持；说明规则仍在“主题词共现”层面，不能替代语义蕴含判断。
- 结论：Gate 原型可用来**降低弱相关展示**，但**不具备生产准入条件**；未接入生产回答路径。

---

## G. 政治 A3

| 方法 | 是否找到含“人民代表大会”的可信单元 | 结论 |
|---|---|---|
| A | 0（7–12 条命中均为 p31/p84/p54 等泛匹配） | NO_TRUSTED_EVIDENCE（正确边界） |
| B | 0（top: p48/p81/p84） | NO_TRUSTED_EVIDENCE |
| C | 0（top: p84/p81/p31） | NO_TRUSTED_EVIDENCE |
| Gate | PARTIALLY_SUFFICIENT（误判） | 不可用 |

政治 eligible 单元 135 个，含“人民代表大会”/“人民代表”/“根本政治制度”/“国家权力机关” 均为 0。
**A3 不因任何实验变成 PASS**；P5 的 OPEN 保持，且性质明确为“资料覆盖缺口 + 证据相关性判定不足”，不是跨学科污染。

---

## H. P5 回归与安全性

| 项 | 结果 |
|---|---|
| C01–C10 + 20 英语路由 + P4.1 | **74 passed / 0 skipped**（复跑，代码 `289b95d88`） |
| 跨学科隔离 | 未改动 P5 代码；A/B/C/D 浏览器证据沿用 P5 |
| 英语基础路由 | 未改动；无英语专项扩建 |
| Untrusted OCR leakage | 0（实验只用 eligible units） |
| 生产默认路径 | 未改动（`service.py`、`chat_orchestrator.py` 无 diff） |
| Unsupported Citation | 独立指标：A 40% 无答案问题仍返回证据（需 Gate 拦截） |

---

## I. 数据保护

```text
QCore        175/193/175/375/424/193/796/133/585；published 169/6   DELTA 0
Library      25 / 6975 / 2395 / 9578（未变）
KFC          9cbc31c3…     V0.1 56076aee…（未变）
MinIO        25/25 SHA-256 与 DB file_hash 一致（本轮只读复核）
Preprocessing 5c3f4d3 + 8 modified（未动）
学习记录/会话  未清理
```

实验仅新增 `p6_experiments/` 派生数据（嵌入/结果），未写 QCore、正式索引或 MinIO。

---

## J. Git

```text
Root        2b382a54e  feat(p6): retrieval evidence-quality experiments and gate prototype
            branch main；origin/main..HEAD = 0 / 14（本报告附带的 docs 说明提交随后）
DeepTutor   289b95d88（未变；gitlink 一致；deeptutor/ 无 diff）
Preprocess. 5c3f4d3（0/0；8 dirty 保留）
Push        NOT PUSHED
```

---

## K. 最终技术建议

**OPTION A：保留当前 BM25/FTS；不采用 BGE-M3 Dense；Reranker 暂不采用（未验证）。**

真实依据：

1. FTS Recall@5 0.889、hit@1 0.847，已是强基线；
2. Dense 单独使用全面更差（Recall@5 −7.0pp、hit@1 −18.1pp），且对无答案问题 100% 返回证据；
3. Hybrid 只在中后段召回有增益（Recall@10 +5.5pp），却牺牲首条精度与拒答能力，并新增模型依赖、显存与延迟；
4. 真正的收益点在**证据充分性 Gate**（可把弱相关展示压下来）与**资料覆盖/Chunk 质量**，不在向量召回；
5. Reranker 因环境缺失无法验证，**不得**以“通常更准”作为采用理由。

建议后续（P6 之后独立立项）：

- 用人工确认的 Gold 集重跑 A/C，验证本次“词法占优”是否由合成问题导致；
- 统一检索层增加“语料覆盖预检 + 充分性 Gate”（先离线，后灰度）；
- 数学学科（Recall@5 0.636）与 Chunk 结构质量做专项诊断；
- 在具备 reranker 环境后单独评估 D，不与本轮结论绑定。

---

## L. 后续工作

| 类别 | 内容 |
|---|---|
| 本轮完成 | 架构/数据/模型审计；82 题 Gold；A/B/C 对照；Gate 原型；A3 专项；74 项回归；数据保护；Git 固化 |
| 已知限制 | Gold 为自动标注（NEEDS_HUMAN_REVIEW）；D 未运行；Chunk 结构仅长度审计；Gate 对 A3 误判 |
| 必须后续处理 | 人工 Gold 确认；A3 类证据相关性；数学弱项；Gate 生产化前评估 |
| 不值得投入 | 以 Dense 替换 FTS；为英语扩建语料；仅为“已部署”而接入模型 |
| 需 Owner 决策 | 是否立项 P7（人工 Gold + Gate 生产化 + 数学/Chunk 专项） |
