# AITUTORS — QCore Source Relation Audit

- 日期：2026-12-10
- 状态：**只读核查完成，未修改代码、未修改 QCore/LML 数据**
- 数据库：`qcore_six_subject_accept_01`

## 1. 核查结论

### 1.1 题目与来源文档

| 指标 | 当前值 |
|---|---:|
| Questions | 228,506 |
| Revisions | 246,164 |
| Question Instances | 228,506 |
| Distinct source_document_id | 10,600 |
| 有 Instance 的 Question | 228,506 |
| 无 Instance 的 Question | 0 |
| Instance 中 source_document_id 为空 | 0 |
| 同一 Question 有多个 Instance | **0** |
| 同一 Question 有多个 Source Document | **0** |
| Source Document 含多道题 | 10,546 |

### 1.2 已发布题目

按 `qcore_state_history` 最新 revision 状态：

```text
published questions = 228,492
published revision rows = 228,930
```

- 所有已发布 Question 都至少有一个 Instance；
- 有 15,808 个“已发布 revision”没有精确对应 revision_id 的 Instance；
- 但对应 Question 仍有 Instance，所以不构成“无来源题目”。

### 1.3 `paper_segment_id` 的真实状态

- 不是 `qcore_question_instances` 的独立列；
- 存在 `payload.paper_segment_id`：
  - 228,331 条 Instance 有值；
  - 175 条为空；
  - 10,589 个不同值；
- 对 g10 数据，`paper_segment_id` 通常等于 `source_document_id`，不是另一份试卷的出现记录；
- 当前生产数据没有“同一题在两个试卷产生两个 Instance”的事实。

### 1.4 原始文件与标题

Candidate payload 的 `source` 包含：

```text
source_document_id
grade
subject
source_pdf_ref
source_md_ref
manifest_ref
```

覆盖情况：

- 229,706 个 candidate 都有 `source_document_id`；
- 229,706 个 candidate 都有 subject；
- 229,706 个 candidate 都有 grade；
- 229,706 个 candidate 都有 manifest_ref；
- 229,706 个 candidate 都有 source_md_ref；
- 157,751 个 candidate 有 source PDF content hash。

`source.md` 第一行是可读标题，例如：

```text
2023北京重点校高一（下）期末化学汇编
2023北京一零一中高一（下）期中
2024北京重点校高一（下）期末化学汇编
2020-2022北京重点校高一（上）期中化学汇编
```

在活动目录可提取标题的 Source Document：

```text
9,840 / 10,600
```

标题中可识别：

```text
年份：9,382
年级：9,331
考试类型：9,238
```

考试类型关键词包括：期中、期末、月考、模拟、统练、周测、单元、专题、高考、联考、学业水平、合格考、竞赛等。

### 1.5 原始文件可达性

- 7,686 份 g10 Source Document 在 `Question Core/runs` / `AITutors/runs` 中找到 `paper.json` 和 `source.md`；
- 2,591 份旧资料的 `source_md_ref` 是绝对路径，文件实际存在；
- 仍有约 323 份在当前两个 runs 根中未通过 `paper.json` / 绝对 source_md_ref 定位，可能在其它归档或旧 run 根中；
- g10 的 paper 目录存在 `source.pdf`，但 QCore candidate 的 `source_pdf_ref` 对其为空，PDF hash 未进入 QCore 来源记录；
- 旧资料有 `source_pdf_ref` content hash，但 locator 只保存原始文件名，不保证能从当前活动根直接反查。

## 2. 关键判断

### 2.1 哪些能力现在已经具备

- 所有题目都能反查至少一份 Source Document；
- Source Document 有学科、年级；
- 9,840 份来源文档有可读标题；
- 标题能提供年份、年级、考试类型；
- 能按来源文档聚合题目数量、已发布/未发布数量；
- 可以做“按科目、年级、标题、来源文档”的题库概览。

### 2.2 哪些能力当前不具备

- 不能计算同一道题跨试卷出现频率；
- 不能计算多 Instance 的复现次数；
- 不能仅凭 `paper_segment_id` 把同一题拆成不同试卷出现；
- 不能对所有 Source Document 保证 PDF 原始路径/hash 都可从 QCore 直接取得。

原因不是 UI，而是当前生产数据中：

```text
Question : Instance = 1 : 1
```

即每题只有一个出现记录。若需要复现频率，必须在导入/合并阶段保留多个 Instance，这不是统计接口能补出来的。

## 3. 建议的题库概览设计

### 3.1 先建立 Source Document 读模型

不修改 QCore 数据；从以下来源生成只读投影：

```text
qcore_candidates.payload.source
  + source.md 第一行标题
  + manifest / source refs
```

建议字段：

```text
source_document_id
paper_title
subject
grade
academic_year
semester
exam_type
region
school
question_count
published_count
source_file_status
```

考试类型只按确定规则提取；无法判断时写 `unknown`，不从题目正文猜。

### 3.2 题库概览展示

```text
Question Core · 题库概览

总量        228,506
已发布      228,492
来源文档    10,600
有效标题    9,840

按学科
按年级
按考试类型
按学年 / 学期
按试卷来源（source_document_id + title）
```

不再展示 22 万道单题列表；单题内容由 Chat、Mastery、拍照讲题按需调用。

### 3.3 复现频率暂缓

只有当实际数据出现：

```text
同一 question_id
  → 多个 instance_id
  → 不同 source_document_id / paper_segment_id
```

时才实现：

- 单题出现频率；
- 跨试卷复现；
- 高频题 Top N。

在此之前不应把 `paper_segment_id` 或 Source Document 数量包装成“题目复现频率”。

## 4. 数据缺口

1. 323 份 Source Document 尚未在当前两个 runs 根定位到完整文件链；
2. 760 份 Source Document 未提取到标题；
3. g10 的 PDF 原始 hash 未进入 QCore source 记录；
4. 当前没有多 Instance，无法支持跨试卷频率；
5. 考试类型需要标题解析规则，暂未形成正式分类服务。
