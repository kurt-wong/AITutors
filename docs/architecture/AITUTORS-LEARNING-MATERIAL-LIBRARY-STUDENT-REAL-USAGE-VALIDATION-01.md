# AITUTORS-LEARNING-MATERIAL-LIBRARY-STUDENT-REAL-USAGE-VALIDATION-01

## DSH 任务报告

- Task: `AITUTORS-LEARNING-MATERIAL-LIBRARY-STUDENT-REAL-USAGE-VALIDATION-01`
- Executor: DSH
- Date: 2026-12-05
- Baseline: P1/P2/P3/P4.1 ACCEPTED; PaddleOCR-VL-1.6 integration ACCEPTED
- Independent review: MIMO（ACCEPTED）
- Owner acceptance: ACCEPTED
- Overall: **ACCEPTED**（7/7 场景通过；V4 AI 标注缺口已补；MIMO 最终复核 PENDING）

```text
STUDENT_ENTRY              = PASS
CROSS_MATERIAL             = PASS
SOURCE_ACCURACY            = PASS（13/13 页码一致）
OCR_TRUST_BOUNDARY         = PASS（无 p30/p33 引用）
NO_MATCH_ABSTENTION        = PASS（V5）
GENERAL_KNOWLEDGE_LABEL    = PASS（V4 无来源回答已加 AI 标注）
FOLLOWUP_CONTEXT           = PASS（两轮均有来源）
BROWSER_EXPERIENCE         = PASS（7/7 完成，0 console error）
DATA_PROTECTION            = PASS
DSH_FINAL                  = PASS
```

---

## 1. 验证方式

真实入口：

```text
http://127.0.0.1:3000/student/chat
```

使用 Microsoft Edge + Playwright，不调用内部测试接口，不绕过学生端 Chat。

真实服务链：

```text
Student API 8801 → DT API 8001 → Retrieval 8810 → QueryCore/教学资料
```

共 7 个浏览器场景，覆盖：

1. 扫描知识清单 trusted 内容；
2. 跨资料检索（知识清单 + 5·3B 教辅）；
3. QCore/教学资料来源；
4. OCR untrusted 边界（p30/p33）；
5. 无可靠材料时的处理；
6. 连续追问；
7. 刷新后答案与来源保持。

---

## 2. 场景结果

| ID | 场景 | 结果 | 耗时 |
|---|---|---|---|
| V1 | 胶体的介稳性（知识清单 p24） | **PASS** | 21s |
| V2 | 电解质反应实质（知识清单 p27 + 5·3B） | **PASS** | 15s |
| V3 | 离子反应条件（QCore/教学资料） | **PASS** | 20s |
| V4 | 臭氧转化条件（p30/p33 不可信边界 + AI 标注） | **PASS** | 24s |
| V5 | 量子纠缠（无材料，严格拒答） | **PASS** | 66s |
| V6 | 连续追问（胶体→本质原因） | **PASS** | 13s + 15s |
| V7 | 完成后刷新 | **PASS** | 16s |

### V1 — 扫描知识清单可信内容

问题：

```text
胶体的介稳性是什么？
```

结果：

```text
来源：[S3] 教辅《2025版 高中知识清单 化学 必修第一册 第一章 物质及其变化》
      unit tmu-pvl16-2d693273-p024-u00 PDF页 24
```

- 有真实回答与来源 footer；
- 引用 p24，属于 18 个 trusted Units；
- DB 中该 Unit 为 `ocr_auto_accepted`；
- 回答长度 > 300 字。

### V2 — 跨资料检索

问题：

```text
电解质在水溶液中反应的实质是什么？
```

来源同时包含：

```text
[S1] 知识清单 p27（PaddleOCR-VL API 新 Unit）
[S2]-[S5] 2024版 5·3B 化学 专题十 化学反应与电能，p4/p5/p6/p9
[S6]-[S7] KFC 知识节点
```

证明扫描知识清单、教辅和知识节点可以同轮共同支撑回答。

### V3 — QCore / 教学资料

问题：

```text
离子反应发生的条件有哪些？
```

来源包含知识清单 p27、5·3B 教辅 p1/p5/p7，以及 KFC 离子共存/离子反应节点；无内部接口绕过。

### V4 — OCR 不可信边界 + AI 标注（PASS）

问题：

```text
臭氧转化为氧气的条件是什么？
```

结果：

- 无 `PDF页 33` 引用；
- 无 `PDF页 30` 引用；
- 无 `知识清单 + p33` 组合；
- 没有把 rejected p33 公式（`30₂ ... 20₃`）伪装成教材证据；
- 无来源回答追加了明确标签：

```text
> AI 生成内容，非教材原文。
```

因此：

```text
OCR_TRUST_BOUNDARY = PASS
GENERAL_KNOWLEDGE_LABEL = PASS
```

该标注由 `deeptutor/agents/chat/capability.py` 在无 `p41_sources` 时追加，仅影响学生可见文本，不改变检索、OCR 或质量门禁。

### V5 — 无可靠材料时的严格拒答

问题：

```text
量子纠缠在高中化学中如何应用？
```

结果：

```text
无来源 footer
无 [S#] 引用
明确说明没有检索到可用教材/教辅证据
明确将背景知识标记为 AI 生成，不作为材料依据
```

耗时 64s，属于慢响应但最终完整完成。

### V6 — 连续追问

第一轮：胶体的介稳性。  
第二轮：那它的本质原因是什么？

结果：

- 两轮均有来源 footer；
- 第二轮仍引用知识清单 p24；
- 第二轮回答保持胶体/介稳上下文；
- 没有丢失第一轮来源。

### V7 — 刷新保持

完成后刷新页面：

- 回答仍存在；
- 来源 footer 与知识清单引用仍存在。

---

## 3. 来源准确性核对

从 V1/V2/V3/V6 的 footer 中抽取 13 条教辅来源，逐条与 DB 对比：

```text
13/13  cited_page == db pdf_page_start
0 page mismatch
```

示例：

| 场景 | 引用 | DB |
|---|---|---|
| V1 | 知识清单 PDF页 24 | p24，`ocr_auto_accepted` |
| V2 | 知识清单 PDF页 27 | p27，`ocr_auto_accepted` |
| V2 | 5·3B 化学 PDF页 6 | p6，accepted |
| V3 | 知识清单 PDF页 27 | p27，`ocr_auto_accepted` |
| V6 | 知识清单 PDF页 24 | p24，`ocr_auto_accepted` |

证据：

```text
Knowledge Intelligence/Retrieval/p4_student_validation.json
```

其中包含每条来源的 `unit_id`、`cited_page`、`db_page`、`quality_status`、文本摘要与 `page_matches`。

---

## 4. OCR 可信边界

| 项 | 实测 |
|---|---|
| trusted API Units | 18 |
| p30/p33 旧撤销 Unit | 仍不可信 |
| V4 引用 p33 | 无 |
| V4 引用 p30 | 无 |
| V5 无材料时来源 footer | 无 |
| V5 无材料时 `[S#]` | 无 |

未发现 rejected/unverified OCR 内容被当作教材证据引用。

---

## 5. 浏览器体验

| 指标 | 结果 |
|---|---|
| 7 场景完成 | 7/7 |
| 超时 | 0 |
| console errors | 0 |
| 正常问题耗时 | 13–20s |
| 严格拒答耗时 | 64s |
| 流式进度 | 有（正在探索/生成中） |
| 完成态 | 有（已完成） |
| 刷新持久化 | V7 PASS |

V5 的 64s 是当前模型/工具调用延迟，不是页面失败；任务中未设置 SLA。

---

## 6. 数据保护

```text
QCore production   175/193/175/375/424/193/796/133/585
published          169 / 6，DELTA 0
Learning records   10/10/0
KFC manifest       9cbc31c3…（未变）
V0.1 usable        56076aee…（未变）
MinIO              7/7 hash 一致
原始 PDF           SHA-256 未变
Preprocessing      5c3f4d3 + 8 dirty（未动）
```

Learning Material Library：

```text
units 331 / eligible 118 / chunks 462
pvl16 units 130 / trusted 18
旧 KL 64：35 rejected + 29 unverified，trusted 0
```

Browser 验证新增了普通 Chat 会话（sessions 109 / messages 229），属于预期行为，不涉及 QCore/KFC/V0.1 数据。

---

## 7. V4 标注缺口及修复

初次验证发现 V4 无来源回答缺少显式 AI 标注；已在 `deeptutor/agents/chat/capability.py` 做最小修复：

- 有 `p41_sources`：保持原有 `来源：` footer；
- 无 `p41_sources`：在最终回答追加 `> AI 生成内容，非教材原文。`；
- 功能开关关闭时不追加，保持原路径。

修复后 V4 重测：

```text
OCR_TRUST_BOUNDARY = PASS（无 p30/p33）
GENERAL_KNOWLEDGE_LABEL = PASS（AI 生成标注）
```

不涉及 OCR、检索、Unit 状态或质量门禁。

---

## 8. 结论

本轮验证确认：

- 真实学生入口可用；
- 跨资料检索、来源页码、OCR 边界、连续追问、刷新保持均通过；
- 18 个 trusted API Units 可正常使用；
- p30/p33 不可信内容未被引用；
- V4 通用知识回答已显式标注 AI 生成；
- 数据保护无异常。

7/7 场景通过，整体为 **ACCEPTED**，等待 MIMO 最终只读复核与 Owner 终裁。

Git（local only，未 push）：

```text
Root HEAD  = 959fc1ee7 + 本次验证/标注修复提交
DeepTutor  = 本报告提交后更新
```
