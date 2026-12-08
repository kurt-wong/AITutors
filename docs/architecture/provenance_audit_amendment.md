# provenance_audit_amendment.md — 九科生产履历审计 §7 统计口径勘误

- 日期：2026-12-08
- 对应报告：`AITUTORS-GRADE10-NINE-SUBJECT-PRODUCTION-PROVENANCE-AUDIT-01.md`
- 触发：MIMO 独立复核指出原 §7 把两套 NEEDS_REVIEW 统计口径混写
- 性质：只读审计勘误；不改变生产数据

---

## 1. 被勘误的原文

原 §7 写作：

> NEEDS_REVIEW 实际进入官方链 30,936；**NEEDS_REVIEW 从未进入处理链 121,856**。

问题：121,856 被呈现为 JSON 直接统计结果，但实际是“152,792 − 30,936”的减法；而 JSON 直接统计（按 `(paper, printed_number, question_numbers, section)` 匹配）得到的是 20,400 / 132,392。两套数字对象不同，不能混用。

## 2. 两套口径的准确定义

### 口径 A：D `full5` 包内 Unit 口径（30,936 / 121,856）

| 项 | 值 | 说明 |
|---|---:|---|
| NEEDS_REVIEW 总量 | 152,792 | `artifacts/exams/*/manifest.json` 中 `status=NEEDS_REVIEW` |
| D `full5` 包内 NEEDS_REVIEW Unit | **30,936** | D 包生成/运行记录（按包内 Unit 计） |
| 未进入 D `full5` 包的 NEEDS_REVIEW Unit | **121,856** | 152,792 − 30,936（**减法**，不是 JSON 直接统计） |

- 对象：D `full5` 包内实际存在的 Unit。D 包是对 DOCX 重新解析得到的 Unit 集合，**不是** exam-import Unit 的一一映射。
- 时间点：D 批次（2026-12-07）包生成/运行。
- 依据文件：`arch_d_batch/out_full5/run_summary.json`、`arch_d_batch/<exam>/manifest.json`。

### 口径 B：身份匹配口径（20,400 / 132,392）

| 项 | 值 | 说明 |
|---|---:|---|
| exam-import NEEDS_REVIEW Unit | 152,792 | 同上 |
| 匹配到 D `full5` Unit | **20,400** | 按 `(paper, printed_number, question_numbers, normalized section)` 匹配 |
| 未匹配 | **132,392** | `nine_subject_unit_audit.json` 直接统计 |

- 对象：exam-import Unit 与 D run Unit 的题号/section 匹配关系。
- 局限：重复题号、section 文本差异（如 `一、单选题` vs 构建后的 `一、单选题#1` 或更长题干）导致匹配偏严，部分实际已处理的 Unit 被判为未匹配。
- 依据文件：`recon/nine_subject_unit_audit.json`。

## 3. 30,936 Unit 与 30,934 Question 的差异

| 实体 | 数量 | 含义 |
|---|---:|---|
| D `full5` 包内 NEEDS_REVIEW **Unit** | 30,936 | 包内可处理的 Unit |
| D persist 路径新增 **Question** | 30,934 | 实际持久化为 Question 的数量 |
| 差异 | 2 | 2 个 Unit 未形成/未持久化为 Question（失败或未满足持久化条件，逐条记录在 D 运行日志） |

**Unit 数 ≠ Question 数，二者不可互相替代。**

## 4. 对原报告结论的影响

1. 原 §7 的 121,856 保留为“口径 A（包外 Unit）”，但必须标注为减法口径，不得称为 JSON 直接统计。
2. 132,392 保留为“口径 B（身份匹配未命中）”，不得替代 121,856 或反之。
3. **最终待生产数量不再采用任一旧数字**，必须由本轮统一身份对账（内容指纹 + 来源 SHA + Paper/Unit 身份 + 题号消歧）得出。
4. 原 §1 摘要中“121,856 个 NEEDS_REVIEW unit 从未进入正式包/Admission”应理解为“按 D 包外 Unit 口径”；最终数量以对账结果为准。
5. 原 §10 输出对照表中“5. 从未进入正式管线”引用 121,856 处同样按上述口径理解。

## 5. 下一步（本任务内）

1. 建立 231,336 原始 Unit 的统一身份对账表（含 READY 78,544），以稳定身份 + 内容指纹消歧。
2. 以对账结果重新计算：
   - `ALREADY_IN_QCORE`
   - `READY_FOR_PRODUCTION`
   - `NEEDS_EXTRACTION`
   - `NEEDS_CONTENT_REVIEW`
   - `IDENTITY_AMBIGUOUS`
   - `SOURCE_UNAVAILABLE` 等主分类。
3. 在 `FINAL_REPORT.md` 中同时保留两套旧口径与本轮对账口径，明确标注各自对象、来源、算法与时间点，禁止混写。
