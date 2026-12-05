# AITUTORS-P5-CROSS-SUBJECT-CONTEXT-ISOLATION-AND-ENGLISH-RETRIEVAL-REMEDIATION-01

## DSH 任务报告

- Task: `AITUTORS-P5-CROSS-SUBJECT-CONTEXT-ISOLATION-AND-ENGLISH-RETRIEVAL-REMEDIATION-01`
- Executor: DSH
- Date: 2026-12-05
- Baseline: Learning Material Library 第一阶段 ACCEPTED（MIMO ACCEPTED / Owner ACCEPTED，2026-12-05）
- Independent review: MIMO（PENDING）
- Owner acceptance: PENDING
- Push: **NOT AUTHORIZED / NOT PUSHED**

---

## 1. Executive Summary

```text
P0 跨学科来源隔离        FIXED（单元测试 C01–C10 PASS；真实浏览器 A/B/C/D PASS）
P1 英语检索              PARTIAL（路由缺陷已修；20 例失败集已建立；可信覆盖本身不足）
学生端真实浏览器验证      PASS（A/B/C/D + E1–E5、E6b；E6a INCONCLUSIVE）
定向回归                 74 passed（P4.1 42 + P5 新增 32），0 skipped
数据保护                 PASS（QCore DELTA 0；KFC/V0.1 哈希未变；Preprocessing 8 dirty 未动）
Git 本地固化             PASS（DeepTutor 289b95d88；Root 见 §9），未 push
```

修复内容：

1. **跨学科来源污染根因**：`infer_subject()` 在“当前问题没有学科词”时，会回退到历史消息里**任意出现**的学科词；因此“历史 → 人民代表大会制度”会把 `政治` 问题标成 `历史`，检索被 `subject=历史` 过滤，来源全部是历史材料。
2. **英语问题不进入检索**：`knowledge_query` 要求“命中知识词且能识别学科”；英语语法词（定语从句、非谓语、虚拟语气…）既不在学科词也不在领域词表，`什么是定语从句` 直接落到 `general_chat`，既不检索、也不做“无可信证据”披露。
3. 修复方式（不改门禁、不引入新检索组件）：
   - 学科推断改为**当前问题优先**：显式学科词 + 领域词按词长计分；`革命`(2) 与 `新民主主义`(5) 并存时选政治；
   - 历史回退**只允许**在“指代式追问”（这个/它/刚才/上一题…）且只读取最近一条 user 消息；
   - 指代式追问把上一条 user 问题并入**本轮检索 query**（不复制旧 sources，仍本轮重检）；
   - 英语查询补领域词（中英），使其进入 `knowledge_query`，并在无可信内容时走 NO TRUSTED EVIDENCE 披露。

未解决（见 §10）：英语可信语法内容近乎为零（635 units 仅 5 eligible，且均为封面/目录/使用说明页）；剩余 10 份扫描资料、p30/p33 边界按任务约束不在本轮。

---

## 2. Baseline（本轮实测）

| 项 | 值 |
|---|---|
| Root HEAD（开工前） | `4cd6ffad5`（ahead 8，local-only） |
| DeepTutor HEAD（开工前） | `ed65fbf68` = `fork/aitutor/deeptutor-integration`（0/0） |
| Preprocessing | `5c3f4d3` = `origin/main`（0/0），8 项 modified 保留 |
| materials / units / eligible / chunks | 25 / 6975 / 2395 / 9578 |
| 英语 | 2 materials / 635 units / **5 eligible** / 963 chunks |
| material_ocr_run | 16 条，全 `PaddleOCR-VL` v1.6 / `aistudio_api` |
| 服务 | QCore 8801 已运行；Retrieval 8810 / DeepTutor 18010 / Web 3000 本轮启动 |

---

## 3. P0 Root Cause

### 3.1 复现（修复前，直接调用 router）

```text
route("我国人民代表大会制度的基本内容是什么",
      history=[辛亥革命的历史背景和影响]) -> knowledge_query subject=历史   # 错误继承
route("新民主主义革命是什么", [])                    -> subject=历史          # 革命→历史，政治题误判
route("什么是定语从句", [])                          -> general_chat          # 英语题不进入检索
route("它和刚才那个概念有什么区别", math_history)     -> knowledge_query subject=历史  # 追问串科
```

### 3.2 根因

`DeepTutor/deeptutor/services/chat_orchestrator.py` 旧 `infer_subject()`：
显式学科词 → 领域词 → **倒序遍历全部历史消息，命中第一个学科词即返回**。
只要当前问题没有学科线索（人民代表大会制度、什么是定语从句），就会继承上一轮学科；检索层 `_filter_sql` 用 `subject = ?` 精确过滤（`Knowledge Intelligence/Retrieval/service.py:145-147`），于是本轮只拿到上一学科材料。

### 3.3 修复（文件：`deeptutor/services/chat_orchestrator.py`）

- `_infer_subject_detail()`：当前问题打分（学科词 +10；领域词按 `len(term)`）；
- 历史回退仅当 `_is_referential(text)`（这个/这道/它/上述/刚才/上一题/…），且只看最近一条 `role=user`；
- `_retrieval_query()`：指代式追问把上一条 user 问题并入检索 query（如“这个事件有什么影响 辛亥革命的历史背景和影响”），**sources 仍由本轮检索产生**，不复用旧 footer；
- `knowledge` 判定：领域词命中（`from_domain`）或指代式追问解析出学科，即视为知识请求；
- 领域词补：政治（人民代表大会/新民主主义/中国特色社会主义/…）、英语（定语从句/非谓语/虚拟语气/时态/从句/grammar/tense/relative clause/…）。

### 3.4 隔离规则

1. 当前轮问题决定学科与检索范围；历史只帮助解析指代。
2. 学科切换（历史→政治、数学→物理、英语→生物）不继承旧学科、不复用旧 sources。
3. 本轮无可信来源时：不显示旧 footer，改为 `> AI 生成内容，非教材原文。` 披露。
4. 连续追问：继承必要语义（把上一问并入 query），但证据仍为本轮重检结果。

---

## 4. P1 English Retrieval

### 4.1 资料盘点（DB + FTS 实测）

| 资料 | 类型 | 页 | units | eligible | chunks | OCR |
|---|---|---|---|---|---|---|
| 高中英语通关宝典 语法知识随身记 | reference | 33 | 194 | 1 | 220 | PaddleOCR-VL / aistudio_api |
| 2025版 高中知识清单 英语 | knowledge_notes | 415（仅导入 1–100） | 441 | 4 | 743 | PaddleOCR-VL / aistudio_api |

- 5 个 eligible unit 全部是封面/目录/使用说明页（p1/p2/p4/p9/p53），**无实质性语法讲解**；
- FTS 覆盖完整：635 个英语 unit 全部在索引中，5 个 eligible 全部在索引中（无索引缺失）；
- 知识清单只导入了 PDF 1–100 页，阅读/完形章节（p226/p247）不在库内。

### 4.2 20 例失败集（`p5_english_retrieval_eval.json`）

```text
cases=20  A(有可信目标)=1  B(仅不可信OCR)=17  C(库内无内容)=2
有命中=1   不可信泄漏=0   非英语泄漏=0
```

- A 例“语法知识点总结”唯一命中为封面页（p1），不构成实质讲解；
- B 例（定语从句/非谓语/虚拟语气/时态/从句…）库内有 OCR 文本，但全部 `ocr_unverified`/`ocr_rejected`，检索按门禁返回 0——**这是正确行为**，不得为了命中率放行；
- C 例（英语写作模板/单词记忆）库内无对应内容。

### 4.3 根因结论

英语“未命中”的主因是**可信覆盖不足**（不是索引缺失、不是分词错误）：
5/635 eligible 且全为封面页。次要原因是**路由缺陷**（英语问题不进检索、也不披露），本轮已修。

---

## 5. Automated Tests

```text
pytest tests/test_p41_chat_orchestrator.py
       tests/test_p5_cross_subject_isolation.py
       tests/test_p5_english_routing.py
=> 74 passed, 0 skipped
```

- P4.1 既有 42 例全通过（无回归）；
- C01–C10：历史追问继承、历史→政治、历史→数学、数学→物理、英语→生物、无来源不继承、旧来源不复用、连续追问、刷新恢复、流式 footer 一致性；
- 20 例英语路由 + 1 例“我喜欢英语”不被强制检索。

---

## 6. Browser E2E（真实学生端 `http://127.0.0.1:3000/student/chat`）

环境：隔离 headless Edge（CDP 9333），每个场景新开页面（新会话）；逐轮只统计本轮新增消息块。

### 6.1 跨学科与无匹配场景

| 场景 | 轮次 | 问题 | 耗时 | 本轮 footer | AI 披露 | 结论 |
|---|---|---|---|---|---|---|
| A1 | 历史 | 辛亥革命的历史背景和影响 | 24.1s | 历史知识清单 p97 + 历史通关宝典 p24/45/23 | 否 | PASS |
| A2 | 历史追问 | 这个事件有什么影响 | 18.2s | 历史知识清单 p97/92 + 历史通关宝典 | 否 | PASS |
| A3 | 政治切换 | 我国人民代表大会制度的基本内容是什么 | 48.4s | 政治知识清单 p31/84/54（无历史残留） | 否 | PASS |
| B1 | 数学 | 三角函数诱导公式 | 46.1s | 高中数学 58 讲 p124/5/120… | 否 | PASS |
| B2 | 物理切换 | 带电粒子在磁场中运动 | 42.6s | 5·3A 物理 磁场 p12…（无数学残留） | 否 | PASS |
| C1 | 英语 | 什么是定语从句 | 24.7s | 无 | 是 | PASS（诚实披露） |
| C2 | 生物切换 | 伴性遗传 | 40.1s | 5·3B 生物 专题10 p1/2/8…（无英语残留） | 否 | PASS |
| D1 | 有来源 | 辛亥革命的历史背景和影响 | 72.9s | 历史知识清单/通关宝典 | 否 | PASS |
| D2 | 无匹配 | 英语写作模板 | 23.8s | 无 | 是 | PASS（不继承旧来源） |

### 6.2 英语场景 E1–E6

| 编号 | 问题 | 耗时 | footer | AI 披露 | 结论 |
|---|---|---|---|---|---|
| E1 | 什么是定语从句 | 24.7s | 无 | 是 | PASS |
| E2 | 非谓语动词有哪些形式 | 18.7s | 无 | 是 | PASS |
| E3 | 现在完成时和一般过去时有什么区别 | 21.7s | 无 | 是 | PASS |
| E4 | 虚拟语气在高中英语中如何使用 | 21.7s | 无 | 是 | PASS |
| E5 | restrictive vs non-restrictive relative clauses | 21.7s | 英语语法随身记 p4（唯一 eligible 单元） | 是（正文含 AI 字样） | PASS（可信但弱相关） |
| E6a | 语法知识点总结 | 122.9s | 无 | 否 | INCONCLUSIVE |
| E6b | 它和刚才那个概念有什么区别 | 40.4s | 无 | 是 | PASS（追问无来源时披露） |

E5 说明：命中仅有的 5 个英语 eligible 单元之一（p4 名词页），不是“相对从句”讲解；`ai_label=true` 因模型正文含 “AI Generated” 字样，属展示层歧义，记录不改判。

E6a 说明：模型在 workspace 工具路径停留 122.9s，未出现系统 footer/AI 披露；按“未验证不写 PASS”记 INCONCLUSIVE，待补跑。

### 6.3 环境与边界

- 首轮 15:40 前后模型服务 `无法连接模型服务商`（DeepSeek TLS 重置），16:20 恢复后完成 B–E 重跑；
- 未清空历史、未删除消息制造 PASS；测试会话按预期保留；
- 未触碰用户主浏览器配置，隔离 profile 位于 `DeepTutor/runs/_p5_edge2`。


---

## 7. Regression

- 新增：`tests/test_p5_cross_subject_isolation.py`（10）、`tests/test_p5_english_routing.py`（22）；
- 定向：P4.1 router/orchestrator 42 例；
- skipped：0；环境限制：pytest 临时目录 ACL 需完全权限运行（已知 Windows 沙箱问题）；
- 已知失败：无新增；P4.1 历史 42 项全通过。

---

## 8. Data Protection

```text
QCore production   175/193/175/375/424/193/796/133/585   DELTA 0
Published          169 / 6                               未变
Learning records   10 attempts / 10 evidence / 0 errors  未清理
KFC manifest       9cbc31c3d7a8f8ba…                     未变
V0.1-usable        56076aee5556b3dc…                     未变
Preprocessing      5c3f4d3 + 8 tracked modified          未动
MinIO / 原始 PDF    本轮未写入、未覆盖
OCR 工件 / p30/p33  未改；旧扫描 64 units 状态未动
```

说明：本轮只新增派生索引读取、测试与会话记录，未写 QCore、KFC、V0.1、MinIO 或 OCR 源工件。

---

## 9. Git

```text
DeepTutor  289b95d88  fix(chat): isolate current-turn subject/sources and route English grammar queries
Root       869a1919d  feat(p5): isolate cross-subject sources and fix English grammar routing
           （本行 docs-only 更正提交随后，记录上述两个 SHA）
Push       NOT PUSHED（本地提交，等待 Owner 单独授权）
```

未重写、未 squash、未 reset 既有 ahead 提交；未提交 Preprocessing 8 dirty；未提交 DeepTutor 的既有保护性 dirty（`web/next-env.d.ts`、lock 文件、runs/ 等）。

---

## 10. OPEN

1. **英语可信语法覆盖**：635 units 仅 5 eligible 且均为封面页；不得放宽门禁，需后续补 OCR/结构化或导入新资料。
2. **英语知识清单只导入 1–100 页**（415 页），阅读/完形章节不在库内。
3. **E6a（语法知识点总结）INCONCLUSIVE**：122.9s 工具路径停留、未捕获 footer/AI 披露，待补跑。
4. **模型服务不稳定**：DeepSeek 在 15:40 前后出现 TLS 重置，16:20 恢复；重跑期间需按提供商状态分批执行。
5. **政治学科“人民代表大会制度”**：A3 已命中政治来源；但政治 eligible 内容对本知识点的覆盖仍需抽查。
6. 剩余 10 份扫描资料、p30/p33 边界：按任务约束不在本轮。

均不阻断 P0 修复的代码与浏览器结论；仅 E6a 待补跑。

---

## 11. Final Verdict

```text
P0 跨学科来源隔离        PASS（C01–C10 + A/B/C/D 真实浏览器）
P1 英语可信检索          PARTIAL（路由已修；覆盖不足为数据事实；E1–E5 诚实披露）
学生端真实验证            PASS（A/B/C/D + E1–E5、E6b；E6a INCONCLUSIVE）
数据保护                 PASS
Git 本地固化             PASS（未 push）
MIMO 复核                PENDING
DSH 总体结论             CONDITIONAL（E6a 待补跑；英语可信覆盖为数据缺口）
```
