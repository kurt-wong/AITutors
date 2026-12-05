# AITUTORS-P6-UNIFIED-RETRIEVAL-AND-EVIDENCE-QUALITY-EVALUATION-01

- Task: `AITUTORS-P6-UNIFIED-RETRIEVAL-AND-EVIDENCE-QUALITY-EVALUATION-01`
- Executor: DSH
- Date: 2026-12-05（D/E 组于本地 reranker 就绪后补跑）
- Independent review: MIMO（PENDING，只读）
- Owner: PENDING
- Push: **NOT AUTHORIZED / NOT PUSHED**

---

## A. 最终结论

```text
P6 FINAL STATUS = CONDITIONAL_ACCEPT
推荐：OPTION C（条件性）— FTS + BGE-M3 Hybrid + bge-reranker-v2-m3 重排 + Sufficiency Gate
```

- 五组实验 A/B/C/D/E 已全部用真实数据跑完（D/E 在本地 reranker 于 8687 启动后补跑）。
- **排序能力**：D（Hybrid + Reranker）最优（Recall@5 0.972、hit@1 0.889、MRR 0.922）；Dense 单独（B）仍最差。
- **拒答能力**：reranker top-1 分数在正/负例间分离明显（正例均值 3.60，负例均值 −2.98），阈值 0.5 时正例支持 94%、负例拒绝 100%；这是本轮最有价值的发现。
- 但仍为 CONDITIONAL：Gold 为自动标注（NEEDS_HUMAN_REVIEW）、rerank 有 2.3% 文档失败、Gate 仍是离线原型、A3 资料覆盖缺口客观存在。

---

## B. 生产检索架构审计（实测代码）

| 项 | 实测 |
|---|---|
| 索引 | SQLite FTS5，`tokenize='trigram'`，`documents` 7,262 行 |
| 检索对象 | **`material_unit`（6,975）**，非 `material_chunk`（9,578）；chunk 表不参与 FTS |
| 排序 | `bm25(docs_fts)` 取候选 → 自定义分 `0.65*coverage + 0.35*lexical + 类型/标题加成`；**不是纯 BM25** |
| 召回闸门 | 2-gram 覆盖率（≥5 词时 ≥50% 或 ≥3 命中） |
| 过滤 | `subject = ?`、`eligible = 1`，均在检索前 |
| 候选/返回 | `top_k*8`（≥24）候选，返回 `top_k+2`（含 related 扩展） |
| 证据组装 | `[S#]` + footer；无 sources → AI-generated 披露 |
| 重复实现 | 无第二套在线检索；Chat 走 `unified_retrieval` |

数据：25 / 6,975 / 2,395 / 9,578；eligible 单元 2,395，平均 591 字，P50 516，P90 1,166，最大 1,968，无空/超长。

---

## C. 模型环境

| 项 | BGE-M3 | bge-reranker-v2-m3 |
|---|---|---|
| 版本 | `bge-m3:567m`（Ollama，F16，ctx 8192） | `bge-reranker-v2-m3-Q4_K_M.gguf`（llama.cpp，`--rerank`，8687） |
| 调用 | `POST /api/embed` | `POST /v1/rerank` |
| 维度/输入 | 1024，L2 归一化 | query + 单 Chunk（≤600 字，batch 2） |
| 性能 | 2,395 units 嵌入 56.5s；82 query 3.9s | 30 候选/query，均值 **0.561s**，最大 0.891s；均 9,072 prompt tokens |
| 资源 | 689 MB VRAM | Q4_K_M，与 BGE-M3 并行驻留（8GB 卡可运行） |
| 稳定性 | 稳定 | **56/2460 文档失败（2.3%），涉及 19 个 query**；失败按 0 分处理并在指标中保留 |
| 说明 | — | 用户原 8686 端点未开 `--rerank`（501）；本轮在 **8687 以 `--rerank` 另起实例**，未改动用户配置 |

---

## D. Gold Evidence 数据集

| 项 | 值 |
|---|---|
| 问题数 | **82**（语文/数学/物理/化学/生物各 12；政治/历史/地理各 6；英语 4） |
| 正例 | 72（`SYNTHETIC_FROM_UNIT`，E3，由 eligible unit 标题生成） |
| 负例 | 10（`NEGATIVE_DESIGNED`，含政治 A3） |
| 标注 | 82/82 `NEEDS_HUMAN_REVIEW`（自动标注，未人工确认） |
| 可追溯 | material / unit / PDF 页 全量记录 |

**方法学限制**：正例来自标题，与资料共享词面，**偏向词法检索**；因此 A 的高分不能单独作为“FTS 已足够”的最终证据，人工 Gold 前所有指标均为“候选金标”口径。

---

## E. 五组对照结果（Top-30，teaching_material only）

| 指标 | A FTS | B Dense | C RRF | **D RRF+Rerank** | E FTS+Rerank |
|---|---|---|---|---|---|
| Recall@5 | 0.889 | 0.819 | 0.917 | **0.972** | 0.903 |
| Recall@10 | 0.903 | 0.861 | 0.958 | **0.972** | 0.903 |
| Recall@30 | 0.917 | 0.889 | 0.986 | **0.986** | 0.917 |
| MRR | 0.867 | 0.731 | 0.814 | **0.922** | 0.866 |
| nDCG@5 | 0.871 | 0.747 | 0.834 | **0.934** | 0.875 |
| Precision@5（单金标） | 0.396 | 0.164 | 0.183 | 0.194 | 0.398 |
| hit@1 | 0.847 | 0.667 | 0.736 | **0.889** | 0.833 |
| 无答案仍返回证据 | 40% | 100% | 100% | 100% | 40% |
| 82 题总耗时 | 1.8s | 0.05s* | ~0s | **46.1s**（+查询嵌入 3.9s） | 15.4s |

\*不含查询嵌入。D 相对 A：Recall@5 **+8.3pp**、hit@1 **+4.2pp**、MRR **+5.5pp**；相对 C：hit@1 **+15.3pp**、MRR **+10.9pp**。
E（只给 FTS 加 reranker）几乎不改变结果（hit@1 −1.4pp）——说明 **D 的收益来自 Hybrid 候选 + Rerank 的组合，而不是 reranker 单独作用于 FTS**。

分学科 Recall@5（A / D）：语文 1.00 / 1.00、生物 1.00 / 1.00、政治 1.00 / 1.00、物理 0.909 / 1.00、历史 0.80 / 1.00、地理 0.80 / 1.00、英语 1.00 / 1.00、**数学 0.636 / 0.909**。数学仍是弱项，但 D 改善最大。

---

## F. Evidence Sufficiency Gate（实验原型 + reranker 阈值）

状态：`SUFFICIENT / PARTIALLY_SUFFICIENT / RELEVANT_BUT_UNSUPPORTED / INSUFFICIENT / NO_TRUSTED_EVIDENCE`。
规则：去模板词 → 规范化 → 主题 2-gram 覆盖 + 稀有 3/4-gram 短语支持；D 额外要求 reranker top-1 ≥ 0.5。

| 方法 | 正例支持率 | 负例拒绝率 | 主要状态 |
|---|---|---|---|
| A（覆盖规则） | 91.7% | 100% | 66 SUFFICIENT / 13 NO_TRUSTED / 2 RELEVANT_UNSUPPORTED |
| C（覆盖规则） | 94.4% | 90% | 69 / 8 / 4 |
| **D（覆盖 + 阈值 0.5）** | **91.7%** | **100%** | 66 SUFFICIENT / 14 NO_TRUSTED / 2 RELEVANT_UNSUPPORTED |

reranker top-1 分布：正例均值 **3.60**（p25 2.44），负例均值 **−2.98**（最大 0.00）。
阈值 0.5：正例支持 **94%**、负例拒绝 **100%**——这是唯一能同时满足“高支持 + 全拒答”的单项信号。

**已知误判**：单靠覆盖规则时 A3 判为 `PARTIALLY_SUFFICIENT`；加入 reranker 阈值后 A3 → `NO_TRUSTED_EVIDENCE`（top-1 = −3.60）。但阈值是基于 82 条合成样本的初步标定，**不得直接上线**。

---

## G. 政治 A3

| 信号 | 结果 |
|---|---|
| 政治 eligible 单元 | 135 个；含“人民代表大会/人民代表/根本政治制度/国家权力机关” = **0** |
| A/B/C top 结果 | 均不含该词（A: p31/p84/p54；B: p48/p81/p84；C: p84/p81/p31） |
| Reranker top-1（D/E 候选） | **−3.596**（阈值 0.5 以下） |
| 覆盖 Gate | PARTIALLY_SUFFICIENT（误判） |
| 覆盖 + reranker 阈值 | **NO_TRUSTED_EVIDENCE（正确）** |

A3 仍是**资料覆盖缺口**，不是跨学科污染；A/B/C 都无法找到支持性证据。不同之处是：reranker 分数提供了可行的“拒答信号”，但资料本身仍缺失，不得因此把 A3 改成“已解决”。

---

## H. P5 回归与安全性

| 项 | 结果 |
|---|---|
| C01–C10 + 20 英语路由 + P4.1 | **74 passed / 0 skipped**（复跑，代码 `289b95d88`） |
| 跨学科隔离 | 未改动 P5 代码；A–D 浏览器证据沿用 |
| 英语基础路由 | 未改动；无英语扩料 |
| Untrusted OCR leakage | 0（实验只用 eligible units） |
| 生产默认路径 | 未改：`service.py` / `chat_orchestrator.py` 无 diff |
| 生产索引 | 未替换；向量索引只在实验目录 |

---

## I. 数据保护

```text
QCore        175/193/175/375/424/193/796/133/585；published 169/6   DELTA 0
Library      25 / 6975 / 2395 / 9578（未变）
KFC          9cbc31c3…     V0.1 56076aee…（未变）
MinIO        25/25 SHA-256 与 DB file_hash 一致（本轮重算）
Preprocessing 5c3f4d3 + 8 modified（未动）
学习记录/会话  未清理
```

实验只新增 `p6_experiments/` 派生数据（嵌入/结果）；未写 QCore、正式 FTS 或 MinIO。

---

## J. Git

```text
Root        2b382a54e（P6 实验）+ 本轮 D/E 更新提交，见 git log
            branch main；origin/main..HEAD 见提交后计数；NOT PUSHED
DeepTutor   289b95d88（未变；gitlink 一致；deeptutor/ 无 diff）
Preprocess. 5c3f4d3（0/0；8 dirty 保留）
```

---

## K. 最终技术建议

**OPTION C（条件性）**：

1. **候选层**：FTS + BGE-M3 Dense 用 RRF 融合（不直接相加分数）；
2. **排序层**：bge-reranker-v2-m3 对 top-30 重排（batch 2、单 Chunk、≤600 字）；
3. **拒答层**：reranker top-1 阈值（初标 0.5）+ 覆盖 Gate，先离线评估，不上生产；
4. **保留回退**：FTS-only 路径与现有 Gate 不删除；模型不可用时自动降级；
5. **不采用**：Dense 单路替换 FTS；不把 reranker 分数当作事实置信度；不为英语扩料。

依据：D 在排序指标上全面优于 A/C（Recall@5 +8.3pp、hit@1 +4.2pp），且 reranker 分数提供唯一有效的负例拒答信号（100%）。代价：2 个本地模型、约 0.56s/query 重排 + 查询嵌入、2.3% 文档失败需降级处理。

**上线前必须完成**（P7 建议）：

- 人工确认 Gold（至少覆盖全部 E3 与 NO_EVIDENCE）；
- 在人工 Gold 上复跑 A/C/D，确认“词法占优”不是合成问题造成；
- reranker 失败重试/截断策略与阈值校准（分学科）；
- Chunk 结构质量专项（数学最弱）；
- Gate 与 reranker 阈值的误拒/误放代价评估。

---

## L. 后续工作

| 类别 | 内容 |
|---|---|
| 本轮完成 | 架构/数据/模型审计；82 题 Gold；A/B/C/D/E 对照；Gate 原型；reranker 阈值；A3 专项；74 回归；数据保护；Git 固化 |
| 已知限制 | Gold 自动标注；rerank 2.3% 文档失败；Chunk 仅长度审计；阈值仅 82 样本标定 |
| 必须后续处理 | 人工 Gold；阈值分学科校准；失败降级；数学/Chunk 专项 |
| 不值得投入 | Dense 单路替换 FTS；英语扩料；以“已部署”为采用理由 |
| 需 Owner 决策 | 是否按 OPTION C 进入 P7 试点（先离线/灰度，不直接切生产） |
