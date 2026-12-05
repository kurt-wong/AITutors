# AITUTORS-P5-CROSS-SUBJECT-CONTEXT-ISOLATION-AND-ENGLISH-RETRIEVAL-REMEDIATION-01

## DSH 任务报告

- Task: `AITUTORS-P5-CROSS-SUBJECT-CONTEXT-ISOLATION-AND-ENGLISH-RETRIEVAL-REMEDIATION-01`
- Executor: DSH
- Date: 2026-12-05
- Baseline: Learning Material Library 第一阶段 ACCEPTED（MIMO ACCEPTED / Owner ACCEPTED，2026-12-05）
- Independent review: MIMO（PENDING）
- Owner acceptance: PENDING
- Subject priority: 三层基线（Owner 2026-12-05，见 §2.4）
- Push: **NOT AUTHORIZED / NOT PUSHED**

---

## 1. Executive Summary

```text
P0 跨学科来源隔离        ACCEPTED（C01–C10 + 真实浏览器 A/B/C/D）
P1 英语基础路由          ACCEPTED（路由/隔离/AI 披露；覆盖不足为 KNOWN_LIMITATION）
政治 A3 来源真实性       OPEN（学科正确，但资料正文不支持该回答，见 §3.5）
学生端真实浏览器验证      PASS（A/B/C/D + E1–E5、E6b；E6a OUT_OF_SCOPE）
定向回归                 74 passed（P4.1 42 + P5 新增 32），0 skipped
数据保护                 PASS（QCore DELTA 0；KFC/V0.1 哈希未变；Preprocessing 8 dirty 未动）
Git 本地固化             PASS（Root d7601331e / DeepTutor 289b95d88），未 push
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

### 2.4 学科建设优先级基线（Owner 2026-12-05）

后续所有知识体系与 Learning Material Library 建设按三层执行：

| 层级 | 学科 | 目标 |
|---|---|---|
| 深度建设（主要投入） | 语文、数学、物理、化学、生物 | 支撑持续学习、深入理解与较高难度问题解决 |
| 学业水平达标（适度投入） | 政治、历史、地理 | 同步至高一结束，满足合格性考试基本要求；不追求等级考深度 |
| 基础维护（最低专项投入） | 英语 | 保留基础问答/路由/披露；不再专项扩充语料 |

共用基础设施（跨学科隔离、来源追踪、OCR 可信门禁、统一检索、AI 内容披露）不因学科分层而降级。
完整记录见 `AITUTORS-SUBJECT-DEVELOPMENT-PRIORITY-BASELINE-01.md`。

本轮据此调整英语验收口径：英语可信覆盖不足记为 `KNOWN_LIMITATION / NO_FURTHER_DEVELOPMENT`，
不再作为 P5 待开发任务。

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

### 3.5 政治 A3 来源真实性抽查（2026-12-05，只读）

A3 浏览器 footer 指向《2025版 高中知识清单 政治》p31/p84/p54。逐条读取 Unit 正文：

| Unit | PDF 页 | 含“人民代表大会” | 实际主题 |
|---|---|---|---|
| tmu-0cfa60b1-p031-u00 | 31 | 否 | 毛泽东思想 / 社会主义制度确立 |
| tmu-0cfa60b1-p084-u00 | 84 | 否 | 历史和人民的选择 / 社会主义制度 |
| tmu-0cfa60b1-p054-u05 | 54 | 否 | 公有制经济 / 习近平思想 |

全库统计：政治 eligible units 共 135 个，含“人民代表大会”0 个、“人民代表”0 个、“根本政治制度”0 个、“国家权力机关”0 个。

检索诊断（`p5_a3_retrieval.json`）：同一问题以 `subject=政治` 返回 10 条，score 0.32–0.39，全部是“人民/制度/大会”泛匹配，**无一含“人民代表大会”**。

结论：**学科判断正确、无跨学科残留**；但 footer 来源并不真正支持“人民代表大会制度”回答，属**证据相关性缺陷**（宽泛 FTS 命中 + subject 过滤被当作有效证据），而非跨学科污染。

处置：不改可信门禁、不补政治资料（按 §2.4 三科边界）；记为 OPEN，建议后续在检索层增加“命中词覆盖/相关度下限”并做全学科回归，不在本轮实施。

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

复跑（2026-12-05 16:57，代码版本 DeepTutor `289b95d88`，工作区无测试改动）：
`74 passed in 0.85s`；测试文件已随 `289b95d88` 提交（`tests/test_p5_cross_subject_isolation.py` 200 行、`tests/test_p5_english_routing.py` 63 行）。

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
| E5 | restrictive vs non-restrictive relative clauses | 21.7s | 英语语法随身记 p4（唯一 eligible 单元） | 是（正文含 AI 字样） | `WEAKLY_RELEVANT / NOT_VALID_TEACHING_EVIDENCE` |
| E6a | 语法知识点总结 | 122.9s | 无 | 否 | `OUT_OF_SCOPE / NOT_REQUIRED_FOR_P5_CLOSURE` |
| E6b | 它和刚才那个概念有什么区别 | 40.4s | 无 | 是 | PASS（追问无来源时披露） |

E5 说明：命中仅有的 5 个英语 eligible 单元之一（p4 名词页），不是“相对从句”讲解；`ai_label=true` 因模型正文含 “AI Generated” 字样。按 Owner 裁决，E5 保留原始记录但**不计入有效英语教学证据**，不作为覆盖成功案例。

E6a 说明：模型在 workspace 工具路径停留 122.9s，未出现系统 footer/AI 披露。按 Owner 裁决保留 INCONCLUSIVE 原始记录，标记为 `OUT_OF_SCOPE / NOT_REQUIRED_FOR_P5_CLOSURE`，不改写为 PASS 或 FAIL。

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
Library            25 materials / 6975 units / 2395 eligible / 9578 chunks  未变
旧扫描 64 units    64 行保持；p30/p33 eligible = 0        撤销状态未变
MinIO              25/25 对象 SHA-256 == DB file_hash     未覆盖
Preprocessing      5c3f4d3 + 8 tracked modified          未动
```

本轮只读：未新增 Material/Unit/Chunk，未重跑 OCR，未修改 p30/p33 与旧扫描 64 units 状态，未改 accepted/unverified/rejected 门禁，未写 MinIO。

---

## 9. Git

```text
Root       d7601331e  docs(p5): complete browser rerun B/C/D and English E1-E6
           branch main；origin/main..HEAD = 0 / 11；工作区仅子模块脏标记 + 6 个既有未跟踪 PBA 文档
           gitlink: DeepTutor 289b95d88 / Preprocessing 5c3f4d3
DeepTutor  289b95d88  fix(chat): isolate current-turn subject/sources and route English grammar queries
           branch aitutor/deeptutor-integration；fork..HEAD = 0 / 1
Preproc.   5c3f4d3    branch main；origin/main..HEAD = 0 / 0；8 项 tracked modified 保持
Push       NOT PUSHED（等待 Owner 单独授权）
```

本最终收尾提交（学科优先级基线 + A3 证据 + 本报告更新）为 docs-only，紧随上述提交，未 push；最终 HEAD 以 `git log` 为准。本轮未新增代码提交；仅核对，未 push、未 reset/clean/stash。

---

## 10. OPEN

1. **政治 A3 证据相关性（OPEN）**：学科正确、无跨学科残留，但政治库无“人民代表大会制度”内容，检索以 0.32–0.39 分泛匹配并把不相关页面作为来源；建议后续加“命中词覆盖/相关度下限”并全学科回归，本轮不改门禁、不补政治资料。
2. **英语可信覆盖（KNOWN_LIMITATION / NO_FURTHER_DEVELOPMENT）**：635 units / 5 eligible，均为封面/目录/使用说明页；按 §2.4 停止英语专项扩充，保留现有能力与 20 例失败集基线。
3. **英语知识清单仅导入 1–100 页**（共 415 页）：记录，不扩。
4. **模型服务不稳定**：DeepSeek TLS 在 15:40 前后中断、16:20 恢复；属环境因素，已在证据中记录。
5. 剩余 10 份扫描资料、p30/p33 边界、政治/历史/地理深度建设：按 §2.4 不在本轮，也不作为 P5 阻断项。

---

## 11. Final Verdict

```text
P0 跨学科来源隔离        ACCEPTED（C01–C10 + A/B/C/D 真实浏览器）
P1 英语基础路由          ACCEPTED（路由/隔离/AI 披露）
英语可信覆盖             KNOWN_LIMITATION / NO_FURTHER_DEVELOPMENT
E5                       WEAKLY_RELEVANT / NOT_VALID_TEACHING_EVIDENCE
E6a                      OUT_OF_SCOPE / NOT_REQUIRED_FOR_P5_CLOSURE
政治 A3 来源相关性       OPEN（非跨学科污染；资料本身不含该知识点）
数据保护                 PASS（QCORE DELTA = 0）
Git                      PASS（Root d7601331e / DeepTutor 289b95d88；NOT PUSHED）
MIMO 复核                PENDING
P5 FINAL                 CONDITIONAL_ACCEPT（唯一残留：A3 证据相关性）
```

说明：P0/P1 的软件能力结论已由代码、74 项测试与真实浏览器相互印证；A3 的残留是“检索把弱相关政治页面当作来源”的证据相关性问题，不影响跨学科隔离与英语基础路由的通过，但按“不得混淆状态”的原则不并入 PASS。
