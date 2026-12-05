# AITUTORS-LEARNING-MATERIAL-LIBRARY-PHASE1-OWNER-CLOSURE-01

## 第一阶段终裁与 MIMO 复读记录

- Date: 2026-12-05
- Task: `AITUTORS-LEARNING-MATERIAL-LIBRARY-PHASE1-OWNER-CLOSURE-01`
- Executor: DSH（只读核对 + docs-only 记录）
- Independent review: MIMO（ACCEPTED，只读）
- Owner: ACCEPTED
- Push: **NOT AUTHORIZED**

---

## 1. 终裁结论

```text
P1 / P2 / P3 / P4.1                 ACCEPTED
PaddleOCR-VL-1.6 集成               ACCEPTED
学生真实使用验证                     ACCEPTED
九学科真实语料扩充                    ACCEPTED
MIMO 独立复核                       ACCEPTED
数据完整性与保护边界                  ACCEPTED
Git 远端固化                        原有基线已推送（f692ce213 / ed65fbf68 / 5c3f4d3）
新增语料与 R-01–R-04 修复             local-only（终裁时 ahead 7），未推送
OWNER_ACCEPTANCE                    ACCEPTED（2026-12-05）
```

第一阶段目标已完成并关闭；遗留事项归入 P5/P6，不构成第一阶段验收阻断项。

---

## 2. MIMO 复读结论（2026-12-05）

范围：R-02 报告 Git 终态复读 + 交付报告关键主张抽查。

```text
R-01/R-02/R-03/R-04 = CLOSED
真实语料扩充 Overall = ACCEPTED
完整交付报告 Overall = ACCEPTED（作为第一阶段状态汇总）
MIMO_REVIEW = ACCEPTED
OWNER_ACCEPTANCE = PENDING（复读时；随后由 Owner 终裁）
```

- R-02 §9 snapshot 行**不回改**，最终 HEAD/ahead 以 `git log` 为准（MIMO 裁定）。
- MIMO 回归（其本轮实跑，非 DSH 复跑）：material/paddle/ocr/relation/retrieval **52 passed**。
- MIMO 复核时现场：HEAD `d1173dca9` / ahead 6；终裁时 HEAD `46e6b4b8f` / ahead 7（docs 收束提交）。

---

## 3. DSH 只读核对（终裁前）

| 项 | 实测 | 结论 |
|---|---|---|
| Root HEAD / ahead | `46e6b4b8f` / `origin/main..HEAD` = 7 | local-only |
| DeepTutor | `ed65fbf68` = `fork/aitutor/deeptutor-integration`（0/0） | 已推送 |
| Preprocessing | `5c3f4d3` = `origin/main`（0/0），8 项 modified 保留 | 未动 |
| 远端 live 复核 | Root `f692ce213`、DeepTutor `ed65fbf68`、Preprocessing `5c3f4d3`（`ls-remote`，56162 代理 + openssl） | 基线成立 |
| materials / units / eligible / chunks | 25 / 6975 / 2395 / 9578（9 学科） | 一致 |
| material_ocr_run | 16 条，全 `PaddleOCR-VL` v1.6 / `aistudio_api` | 一致 |
| 旧扫描知识清单 64 units | 35 rejected + 29 unverified + 0 eligible | 一致 |
| p30/p33 | 5 units 全 rejected/unverified，`eligible=false` | 未复活 |
| QCore | 175/193/175/375/424/193/796/133/585；published 169 / 6 | DELTA 0 |
| Learning records | 10 attempts / 10 evidence / 0 error_records | 一致 |
| KFC manifest | `9cbc31c3d7a8f8ba…` | 未变 |
| V0.1-usable manifest | `56076aee5556b3dc…` | 未变 |
| MinIO | 25/25 对象 SHA-256 == DB `file_hash`（5,797,317,510 B 全量读校） | 一致 |

---

## 4. 边界与遗留

终裁保留的边界：

1. 9/9 学科覆盖 ≠ 9/9 学科具备充分可信检索能力；英语仍是明确缺口。
2. eligible 2395/6975（34.3%）含文本 PDF 原生文本与 OCR trusted 两类来源，不应简化为“OCR 可信率”。
3. 跨学科同会话来源隔离属**回答可信度**问题，优先于继续扩容。
4. p30/p33 类公式/版面边界保持隔离，不因通过率放宽门禁。
5. Chat 42 项回归本轮未单列复跑，记录为回归范围限制，不推翻 P4.1 既有验收。

归入下一阶段（不阻断第一阶段）：

- 英语可信检索覆盖；
- 跨学科会话来源隔离；
- 剩余 10 份扫描《通关宝典》；
- OCR 复杂版式识别边界。

---

## 5. Git 与推送

- 本记录为 docs-only 本地提交，承接既有 ahead 7，不重写历史、不 squash。
- 新增语料与 R-01–R-04 修复**仍未推送**；Push 须 Owner 单独授权。
- DeepTutor / Preprocessing 未因本记录产生提交。

---

## 6. 下一阶段

`AITUTORS-P5-CROSS-SUBJECT-CONTEXT-ISOLATION-AND-ENGLISH-RETRIEVAL-REMEDIATION-01`：
先修复跨学科来源隔离与英语可信检索，再评估剩余扫描资料扩充；在真实失败证据出现前不引入 Embedding / Reranker。
