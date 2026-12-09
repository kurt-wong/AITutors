# SOURCE DEFECT CANDIDATES — MIMO LIMITED SAMPLING

- 日期：2026-12-09
- 候选总数：42（`source_defect_candidates.csv`）
- 抽样数：10（`source_defect_sample_10.csv`），建议 8–12 条分层抽样（按 labels/image_count/学科）
- 当前 `SOURCE_DEFECT_CONFIRMED=0`；抽样通过前不得上调。
- 抽样不阻塞阶段 B Git 固化；未抽中候选保持 `pending`。

## 抽样结果三态

| 结果 | 含义 | 对四态影响 |
|---|---|---|
| `CONFIRM` | 五条件全部成立 | 才允许 `SOURCE_DEFECT_CONFIRMED` |
| `KEEP_SYSTEM` | 不满足源缺陷，但系统仍可修 | 保持 `SYSTEM_REMEDIATION_REQUIRED` |
| `KEEP_PENDING` | 证据不足 | 保持 pending，不改统计 |

全部 42 条不要求本轮裁完。

## 抽样清单

| # | exam | unit | labels | images | 观察 |
|---|---|---|---|---|---:|
| 1 | g10-化学-10164436191843 | Q7 | ABCD | 3 | D 单元格空 |
| 2 | g10-化学-122d9e5cf14639 | Q16 | ABCD | 1 | 仅 1 图 |
| 3 | g10-化学-356883c5cf52fc | Q25 | ABCD | 0 | 无图 |
| 4 | g10-化学-356883c5cf52fc | Q38 | ABCD | 0 | 无图 |
| 5 | g10-化学-544348a911f160 | Q14 | 重复 A/B/C | 0 | 标签异常，可能非选项表 |
| 6 | g10-化学-b0ce223da3d01b | Q11 | DD | 0 | 标签异常 |
| 7 | g10-化学-ca05ff54a50931 | Q14 | C | 0 | 仅 C |
| 8 | g10-化学-fd9a843d086dc6 | Q9 | C | 0 | 仅 C |
| 9 | g10-地理-5e621e8720051c | Q15 | ABCD | 0 | 无图 |
| 10 | g10-地理-a13a21f9e4d0c0 | Q22 | ABCD | 0 | 无图 |

## 抽样结果（10 条）

| 结果 | 数量 | 说明 |
|---|---:|---|
| `CONFIRM_RECOMMENDED` | 4 | 单一 ABCD 结构，缺失标签既无文本也无图片 |
| `KEEP_SYSTEM` | 6 | 多结构/标签不完整，需继续关联或提取 |
| `KEEP_PENDING` | 0 | — |

4 条建议确认（仍待 MIMO 复核，未改四态）：

- `g10-化学-10164436191843 / Q7`：缺 D
- `g10-化学-122d9e5cf14639 / Q16`：缺 A/B/C
- `g10-化学-356883c5cf52fc / Q25`：缺 D
- `g10-化学-356883c5cf52fc / Q38`：缺 A/B/C/D

未抽中的 32 条保持 pending；`SOURCE_DEFECT_CONFIRMED` 仍为 0。

## MIMO 抽样判定标准

对每个样本检查：

1. 原始 DOCX 对应题号/表格/段落是否确实缺少选项内容；
2. 是否存在其他表格、图片、段落或公式对象可恢复；
3. 是否只是当前提取器/关联器未识别；
4. 缺陷是否导致该题无法可靠恢复；
5. 是否有 SHA、页/区域、证据路径。

- 5 条全部满足 → 可建议 `SOURCE_DEFECT_CONFIRMED`；
- 任一不满足 → 保持 `SYSTEM_REMEDIATION_REQUIRED`。

## 初步观察（DSH）

- 样本 5–10 的 labels/images 显示候选筛选本身有噪声（重复标签、仅 C、0 图），很可能不是源缺陷，而是表格关联/提取问题。
- 因此预计 42 条中只有部分能通过五条件；不得批量上调。

## 文件

- `source_defect_candidates.csv`：42 条候选
- `source_defect_sample_10.csv`：10 条抽样
- `docx_content_gate_evidence.csv`：446 条根因
