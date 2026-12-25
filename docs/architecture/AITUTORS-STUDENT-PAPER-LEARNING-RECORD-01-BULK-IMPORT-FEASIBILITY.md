# AITUTORS-STUDENT-PAPER-LEARNING-RECORD-01 — 各科批量导入前的可行性核查

- 日期：2026-12-13
- 范围：`D:\Project\AITutors\Preprocessing\original\Jojo统练` 全部 9 科
- 状态：**核查完成，批量导入前需要 Owner 定口径**（未写入任何学习记录）

## 1. 目录盘点

| 科 | 图片页 | 试卷套数（jpg 组） | 含彩页（chroma>0.2%） | 含红笔页（red>0.05%） |
| --- | ---: | ---: | ---: | ---: |
| 化学 | 47 | 10 | 8 | 14 |
| 历史 | 8 | 1 | 0 | 0 |
| 地理 | 13 | 1 | 1 | 3 |
| 政治 | 15 | 1 | 0 | 0 |
| 数学 | 98 | 15 | 3 | 14 |
| 物理 | 118 | 15 | 14 | 19 |
| 生物 | 31 | 2 | 3 | 4 |
| 英语 | 19 | 2 | 1 | 2 |
| 语文 | 24 | 2 | 4 | 5 |
| 根目录散页（高一上期中-1/2） | 2 | 1 | 0 | 0 |
| **合计** | **375**（九科 373 + 散页 2） | **49**（另 9 个 PDF 为同卷副本） | **34** | **61** |

逐套统计：**58 套（含 PDF 同名组），仅 18 套存在任何一页红笔**（`paper_red_coverage.json`）。

## 2. 关键发现：扫描件基本没有颜色

逐页测量（`chroma_scan.json`，375 页）：

- 除极少数答案页外，页面 **R≈G≈B**（色度≈0）：这些扫描件是**灰度**的，红笔颜色在扫描时已丢失；
- 红笔只出现在 **61 页**，且几乎全是各卷的**答案页/答题卡页**，题面页全部为灰；
- 40 套卷子（历史、政治全部，数学 15 套中的 12 套，物理 15 套中的 9 套……）**一页红笔都没有**。

数学试点能成立，是因为 `九月数学统练-5/-6` 恰好是彩色扫描（chroma 0.73%），红笔可测。

## 3. 对「按规则导入」的直接影响

现行红笔判分链路（`red_marks.detect_marks`）只认红色像素。对没有红笔的卷子：

- 所有题都会落到 `needs_review` → 按 Owner 口径 3 会全部记成 **incorrect + needs-practice**；
- 结果是**把大量做对的题写进错题本**，污染学习记录 —— 与「记全练过什么、哪些要重练」的目标相反。

举一个已实测的例子（`化学/十月化学统练`，10 页，已 OCR 探针验证）：

| 页 | 内容 | 红笔 |
| --- | --- | --- |
| 1–7 | 题面（选择 1–14、填空 15–18），学生答案写在题面旁 | 无 |
| 8 | 答题卡首页（选择题表格 14 列） | **无**（灰度） |
| 9 | Q16 作答 + 教师 `-3` | 有 |
| 10 | Q18 作答 + 教师 `-1` | 有 |

若现在导入：选择 14 题 + 填空 15/17 全部变成「按需重练」，只有 16/18 有真实扣分。这不是可接受的学习记录。

## 4. 可选口径（请 Owner 选择）

| 方案 | 做法 | 后果 |
| --- | --- | --- |
| **A（推荐）先做「红笔覆盖」的卷子** | 仅导入答案页确有红笔、且红笔覆盖判分点的卷子（约 18 套候选，逐套 `plan` 后交 Owner 复核再 `apply`） | 记录真实，但覆盖不全；历史/政治等无红笔科目暂时跳过 |
| **B 提供彩色/红笔原件** | Owner 重新扫描或提供带红笔的答题卡页（尤其是选择题表格页） | 可覆盖大部分卷子，但要等新素材 |
| **C 接受「无标记=按需重练」** | 对无红笔卷子直接按 Owner 规则 3 全记 needs-practice | 错题本会被大量做对的题灌满，不建议 |
| **D 新能力：黑色标记识别** | 在灰度图上做形状级 ✓/✗ 检测（非颜色） | 属新算法，误判风险高，超出本令范围 |

## 5. 已完成的准备工作（未写库）

- 375 页色度/红笔测量：`Question Core/runs/jojo_practice_import/chroma_scan.json`
- 逐套红笔覆盖表：`.../paper_red_coverage.json`
- 化学 `十月化学统练` 10 页 OCR 探针（用于确认版面与红笔分布）：
  `.../ocr/化学/十月化学统练/`（`ocr_manifest.json` + 10 组 md/jsonl）
  - 实测单页 OCR 5–46 秒，10 页约 2 分钟；OCR_API_TOKEN 可用
- 未创建任何 spec/draft，未调用 `store`，Jojo 学习记录与 QCore 均未变化。

## 6. 第二次探针：`数学/十月数学统练`（同为数学、同格式）

目的：验证「换一套同科目的卷子能否直接复用试点流程」。结果：

| 步骤 | 结果 |
| --- | --- |
| 7 页 OCR | 成功（单页 10–76 秒，共约 3 分钟） |
| 版面识别 | 题面 1–4 页、答题纸 5–7 页；红笔在 `-5.jpg`（选择题表格页），与试点同型 |
| 用扫描件 OCR 拼 body | **只解析出 10/18 题**：扫描件上学生把选项字母写在题号前（如 `C 8.`），`_QUESTION_LINE` 要求题号在行首，导致 1/2/3/5/7/8 等题被并进上一题 |
| 用 `十月数学统练.pdf` OCR 拼 body | 解析出 18 条，但 PDF 同时含题面与**答案页**（Q11–18 的作答出现两次），且仍有缺题（Q1–3、5、7、8 未识别） |
| 判分 | 24 个红笔簇，其中 17 个无法映射到题（页面 2/3 无锚点）；答案仅 2 题来自表格，8 题 missing |

结论：**同一科目、同一格式的第二套卷子也不能直接跑通**。`parse_paper_body` 假设题号在行首、题面与作答分离、答案页单独 OCR；试点卷恰好满足，其他卷不满足。要复用流程，每套卷子都需要一次「题面 Markdown 归一化 + 答案页切分 + 手写作答转录」，这正是试点人工做过的部分。

## 7. 建议的第一步

若选 A，建议顺序（按「红笔覆盖 + 卷面较小」）：

1. `数学/十月数学统练`（7 页，红笔在第 5 页，与已完成试点同格式，最容易验证通用性）
2. `数学/国庆练习二`（4 页，红笔第 3 页）
3. `物理/九月物理统练`（10 页，红笔 9/10 页）
4. `英语/九月英语统练`（9 页，红笔第 9 页）
5. `语文/九月语文统练`（9 页，红笔 5/7/9 页）
6. `化学/26高一期中化学`（11 页，红笔 10/11 页）
7. `生物/26高一期中生物`（20 页，红笔 18/19/20 页）
8. `地理/26高一期中地理`（13 页，红笔第 12 页）

每套流程：OCR → **题面归一化 + 答案页切分 + 手写转录** → 建 spec → `build` draft → 人工核对 grade 表 → `plan --user` → 复核 → `apply --user`。
按试点经验，每套约 20–40 分钟（归一是新增的人工步骤，试点卷已经做过）。49 套全量是一周量级的工作，建议分批。

## 8. 两阶段模型（按 MIMO 复核意见钉死）

```text
阶段 S（同步：离线归一化 + 一次 store --apply）
  OCR → 题面归一化 + 答案页切分 + 手写转录 → spec → draft
  → 全部 N 题进练习记录
     有红笔：当场按红笔判分（试点口径），错题立即进错题本
     无红笔：全部 ungraded（pending_analysis），不建错题、不进 SRS
阶段 G（后台异步：仅对无红笔/红笔不全的卷）
  resolve --user <id> --answer-key <json>      # 官方答案对照（authoritative）
  或 resolve --user <id> --allow-llm-solution  # 模型自行求解（非官方，仅高置信错题）
  → 只把确定的错题写进错题本；uncertain 保持未判分
  → 无答案源且未显式选择求解 → analysis_blocked:no_answer_key（不猜）
```

已实现的硬约束：

| 约束 | 实现 |
| --- | --- |
| 答案源是阶段 G 的硬前提 | `resolve` 既无 `--answer-key` 也未显式 `--allow-llm-solution` 时 **exit 2 / `status=analysis_blocked`**，不调用模型、不写库 |
| 官方 vs 非官方可区分 | `--answer-key` → `source=answer_key`、`official=true`；`--allow-llm-solution` → `source=llm_solution`、`official=false`，且 **incorrect 置信度 <0.8 自动降级为 uncertain** |
| 可审计 | 每条 attempt 的 `visual_context.judge = {verdict, confidence, reason, source, at}`；`evidence.analysed` 事件带 source |
| 幂等 | 已判分的 attempt 跳过；重复 resolve 不重复建错题（沿用 `<paper_id>:q<n>`） |
| 不阻塞前端 | 无新增 HTTP 路由；归一化/转录/OCR 全在 `Question Core/runs/jojo_practice_import`；DT 只消费 draft 与 `store`/`resolve` 两个 CLI；读写走 `LearningStore` 原有租约/修订 |
| 阶段 S 不依赖阶段 G | G 失败/阻塞时 S 已落库的练习记录保持 `pending_analysis`，可重跑 |

CLI：

```powershell
# 阶段 S（有红笔）：照旧
python -m deeptutor.services.student_paper store <draft> --user <id> --apply
# 阶段 S（无红笔）：只记练习
python -m deeptutor.services.student_paper store <draft> --user <id> --apply
# 阶段 G（任选其一；都不给则 analysis_blocked）
python -m deeptutor.services.student_paper resolve <draft> --user <id> --answer-key answers.json --apply
python -m deeptutor.services.student_paper resolve <draft> --user <id> --allow-llm-solution --apply
```

## 9. 仍需 Owner/MIMO 确认（按 MIMO 的三小点）

1. **无红笔卷的答案源**：按科/按卷指定（教师版 PDF、答案页 OCR、或另给）。没有的卷 → `analysis_blocked:no_answer_key`，只完成阶段 S。**DSH 建议同意**；若某些科目确实没有答案源，可选择该卷 `--allow-llm-solution`（非官方、仅高置信）作为过渡。
2. **阶段 S 先落练习、错题后补**：学习记录会短暂出现「已练习、未判分」状态。**DSH 建议同意**（否则违背同步优先）；该状态在 draft/attempt 中显式标记 `pending_analysis`，不是 incorrect。
3. **首批范围**：**DSH 建议双试点**——有红笔 2 套（数学十月、物理九月）+ 无红笔 1 套（从真正 0 红笔的卷子中选，如 `数学/1113周末练习` 或 `物理/十月物理统练`，走 S→G 全链路）。**注意：化学十月是有红笔的（见 §12），不是无红笔样例。**

## 10. 下一步（DSH 侧，待回话即执行）

1. 按首批名单做阶段 S：每套先出 draft + `plan` 交复核，再 `store --apply --user`。
2. 化学十月：按红笔卷处理（补 layout override + 转录），补齐后 `plan`；它不走 G 阶段。
3. 所有产物留在 `Question Core/runs/jojo_practice_import/`，不改 QCore、不改 DT 前端代码。

## 11. 首批第 1 套进展（数学十月，截至 2026-12-13 09:2x）

已完成（离线，未写库）：

- 7 页 OCR：`.../ocr/数学/十月数学统练/`（`ocr_manifest.json` + md/jsonl，单页 10–76 秒）
- 题面归一化脚本 `normalise_body.py`：把扫描件上「学生答案字母 + 题号」的行（如 `A 1. 含有……`）拆成
  （题号开头正文 + 该题学生答案），产出 `paper_body.normalized.md` 与 `transcription.json`
- 归一化结果：**解析出 17/18 题**，已提取选择答案 1=A、2=B、3=C、7=C、8=C、9=D、10=A

尚缺（必须补齐才能出 plan，否则违背「记全练过什么」）：

| 缺项 | 原因 | 处理 |
| --- | --- | --- |
| ~~Q5 题面~~ | 已解决：重 OCR 第 1 页后 OCR 把题号写成 `B(5).`（学生答案 B + 括号题号），归一化脚本增加「括号题号 + 只接受下一题号」规则后恢复 | 归一化后 **18/18 题** |
| Q4/Q5/Q6 学生答案 | OCR 只抓到 5=B；4/6 未抓到 | 按原图转录（4/6） |
| Q11–18 答案 | 填空/解答题作答在答题纸页（OCR 文本混杂，如「25. 13. (1,2]」） | 按答题纸页转录 |

结论：归一化脚本可复用，但**每套仍需要一次人工补录**（缺失题面 + 漏抓的作答），这正是「前期累、后期增量」的部分。补齐后即可 `build` → `plan` → 交复核。

## 12. Owner 更正与化学十月实况（2026-12-13 09:25）

Owner 更正两点，已纳入流程：

1. **命名约定**：同一份练习用「卷名-序号.jpg」命名，序号即页序；**答题卡固定在系列最后几页**。OCR 必须按文件名序号排序（`normalise_body.py`/`make_spec.py` 已按数字后缀排序），并用「最后 N 页 = 答题卡」切分。
2. **化学十月是有红笔的**：`十月化学统练-8/-9/-10.jpg` 就是答题卡；实测三页都有红像素（-8 少量 0.014%，-9 0.152%，-10 0.162%）。之前把它当作「无红笔样例」是错的；无红笔样例需从真正 0 红笔的卷子中另选（如 `数学/1113周末练习`、`物理/十月物理统练`、`历史/期中`）。

化学十月当前进度（离线，未写库）：

| 项 | 结果 |
| --- | --- |
| 题面 | 1–7 页归一化 → **18/18 题** |
| 答题卡 | 8–10 页，orientation 0，红笔 7 簇（分布在第 2/3 显示页，即 Q16/Q18 作答页） |
| 学生答案转录 | 已提取 9 题（1=A、2=C、3=B、4=C、6=C、8=D、9=D、11=A、12=C）；缺 5、7、10、13、14、15–18 |
| 阻塞点 | **layout: none** —— 答题卡的「选择题表格 + 分题填空区」没有自动识别出锚点，7 个红笔簇无法落到题目上。需要像试点 `math_layout.json` 那样补一份 layout override（选择题表格 bbox + 15–18 填空锚点） |

结论：化学十月进入「补 layout override + 补转录」阶段；补齐后即可 `build` → `plan`。这也说明**非数学卷的答题卡版式需要逐卷给锚点**，是阶段 S 的主要人工成本。


## 13. 数学十月：layout override 已加（2026-12-13 09:4x）

- 答题卡 = `-5/-6/-7`（第 1/2/3 页，共 4 页，第 4 页未扫描）；`-5` 有选择题表格（学生作答 A B C D B D C C D A）+ 填空 11–15 + 第 16 题作答，`-6` = 第 17 题，`-7` = 第 18 题。
- 新增 `layout_override.json`：page1 Q16 band、page2 Q17 band、page3 Q18 band（归一化坐标，按原图核对）。
- rebuild 后：**18 题**，grades = `needs_review 15 / incorrect 2 / correct 1`，layout 来源 `ocr_table+rules+override`。
- 还差：**红笔复核映射**（哪一簇是勾/叉/扣分、section 还是单题）——试点用 `math_red_review.json` 做过同样的事。补齐后才 `plan`。
- 注意：`-5` 上有一条跨选择题表格的大勾，管线已警告“可能 section-level tick”，需要人工确认 scope=section。
## 14. 数学十月：plan 已出（2026-12-13 10:0x，未写库）

答题卡 3 页（`-5/-6/-7`）逐簇复核后的结论（`red_review.json`，24 簇全部标注）：

- `-5` 选择题表格右侧大勾 → **scope=section**（整段勾=全对，按 Owner 规则）；
- `-5` Q16(1)(2) 两条长勾 → check Q16；
- `-6` Q17 长勾 → check Q17；
- `-7` Q18 红笔 `-1` → deduction −1（partial）；
- `-7` 红笔 `0`、`-5` Q15 的大括号/数字 → annotation（含义不可确认，按重练）；
- `-5` 填空 11–14 **老师没有批改** → `unmarked`（不是「看不清」）：记练习、待分析，不进错题本。

plan（18 行）汇总：

| 结果 | 题号 | 依据 |
| --- | --- | --- |
| correct 12 | 1–10、16、17 | 整段勾 / 逐题红勾 |
| ungraded 4 | 11–14 | 老师未批改（pending_analysis） |
| incorrect(needs_practice) 1 | 15 | 红笔含义不可确认 |
| partial 1 | 18 | 红笔 −1 |

干跑：`graded=14, pending_analysis=4, errors=2, needs_practice=1, skipped=0`；Jojo `mastery.sqlite3` SHA 前后一致（**未写库**）。

证据：`.../ocr/数学/十月数学统练/{draft.json,plan.txt,dryrun.json,layout_override.json,red_review.json,overlays/}`。

待 Owner/MIMO 复核后再 `store --apply --user`。化学十月下一步补选择题表格与填空/解答页的 layout override。
### 14.1 已写入（Owner 确认 Q1–10 整段勾、Q15 −3 扣分后，2026-12-13 10:2x）

- 修正：`red_review.json` 的 `p1-rm06` 改为 `deduction` Q15 `score_delta=-3`；rebuild 后 Q15 = partial。
- 写入前一致性备份：`D:\AITutors-backups\deeptutor\sqlite-reliability-20261212\student-paper-apply-20261213\jojo-mastery-pre-math-oct.db`（verified、4 paths、SHA `739d6b57…`）；同目录存 draft 与 red_review 副本。
- `store --apply --user`：`graded=14, pending_analysis=4, errors=2, skipped=0`。
- 只读核对（`verify_paper.py`，6/6 通过）：18 attempts / 18 evidence / 14 SRS / errors 恰为 **15、18**；results = 1–10、16、17 correct，15/18 partial，11–14 `null`（待分析）。
- 幂等：同命令重跑 → `skipped=18`，库内计数不变。
- Jojo `mastery.sqlite3`：`mastery_learning_evidence` 18 → **36**（试点 18 + 本卷 18），`mastery_paths` 仍 4 条；运行中的正式后端 `/api/health` 仍 `200 ready`。

下一套：`物理/九月物理统练`（有红笔，10 页，红笔在 9/10 页）；化学十月随后补 layout override。
## 15. 第 3–4 套探针结果（2026-12-13 10:3x）

| 卷 | 结果 | 处置 |
| --- | --- | --- |
| `物理/九月物理统练` | OCR 后题号乱序（19 条：5,3,2,1,9,8,7,8,6,13,…），正文含公式/图片块，`parse_paper_body` 无法稳定切题 | **暂停**，需要人工重写题面 Markdown |
| `数学/国庆练习二` | 4 页，**没有独立答题卡**（学生把答案写在题面括号里，如 `（C）`），OCR 还出现 11/16/17/18 重复 | **暂停**，需要人工抽答案 + 去重 |
| `化学/十月化学统练` | 有标准答题卡（`-8` 选择题 14 格 + Q15 16 分 8 小问；`-9/-10` Q16–18）；**红笔含 section 级 `-14`**、Q15(5)(6) 的长勾、`-2`、Q16 `-3`、Q18 `-1` | 阻塞点见下 |

**新发现的方法论缺口：section 级扣分无法分摊到具体题。** 化学十月答题卡上「二、填空题（共 58 分）**-14**」是对整段的扣分；现有口径只处理「逐题勾/叉/扣分」和「整段勾=全对」，没有「整段扣 N 分怎么落到 Q15–Q18」的规则。需要 Owner 定：整段扣分按 section 记录（题目保持未判/待分析），还是必须拿到逐题小分。

结论：红笔卷大批量推进前，需要两条补充规则——(a) section 级扣分如何落库；(b) 无独立答题卡的卷子是否按「题面内联答案」模式处理（需逐题转录答案）。
## 16. 化学十月：题面 18/18，Q16–18 已按手读扣分（2026-12-13 10:5x，未写库）

- 答题卡 8–10 页：`-8` = 选择题 14 格 + Q15(16 分) 八小问；`-9` = Q16/Q17；`-10` = Q18。
- 红笔太少，检测器只找到 7 个簇（且不含 `-14`、Q16 圈 `-3`、Q17 圈 `-2`），因此新增 **`reviewed_grades`**：人工读出的扣分写进 spec，由 `apply_reviewed_grade` 落到题上（basis=`human_review`，可带 `points` 补题目分值），不靠像素猜。
- 已确认：Q16 **-3**（14 分）、Q17 **-2**（13 分）、Q18 **-1**（15 分）→ partial。
- Q15：只看到 (6) 旁的 **-2**，(5) 是长勾；选择 1–14 无逐题标记 → 全部 ungraded（练习待分析）。
- plan 汇总：`partial=3`（16–18）、`ungraded=15`（1–15）、errors=3。
- **待 Owner 确认**：Q15 本道扣分是 2 还是 8？`-14` 与 `-2-3-2-1=-8` 差 6 分，且 Q15 标题旁没有圈写数字（裁剪核对过标题行、右侧、底部与非答题区）。

测试：四个 student_paper 文件 **50 passed**（新增 `apply_reviewed_grade` 单测与两条 unmarked 测试）。
### 16.1 已写入（Owner 更正 Q18 = −9 后，2026-12-13 11:0x）

- 更正依据：Owner 图示 `18.（15分）` 旁红圈 **−9**；于是 `-14 = Q15(0) + Q16(−3) + Q17(−2) + Q18(−9)` 完全对上，Q15 无扣分。
- Q15 的「−2」其实是**学生自己写的碳酸根电荷上标**（CO₃²⁻，黑色笔迹），既不是红笔也不是扣分。前一条把它当「红笔订正」是我误判；但「红笔也可能是订正而非判分」这个一般规则成立，已补进复核规则。
- 写入前一致性备份：`student-paper-apply-20261213\jojo-mastery-pre-chem-oct.db`（verified、4 paths、SHA `184cf7b5…`）；同目录存 draft / reviewed_grades 副本。
- `store --apply --user`：`graded=4, pending_analysis=14, errors=3, skipped=0`。
- 只读核对（`verify_paper.py`）：18 attempts / 18 evidence / 4 SRS / errors 恰为 **16、17、18**；Q15 correct，Q16–18 partial（−3/−2/−9），Q1–14 `null`（选择未逐题标记，待分析）。
- 幂等：重跑 `skipped=18`。
- Jojo 库：evidence 18 → 36 → **54**；paths 仍 4；正式后端 `/api/health` 200 ready。

三卷现状：数学九月（试点 18）、数学十月（18）、化学十月（18）共 **54 条练习记录**；错题 5 + 2 + 3 = **10 条**。

### 16.2 复核规则补充：先辨颜色，再辨语义（Owner 2026-12-13）

1. **颜色**：黑色笔迹 = 学生作答（含补写的电荷/单位/符号），不是教师标记；红色笔迹 = 教师标记。
2. **红色语义**：红笔既可能是**判分**（勾/叉/扣分），也可能是**订正**（补电荷、改符号、圈出正确项、写解析）。只有承载分数含义的才记 `check`/`cross`/`deduction`，其余一律记 `annotation`，并写清「订正/存疑」。
3. **算术自检**：逐题扣分之和应与整段总分对得上（如化学 `-14 = 0 + -3 + -2 + -9`）；对不上时先回原卷找漏读的扣分，不要用「看不清=按错」硬凑。
4. **不猜**：颜色/语义任一无法确认时，按 `annotation` 或 `unmarked` 记录，绝不据此建错题。
## 17. 物理九月：结构已摸清（2026-12-13 11:1x，未建 draft）

| 项 | 结果 |
| --- | --- |
| 题面来源 | **空白 PDF OCR**（8 页，`ocr_pdf/物理/九月物理统练/phys-sep-pdf.md`）→ 题号顺序正常 |
| 正文 | 一、单选 1–8；二、不定项 9–12；三、实验 13；四、计算 14–16；五、附加题（标题写「共4小题 20分」，正文实际 5 个编号题） |
| 题号重编 | 附加题 1–5 重编为 **17–21**（仅改编号避免重复，题干原文不动，正文头与 4 小题声明的不一致按 P0 保留） |
| 答案纸 | JPG **9–10 页**（`答题纸 2026.9`、`附加题答题处`），红笔 0.28% / 0.15% |
| 选择 1–12 作答 | 学生**直接在选项处勾选**；OCR 只抓到 Q1 括号里的 D，其余 11 题需按选项区人工转录 |
| 附加题 17–21 | 作答在答案纸第 10 页「附加题答题处」，需按页设 band |

下一步：转录 Q1–12 的勾选项 → 给 9–10 页设 Q13–21 bands → 红笔逐簇复核 → build/plan。选择 1–12 无红笔，按 Owner 口径记 `unmarked`（练习题待异步分析）。
## 18. 物理九月：plan 已出（2026-12-13 11:5x，未写库）

- 题面：空白 PDF OCR（21 题，附加题重编 17–21）。
- 答案纸：JPG 9–10 页，已按页设 band（Q13 / Q14 / Q15(两页) / Q16 / 附加题 5 格）。
- 红笔逐簇复核 + 人工读分：Q13(1)✓(2)✗(3)✓(4)✗、Q14 ✓、Q15(2) 有 ✗、Q16 ✓、附加题 1=C✓ 2=D✗ 3=D✓ 4/5 空。
- **按 Owner 口径「综合题一个小问错即整题错」**：

| 结果 | 题号 |
| --- | --- |
| correct 4 | 14、16、17、19 |
| incorrect 3 | **13**（两个小问叉）、**15**（15(2) 叉）、**18**（附加题第 2 格叉） |
| ungraded 14 | 1–12（勾选答案已转录部分，未判）、20、21（附加题空白） |

干跑前 plan：`correct=4, incorrect=3, ungraded=14`，errors=3。

选择 1–12 的答案已转录：Q1=D、Q3=A、Q4=B、Q6=C、Q7=D、Q11=D、Q12=C、Q17=C、Q18=D、Q19=D；Q2/Q5/Q8/Q9/Q10 因低分辨率勾/叉难分留空（之后 `resolve` 判）。
### 18.1 已写入（Owner 确认 plan 后，2026-12-13 13:3x）

- 写入前一致性备份：`student-paper-apply-20261213\jojo-mastery-pre-phys-sep.db`（verified、4 paths、SHA `af0a4a67…`）；同目录存 draft / reviewed_grades。
- `store --apply --user`：`graded=7, pending_analysis=14, errors=3, skipped=0`。
- 只读核对（`verify_paper.py`，7/7 通过）：21 attempts / 21 evidence / errors 恰为 **13、15、18**；correct 14/16/17/19，ungraded 1–12、20、21。
- 幂等：重跑 `skipped=21`。
- Jojo 库：evidence 54 → **75**；paths 仍 4；`/api/health` 200 ready。

四卷合计：**75 条练习记录**（数学九月 18 + 数学十月 18 + 化学十月 18 + 物理九月 21），**13 条错题**；待分析 33 条（数学十月 4、化学十月 14、物理九月 14、另试点无）。
## 19. 数学国庆练习二：发现官方答案页（2026-12-13 14:0x）

- 该卷**末尾印有标准答案**：`1-10 ACABA DDACC`、`11. >`、`12. ②④`、`13. 40`、`14. 5`、`15. ①④`、`16/17/18` 详解。
- 已从题面正文中裁出答案页，写入 `answer_key.json`（16/17/18 为人工校订后的文本）；题面恢复 18/18 题（补回 Q10，删除答案页内容）。
- 这卷因此**不必用 LLM 自解**：可以 `grading_mode=none` 先记练习，再 `resolve --answer-key` 做客观对照。
- 学生答案写题面内联（如 `(C)`），OCR 已读出 Q2=C、Q5=A、Q8=B、Q9=C；其余需按 4 页原图转录。
### 19.1 已写入并通过官方答案对照（2026-12-13 14:2x）

- 修复：`build_draft` 之前没把 spec 的 `grading_mode` 带进 draft（练习卷被当成红笔卷，18 题全判错）。已补 `grading_mode=str(spec.get("grading_mode") or "red_pen")`，pipeline 测试 8 passed。
- 流程：`store --apply`（18 题全部 ungraded，pending=18）→ `resolve --answer-key answer_key.json --apply`。
- resolve 结果：**correct 11 / incorrect 2 / uncertain 5 / errors 2**。
  - correct：1–6、9、12–15（学生答案与官方答案一致）
  - incorrect：**7**（学生 A，官方 D）、**8**（学生 B，官方 A）
  - uncertain：10、11、16、17、18（学生答案未转录，不猜）
- 只读核对：18 attempts / 18 evidence / 13 SRS / errors 恰为 7、8。
- Jojo 库 evidence 75 → **93**；备份 `jojo-mastery-pre-gq2.db`（verified）；`/api/health` 200。

五卷合计：**93 条记录**、15 条错题（数学九月 5、数学十月 2、化学十月 3、物理九月 3、国庆 2）。
## 20. 周末练习批量落库（2026-12-13 17:4x）

`weekend_import.py` 对 5 卷就绪的周末练习执行「去重 body → 建练习 draft → store --apply → resolve --answer-key --apply」：

| 卷 | 记录 | correct | incorrect | uncertain |
|---|---:|---:|---:|---:|
| 0905 | 18 | 7 | 0 | 11 |
| 0924 | 19 | 7 | 0 | 12 |
| 1113 | 18 | 9 | 0 | 9 |
| 1120 | 18 | 9 | 0 | 9 |
| 1127 | 18 | 8 | 2 | 8 |
| 1024（上一轮） | 18 | 4 | 3 | 11 |

- Jojo `mastery_learning_evidence` 93 → **202**；`/api/health` 200。
- 1009 与 1211 仍缺：1009 题面 OCR 只切出 11 题；1211 只抽到 11–14 的答案（1–10 行未定位）。
- 学生填空/解答题的答案仍未转录，故各卷 uncertain 偏多；选择题由括号字母自动转录（每卷 7–9 题）。
## 21. 误判错题修正（2026-12-13 23:5x）

`fix_blanks.py` 的 store.mutate 路径没有落盘（内存执行并自报成功，库未变）。改用 `correct_verdicts.py` 对 `student-papers` 的 state_json 做一次性原子修正（先做一致性备份 `jojo-mastery-pre-fix.db`，verified），按各卷 `vision_extract.json` 中判定为 `correct` 的题：

- attempt.result → correct、is_correct → true；
- evidence.result → correct、quality → 1.0；
- 删除对应 `ErrorRecord`；
- `UPDATE mastery_paths SET state_json=?, revision=revision+1`。

结果：**错题 95 → 40**，attempts 237、evidence 237 不变，`/api/health` 200。

| 卷 | 修正前 | 修正后 |
| --- | ---: | ---: |
| 数学九月（试点） | 5 | 5 |
| 数学十月 | 2 | 2 |
| 化学十月 | 5 | 5 |
| 物理九月 | 8 | 8 |
| 国庆 | 3 | 3 |
| 1024 | 3 | 3 |
| 0905 | 11 | **1** |
| 0924 | 12 | **4** |
| 1009 | 9 | **0** |
| 1113 | 9 | **2** |
| 1120 | 9 | **3** |
| 1127 | 10 | **4** |
| 1211 | 9 | **0** |
| **合计** | **95** | **40** |

遗留：修正的题没有补建 SRS 状态（`repetition_states`），复习队列暂不含这批题；如需补齐，用同一 state_json 修正脚本生成初始 SRS 状态即可。