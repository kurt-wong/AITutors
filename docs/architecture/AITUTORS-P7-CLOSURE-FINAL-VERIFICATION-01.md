# P7-CLOSURE 最终复验报告

- Date: 2026-12-05
- Scope: C1（P7-51 修复后浏览器）、C2（P7-51 分类一致性）、C3（P7-21/41 原始浏览器证据）
- Verdict: **P7 FINAL = ACCEPTED FOR SMALL/MEDIUM-SCALE REAL USE**

## C1：P7-51 A3 浏览器复验（修复后）

> 2026-12-05 补充：原 closure 证据存在 TXT/JSONL 跨轮次混用与 dev `.next` 404 问题；
> 已由 `P7_C1_REPORT.md` 的原子复验（2/2 PASS）取代，结论不变、证据可追溯。

| 项 | 结果 |
|---|---|
| browser | **PASS**（原子复验 2/2） |
| answer_support footer | **无**（不把 p054/p076 作为答案依据） |
| E1 相关拓展 | 有（R1–R7 政治页面，标注“非答案依据”） |
| AI 披露 | 有（“AI 生成内容，非教材原文”） |
| 原始证据 | `P7_CLOSURE_E2E.jsonl`（rep1/rep2）、`shots/P7-51_r1.png`、`closure_P7-51_r1.txt` |
| 耗时 | 133.1s / 21.7s |

回答明确说明资料不足/不相关，并使用 AI 通识梳理；未出现错误答案 footer。

## C2：P7-51 分类一致性

```text
PRE_FIX_SNAPSHOT   = HAS_SUPPORT（P7_SAMPLE_RESULTS.jsonl，旧快照，未覆盖）
POST_FIX_RUNTIME   = EXPANSION_ONLY（support=0，expansion=7）
consistent         = true（Post 与运行时规则一致；旧快照差异已记录）
```

旧 `HAS_SUPPORT` 确认为**修复前快照**，不是新的运行时缺陷；`P7_SAMPLE_RESULTS.jsonl` 未被改写。
证据：`P7_CLOSURE_CLASSIFICATION.json`。

## C3：P7-21 / P7-41 原始浏览器证据

| 样本 | 复验次数 | footer | E1 区块 | AI 披露 | 结论 |
|---|---|---|---|---|---|
| P7-21 物理 | 2/2 | 有 | 有 | 否 | PASS |
| P7-41 生物 | 2/2 | 有 | 有 | 1 次为否、1 次为有* | PASS |

\*AI 披露标记来自回答正文是否出现“AI Generated”字样；两次均为“答案支持 + 相关拓展”结构，E1 未进入答案证据。

原始工件：`P7_CLOSURE_E2E.jsonl`、`shots/P7-21_r1.png`、`shots/P7-41_r1.png`。

## 最终状态

```text
E1 语义                ACCEPTED
E1/答案证据隔离         PASS（单元测试 + 浏览器）
77 项回归              PASS
60 条真实样本          保持已接受结果（P7_SAMPLE_RESULTS 未改）
跨学科泄漏              0
untrusted leak         0
P7-21 / P7-41 / P7-51  浏览器 PASS + 原始证据
P7-51 分类             与运行时一致（旧快照已说明）
QCore DELTA            0
Library                25 / 6975 / 2395 / 9578
FTS 正式基线           未改
Judge                  离线辅助，未接生产
Push                   NOT PUSHED
```

**P7 FINAL = ACCEPTED FOR SMALL/MEDIUM-SCALE REAL USE**

已知限制（不阻断）：语文知识类覆盖不足、英语无语法可信资料、支持阈值为启发式、E1 展示为文本区块。
