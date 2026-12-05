# Learning Material Library 学科覆盖与检索质量 — 最终报告

- Date: 2026-12-06
- Verdict: **COMPLETED — READY FOR REAL USE WITH DOCUMENTED COVERAGE LIMITATIONS**
- Push: NOT PUSHED；生产数据写入：无

## A. 资料层

| 学科 | 材料 | Units | Eligible | Trusted | Chunks |
|---|---|---|---|---|---|
| 化学 | 5 | 1913 | 1243 | 1243 | 2697 |
| 历史 | 2 | 516 | 129 | 129 | 713 |
| 地理 | 2 | 450 | 93 | 93 | 593 |
| 政治 | 2 | 680 | 135 | 135 | 843 |
| 数学 | 3 | 943 | 409 | 409 | 1473 |
| 物理 | 4 | 530 | 96 | 96 | 691 |
| 生物 | 3 | 705 | 112 | 112 | 851 |
| 英语 | 17 | 680 | 46 | 46 | 1029 |
| 语文 | 11 | 817 | 384 | 384 | 1157 |

- 合计 25 材料 / 6975 Units / 2395 Eligible / 9578 Chunks，与已接受基线一致。
- 英语：17 份材料、680 Units、46 Eligible（含新增 15 份褚老师语法系列）；R@5 0.615，名词性从句/状语从句/虚拟语气/主谓一致仍缺。
- 语文：古诗文/语用 15 主题全部 COVERED_TRUSTED（含新增 9 份文言 docx）。
- 数学/化学：主题覆盖完整（15/15、11/11 主题命中）；物理缺振动与波、光学、热学；生物缺进化、生物技术。
- 政治：人民代表大会制度具体内容**无正文**（与 P7 A3 一致，不用泛政治页填充）；其余基础主题覆盖。
- 历史/地理：基础主题覆盖，地理检索仍弱于其他科。
- 本地未导入 PDF 73 个（已导入 34 份：25 原有 + 9 文言 docx 生成 PDF + 15 褚老师语法 PDF 中的 15 份；剩余为测试/刷题文件，未导入）。

## B. 检索层（生产 FTS 链路，修复前后同一 120 条 Gold）

| 指标 | 修复前 | 修复后 |
|---|---|---|
| Recall@1 | 0.725 | 0.813 |
| Recall@5 | 0.802 | 0.885（导入文言/英语材料后） |
| Recall@10 | 0.802 | 0.901 |
| MRR | 0.943 | 0.943 |
| 跨学科泄漏 | 0 | 0 |
| untrusted 泄漏 | 0 | 0 |

- 91 条有正文 gold 的问题；29 条 NO_EVIDENCE（资料边界，不参与召回分母）。
- 改进来源：`service.py` 在严格 coverage gate 无结果时执行一次 relaxed recovery（coverage≥0.3 或 present≥2），仍走 subject/eligible SQL 过滤；9 条问题由此恢复 gold，0 泄漏。
- 失败分类：{'QUESTION_OUTSIDE_COVERAGE': 29, 'RETRIEVAL_MISS_RANKED_WRONG': 6, 'OK': 73, 'FIXED_BY_RELAXED_FALLBACK': 9, 'RETRIEVAL_MISS_EMPTY_AFTER_GATE': 3}。
- 英语 0.333、语文 0.5、地理 0.889、物理 0.909 —— 英语/语文主要受资料正文限制，地理/物理为排序与词法召回。
- E1 隔离：沿用 P7 已验收的 chat 分区逻辑，浏览器与单元测试均显示 E1 不进答案证据。

## C. 学生端真实使用（九科各 1 条代表问题，真实浏览器）

| 学科 | 结果 | 答案 footer | E1 区块 | AI 披露 |
|---|---|---|---|---|
| 数学 | ANSWER_SUPPORTED | 有 | 有 | 无 |
| 物理 | ANSWER_SUPPORTED | 有 | 有 | 有 |
| 化学 | ANSWER_SUPPORTED | 有 | 无 | 无 |
| 生物 | ANSWER_SUPPORTED | 有 | 有 | 有 |
| 英语 | NO_TRUSTED_EVIDENCE | 无 | 无 | 有 |
| 语文 | EXPANSION_ONLY | 无 | 有 | 有 |
| 政治 | EXPANSION_ONLY | 无 | 有 | 有 |
| 历史 | ANSWER_SUPPORTED | 有 | 有 | 有 |
| 地理 | EXPANSION_ONLY | 无 | 有 | 有 |

- 数学、物理、化学、生物、历史：`ANSWER_SUPPORTED`（有来源与页码）。
- 英语：`NO_TRUSTED_EVIDENCE`（符合覆盖缺口，未伪造来源）。
- 语文、政治、地理：`EXPANSION_ONLY`（有相关拓展，无答案支持 footer）——语文政治为资料缺口，地理为排序限制。

## C+. 文言 docx 导入（2026-12-06）

Owner 指出 `tests/教辅书` 下存在文言 docx；此前盘点只扫描 `*.pdf`，误将“文言虚词/翻译/断句”记为 NOT_FOUND。
确认 `必背18个文言虚词+小故事练习`、`必背120个文言实词（1-40/41-80/81-120）`、`120个文言实词小故事`、
`文言翻译`、`文言断句`、`文言语法（词类活用、特殊句式）`、`文言句式` 均含完整正文。

已通过既有 pdf_text 路径导入 **9 份材料**（docx→文本 PDF，源 docx 未修改，hash 见 `inventory/docx_source_map.json`）：
新增 Units 214、Eligible 211；语文 2→11 材料、173→384 Eligible；15 个古诗文/语用主题全部 COVERED_TRUSTED。
浏览器复验“文言虚词‘之’的用法”：**答案支持 footer 有**（《文言句式》p20、《必背18个文言虚词》）。
120 条复测：Recall@5 0.885、语文 R@5 0.615。

## C++. 英语语法 PDF 导入（2026-12-06）

Owner 指出 `褚老师` 系列语法 PDF；此前盘点将这些 PDF 归入“未导入测试文件”，未识别其语法内容。
实际确认 15 份 PDF（代词/名词/形容词副词/数词/情态动词/动词/语态/非限定动词/定语从句/时态×6），
共 45 页、文本层完整；已通过 pdf_text 路径导入 **15 份材料**（Units 43、Trusted 41，0 门禁放宽）。

- 英语 Eligible：5 → **46**；Library 合计 **49 材料 / 7234 Units / 2647 Eligible / 10047 Chunks**；
- 英语 R@5：0.333 → **0.615**；NO_EVIDENCE 26 → 16（English 查询有了正文 gold）；
- 7 条英语语法检索（完成时/过去完成时/定语从句/被动/非谓语/情态动词/名词复数）全部命中褚老师资料；
- 浏览器复验“现在完成时和一般过去时的区别”：**答案支持 footer 有**（《褚老师大话现在完成时》p2），并另有 E1 拓展；
- 仍缺主题：名词性从句、状语从句、虚拟语气、主谓一致（本系列未覆盖）。

## D. 工程层

- 代码修改：仅 `Knowledge Intelligence/Retrieval/service.py` 增加严格 gate 后的恢复回退；无 API/接口变更。
- 测试：`test_retrieval_p4.py` 7 passed；P5/P7 回归 77 passed；九科浏览器 9/9 成功执行。
- 数据保护：QCore DELTA 0；MinIO `aitutors-learning-materials` 与 DB hash 25/25；KFC/V0.1 hash 未变；Preprocessing 8 项 dirty 保留。
- Git：本地提交（Root），未 push；DeepTutor 无代码变更，gitlink 保持 c1ee17a7b。

## E. 最终裁决

- 任务完成；系统可以继续真实使用。
- 已具备可信检索：数学、化学、历史（R@5=1.0），生物/物理/政治接近（≥0.86）。
- 存在明确覆盖限制：英语语法（仅 5 eligible）、语文文言虚词/翻译/断句、政治人民代表大会制度正文、物理三主题、生物两主题。
- 下一阶段最值得投入：英语语法正文 OCR/质量门禁重建；语文文言专题资料；之后才是检索排序优化。


## F. 全量教辅目录盘点（2026-12-06 补充）

`tests/教辅书` 共 **156 份**文档（106 PDF / 50 DOCX，九科）：
已导入 Library **43 份**（SHA256 34 + 标题 5 + docx 派生 4），未导入 113 份；48 份 PDF 为无文本层扫描件。
分科文件数：语文 87（50 DOCX，仅 11 份已导入）、英语 20（17 已导入）、化学 11、数学 9、物理 8、生物 6、地理 6、历史 5、政治 4。
明细见 `inventory/full_auxiliary_catalog.json` 与 `inventory/auxiliary_books_report.md`；
优先可导入项：语文剩余 DOCX（默写/诗歌/文学类文本/必修梳理）、有文本层但未导入的 38 份 PDF；
需 OCR：通关宝典系列 25 份扫描件、《试题调研》大件、《地学大辞典》1846 页。
