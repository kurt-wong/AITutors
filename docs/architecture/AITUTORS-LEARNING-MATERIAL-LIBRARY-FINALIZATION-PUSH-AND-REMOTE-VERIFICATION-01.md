# AITUTORS-LEARNING-MATERIAL-LIBRARY-FINALIZATION-PUSH-AND-REMOTE-VERIFICATION-01

## DSH 任务报告

- Task: `AITUTORS-LEARNING-MATERIAL-LIBRARY-FINALIZATION-PUSH-AND-REMOTE-VERIFICATION-01`
- Executor: DSH
- Date: 2026-12-05
- Baseline: P1/P2/P3/P4.1 ACCEPTED；PaddleOCR-VL-1.6 ACCEPTED；学生真实使用验证 ACCEPTED
- Independent review: MIMO（PENDING）
- Owner acceptance: PENDING
- Overall: **ACCEPTED**（本地提交、远端推送、Gitlink、推送后回归均通过；MIMO 待复核）

```text
LOCAL_COMMIT          = ACCEPTED
DEEPTUTOR_PUSH        = ACCEPTED
ROOT_PUSH             = ACCEPTED
REMOTE_VERIFICATION   = ACCEPTED
GITLINK_VERIFICATION  = ACCEPTED
POST_PUSH_REGRESSION  = ACCEPTED
DATA_PROTECTION       = ACCEPTED
MIMO_REVIEW           = PENDING
```

---

## 1. 执行摘要

Learning Material Library 已验收成果完成本地提交和远端固化：

- Root `main` 已推送至 `kurt-wong/AITutors`；
- DeepTutor `aitutor/deeptutor-integration` 已推送至 `kurt-wong/DeepTutor`；
- Root Gitlink 指向 DeepTutor 远端同一 commit；
- Preprocessing 的 8 项既有修改保持原样，未提交、未推送、未清理；
- 推送后重新从远端核对 HEAD，并执行回归与浏览器冒烟。

本任务没有新增 OCR 引擎、没有重跑 PaddleOCR、没有改变 130 Units / 176 Chunks / 18 trusted、没有修改 p30/p33 信任状态。

---

## 2. 仓库最终状态

| 仓库 | 原 HEAD | 最终 HEAD | 远端 HEAD | ahead/behind | Push |
|---|---|---|---|---|---|
| Root | `38cc8a7` | `d13781a` | `d13781a` | 0 / 0 | SUCCESS |
| DeepTutor | `ed65fbf` | `ed65fbf` | `ed65fbf` | 0 / 0 | SUCCESS |
| Preprocessing | `5c3f4d3` | `5c3f4d3` | `5c3f4d3` | 0 / 0 | 未推送 |

Root 远端：

```text
https://github.com/kurt-wong/AITutors.git  refs/heads/main = d13781a643db40b13233d05a9519fdeed8a14c95
```

DeepTutor 远端：

```text
fork = https://github.com/kurt-wong/DeepTutor.git
refs/heads/aitutor/deeptutor-integration = ed65fbf68348690395a2863858201b958b0a65a3
```

Root Gitlink：

```text
160000 commit ed65fbf68348690395a2863858201b958b0a65a3 DeepTutor
160000 commit 5c3f4d388b01b38b9a06eafef7ae4cde1dd925f0 Preprocessing
```

三者一致：

```text
Root gitlink
  == DeepTutor local HEAD
  == DeepTutor remote HEAD
  == ed65fbf68348690395a2863858201b958b0a65a3
```

---

## 3. 推送路径

当前环境默认 Git 代理 `127.0.0.1:58182` 不可用：

```text
Failed to connect to github.com port 443 via 127.0.0.1
```

改用 Owner 指定的 `127.0.0.1:56162` 代理后成功：

```text
git -c http.proxy=http://127.0.0.1:56162 \
    -c https.proxy=http://127.0.0.1:56162 \
    push fork HEAD:aitutor/deeptutor-integration
```

```text
d864ff8bf..ed65fbf68  HEAD -> aitutor/deeptutor-integration
```

```text
git -c http.proxy=http://127.0.0.1:56162 \
    -c https.proxy=http://127.0.0.1:56162 \
    push origin main
```

```text
fbf18c86e..d13781a64  main -> main
```

未使用 force push，未重写历史，未删除分支。

---

## 4. 提交记录

### Root（关键提交）

| SHA | Message | 内容 |
|---|---|---|
| `d13781a` | docs: finalize accepted Learning Material Library milestones | 最终状态与数据快照 |
| `38cc8a7` | docs: finalize student validation with AI-generated label | 学生验证与 AI 标注修复 |
| `b180076` | docs: record student real-usage validation and source audit | 7 场景与来源审计 |
| `959fc1e` | fix(paddle): make OCR artifact hash verifiable and finalize provenance | R-01/R-02 |
| `1d1f2b8` | fix(paddle): correct API run page count, unit count and provenance | D-01/D-02 |
| `9b53638` | chore: ignore root-level temporary artifacts | 根目录卫生 |
| `3f9845e` | docs(agents): enforce root directory hygiene and archive cleanup | 根目录规则 |
| `cd925c6` | docs(paddle): reissue corrected AIStudio API task report | API 修订报告 |
| `8d4f43a` | fix(paddle): use existing AIStudio OCR API and roll back local deployment | API 路径纠正 |
| `32f96db` | feat(paddle): versioned trusted OCR integration and final report | 版本化接入 |
| `6010837` | feat(paddle): add fail-closed PaddleOCR-VL pipeline and benchmark | 管道与基准 |
| `75567c7` | docs(p3): revoke OCR trust, add H strict and P3-20 diagnosis | P3 收尾 |
| `d9dbcd6` | docs(p3): recheck C/H answers and prepare OCR review package | C/H 重测 |
| `4cf0934` | docs(p3): record chat timeout notice and final evidence | Chat 收尾 |
| `2281283` | docs(p3): record trusted OCR, cross-page retrieval and chat robustness | P3 报告 |
| `b56da12` | feat(p3): graded OCR, cross-page relations and retrieval evaluation | P3 实现 |
| `b93b832` | docs(p2): record owner acceptance and close task | P2 验收 |
| `e682512` | docs(p2): record representative corpus expansion and quality results | P2 报告 |
| `0452617` | feat(p2): expand learning material library with real multi-type corpus | P2 语料 |
| `806b3ea` | docs(p1): record owner acceptance and close task | P1 验收 |

### DeepTutor

| SHA | Message | 内容 |
|---|---|---|
| `ed65fbf` | feat(chat): label AI-generated answers without material evidence | V4 AI 标注 |
| `b474be4` | feat(chat): abstain when a material question has no trusted evidence | H 严格拒答 |
| `251d209` | feat(chat): show slow and timeout wait status | 慢响应/超时提示 |

---

## 5. Preprocessing 保护结果

```text
HEAD = 5c3f4d388b01b38b9a06eafef7ae4cde1dd925f0
modified tracked files = 8
push = none
```

8 项 modified：

```text
bugs.md
data/ocr_page_usage.json
log.md
logs/ocr_batch_log.txt
ocr_service/batch_convert_pdf.py
prd.md
scripts/pac_ocr_runner.py
scripts/reslice_pipeline.py
```

未提交、未 reset、未 stash、未 clean、未 push；Root Gitlink 仍指向 `5c3f4d3`。

---

## 6. 推送后回归

### 6.1 Learning Material Library

```text
material ingest / OCR transport / artifact hash /
OCR trust revocation / relation / retrieval
45 passed
```

### 6.2 DeepTutor

```text
ChatCapability / ChatOrchestrator / AI label / footer / flag fallback
42 passed
```

### 6.3 浏览器冒烟

真实入口：`http://127.0.0.1:3000/student/chat`

| 场景 | 结果 | 耗时 |
|---|---|---|
| V1 知识清单 p24 有来源 | PASS | 13s |
| V4 无来源回答 AI 标注 + 无 p30/p33 | PASS | 21s |
| V6 连续追问保留来源 | PASS | 16s + 19s |

未仅凭单元测试宣称学生端正常。

---

## 7. 数据保护

```text
QCore production   175 / 193 / 175 / 375 / 424 / 193 / 796 / 133 / 585
Published          169 / 6，DELTA 0
Learning records   10 / 10 / 0
KFC manifest       9cbc31c3d7a8f8ba（未变）
V0.1 usable        56076aee5556b3dc（未变）
MinIO              7/7 hash 一致
原始 PDF           SHA-256 未变
Preprocessing      5c3f4d3 + 恰 8 modified
```

Learning Material Library：

```text
331 units / 118 eligible / 462 chunks
pvl16 130 units / 18 trusted
旧扫描知识清单 64：35 rejected + 29 unverified + 0 trusted
```

Chat 会话数量变化：

```text
sessions 116 / messages 245
```

该变化来自本轮真实浏览器验证，属于预期行为；已保留真实记录，未删除会话、未改数据迎合旧数字。

---

## 8. 最终状态

```text
LOCAL_COMMIT          = ACCEPTED
DEEPTUTOR_PUSH        = ACCEPTED
ROOT_PUSH             = ACCEPTED
REMOTE_VERIFICATION   = ACCEPTED
GITLINK_VERIFICATION  = ACCEPTED
POST_PUSH_REGRESSION  = ACCEPTED
DATA_PROTECTION       = ACCEPTED
MIMO_REVIEW           = PENDING
OVERALL               = ACCEPTED（待 MIMO 复核）
```

---

## 9. 下一阶段建议

不建议立即启动新的 OCR/Embedding/RAG 技术优化。

建议下一任务：

```text
AITUTORS-LEARNING-MATERIAL-LIBRARY-REAL-CORPUS-EXPANSION-AND-COVERAGE-01
```

方向：

1. 扩大真实教学资料覆盖，优先补充薄弱学科；
2. 扩充知识总结、例题解答、讲解册、参考资料、思维导图；
3. 扫描资料继续走 PaddleOCR-VL-1.6 AIStudio API；
4. 保持 fail-closed 质量门禁；
5. 用真实学生问题检验覆盖与检索命中；
6. 保留未命中、来源错误和负向案例；
7. 不重建 KFC、不覆盖正式课程知识体系；
8. 不自动把教辅内容升级为 QCore 正式题目；
9. 无真实失败证据前不引入 Embedding/Reranker。

继续使用 DSH 执行、MIMO 只读复核、Owner 终裁。
