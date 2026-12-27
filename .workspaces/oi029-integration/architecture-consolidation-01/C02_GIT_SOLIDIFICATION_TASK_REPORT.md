# C-02 Preprocessing Runtime — Git 固化收尾任务报告

- **Task:** `AITUTORS-C02-PREPROCESSING-RUNTIME-IMPLEMENTATION-AND-ACCEPTANCE-01`
- **Parent task:** `AITUTORS-UNIFIED-DEVELOPMENT-AND-NAS-ARCHITECTURE-CONSOLIDATION-01`
- **Report date:** 2026-12-27
- **Reporter:** DSH (executor)
- **Final status:** Owner 方案 A — `ACCEPTED WITH DOCUMENTED LIMITATIONS`；MIMO — `PASS WITH DOCUMENTED LIMITATIONS`；Git 固化 — **COMPLETE**；**Production Ready / Deployed: NO**

---

## 1. 任务目标与实际授权范围

**目标：** 完成 C-02 Preprocessing Runtime 收尾中的 Git 固化闭环：重试 Root 仓库直连 push → 核对远端 `origin/main` SHA → 更新本地基线中的远端 SHA 状态 → 报告 Git 固化完成或明确阻塞。

**授权范围：**
- Root 仓库 `D:\Project\AITutors` 的 `push origin main` 重试与远端 SHA 核对；
- 本地基线文档中的远端 SHA 状态更新；
- 只读网络/代理诊断与报告输出。

**明确不在范围（本轮未做）：**
- 不重新做架构盘点、不重开 M1/D7、不启动新的总体架构任务；
- 不做 228k 题目回填；
- 不修改 Windows 8668、历史 `aitutor-production`、历史数据库/数据卷/备份；
- 不清理、reset、commit 或覆盖 Root 工作树中的既有 dirty/untracked 文件。

---

## 2. 本轮执行内容

### 2.1 已执行

1. **检查 Root 仓库状态**
   - HEAD `a0489cdb764b7ac25bbb34f6230a63325bbf5951`，父提交 `950ae04648ba155ad8fab266e6b74855069b4b62`；
   - 本地 `origin/main` 仍为 `950ae0464…`，`main` 领先 1 个提交（Root 尚未推送）；
   - Preprocessing submodule 指向 `a664641270158851c713b166a07de502e594219e`；
   - 既有 dirty/untracked 文件原样存在。

2. **网络/代理诊断（只读）**
   - `git config` 中存在 `http.proxy=http://127.0.0.1:58182`，该端口未监听（`Test-NetConnection` 失败）；
   - 系统存在 `tun0`（`sing-tun Tunnel`），`github.com` 解析为 `198.18.0.66`（TUN fake-ip）；
   - 直连 GitHub 偶发 TLS 连接重置（`Connection was reset` / curl error 35/28），但 `curl` 与 `gh auth git-credential get` 可间歇成功；`gh` 凭据可用；
   - 结论：属于**瞬时网络/代理不稳定**，非凭据或 remote 配置错误。

3. **Root 直连 push 重试（使用空代理覆盖，不修改 git config）**
   ```powershell
   $env:HTTP_PROXY=''
   $env:HTTPS_PROXY=''
   git -C 'D:\Project\AITutors' `
     -c http.proxy= -c https.proxy= `
     -c http.sslBackend=openssl -c http.version=HTTP/1.1 `
     push origin main
   ```
   前次尝试出现连接重置；重试后成功：
   ```
   950ae0464..a0489cdb7  main -> main
   ```

4. **远端 SHA 核对（push 后执行 `ls-remote`）**
   - Root `origin/main` = `a0489cdb764b7ac25bbb34f6230a63325bbf5951`；
   - Preprocessing `origin/main` = `a664641270158851c713b166a07de502e594219e`（此前已推送，本次复核未变）。

5. **本地 tracking 与一致性核对**
   - `git rev-parse HEAD` = `a0489cdb764b7ac25bbb34f6230a63325bbf5951`；
   - `git rev-parse origin/main` = `a0489cdb764b7ac25bbb34f6230a63325bbf5951`；
   - `git status -sb` 首行为 `## main...origin/main`（已同步，无 ahead）。

6. **更新本地基线**
   - 更新 `FINAL_UNIFIED_BASELINE.md`：
     - Status 行改为 Git 固化完成（Root/Preprocessing 远端均已核对）；
     - Root baseline 改为 `origin/main = a0489cdb…`（pushed and verified）；
     - 远端核对列表更新两仓库 push 完成；
     - 网络说明更新为：空代理覆盖 + 重试后成功，未改 remote URL、未改写历史；
     - 将过期的 “Known limitations” 刷新为当前已确认状态（M1 CLOSED、D7 PASS WITH LIMITATIONS、发布/DT PASS、2 项矩阵 OPEN、失败任务保留、228k 未回填、Production Ready = NO）。

7. **报告前复核**：再次 `ls-remote` 确认 Root 与 Preprocessing 远端 SHA 仍一致。

### 2.2 未执行（按约束）

- 未 reset / clean / stash / 额外 commit / 覆盖既有 dirty 文件；
- 未修改任何 remote URL、未改写历史、未使用伪造 remote；
- 未重新执行 M1 修复、D7 回归、发布/Student API/DeepTutor 验证（仅引用既有已关闭证据）；
- 未重启/改动 C-02 compose 容器、镜像、NAS 数据、数据库；
- 未做 228k 回填、未触碰历史 `aitutor-production` 与 Windows 8668；
- 未创建新的架构/治理任务。

---

## 3. 文件变更清单

### 3.1 本轮修改的文件（未提交，属本地未跟踪治理证据）

| 路径 | 变更内容 |
|---|---|
| `.workspaces/oi029-integration/architecture-consolidation-01/FINAL_UNIFIED_BASELINE.md` | 更新 Status、Root baseline、Known limitations、远端验证、网络说明、Git 固化结论 |

### 3.2 已推送的 Git 提交（本轮核对/完成）

| 仓库 | Commit | 说明 |
|---|---|---|
| Root AITutors | `a0489cdb764b7ac25bbb34f6230a63325bbf5951`（父 `950ae04648ba155ad8fab266e6b74855069b4b62`） | `chore(c02): add direct OCR proxy mode and pin preprocessing runtime`；2 个文件：`Teaching Script Compiler/tsc_compiler/config.py`（+7/-1，`TSC_OCR_PROXY=direct\|none\|off` 支持）与 `Preprocessing` submodule 指针（→ `a6646412…`） |
| Preprocessing | `a664641270158851c713b166a07de502e594219e`（父 `fbb702f57d180726ab93b94315f9e7589f74f046`） | `feat(c02): add NAS preprocessing runtime service and OCR image asset packaging`；5 个文件：`.dockerignore`、`Dockerfile.c02`、`c02_service.py`（+262）、`exam_import/extract.py`（±15）、`exam_import/llm_understanding.py`（+380） |

> 说明：`a0489cdb` 仅含上述 2 个改动；工作树既有 dirty 文件未进入该提交，也未在 push 后被清理。

### 3.3 既有证据文件（本轮未改动）

C-02 证据目录：`/volume1/AITutor/c02/oi029-final-completion/evidence/preprocessing/`
- `state_publication_dump.json`
- `student_api_publication.json`
- `practice_submit_response.json`
- `learning_record_acceptance_image.json`
- `C02_PREPROCESSING_FAILURE_MATRIX.md`

本地治理镜像目录：`D:\Project\AITutors\.workspaces\oi029-integration\architecture-consolidation-01\`
- `FINAL_UNIFIED_BASELINE.md`、`C02_PREPROCESSING_RUNTIME_INTEGRATION.md`、`C02_UNIFIED_DEPLOYMENT_AND_ACCEPTANCE.md`、`C02_PREPROCESSING_FAILURE_MATRIX.md`、`MIMO_C02_RUNTIME_OVERALL_FINAL_REVIEW.md` 等。

---

## 4. 验证证据与准确结果

| 检查项 | 命令/方法 | 结果 |
|---|---|---|
| Root push | `git -c http.proxy= -c https.proxy= -c http.sslBackend=openssl -c http.version=HTTP/1.1 push origin main` | ✅ `950ae0464..a0489cdb7  main -> main` |
| Root 远端 SHA | `git ls-remote origin refs/heads/main` | ✅ `a0489cdb764b7ac25bbb34f6230a63325bbf5951` |
| Preprocessing 远端 SHA | `git -C Preprocessing ls-remote origin refs/heads/main` | ✅ `a664641270158851c713b166a07de502e594219e` |
| 本地 HEAD vs 远端 | `git rev-parse HEAD` / `git rev-parse origin/main` | ✅ 两者均为 `a0489cdb…` |
| tracking 状态 | `git status -sb` | ✅ `## main...origin/main`（无 ahead/behind） |
| 推送提交内容 | `git show --stat origin/main` | ✅ 2 files changed, 7 insertions(+), 2 deletions(-) |
| 工作树保护 | `git status --porcelain` | ✅ 既有 dirty/untracked 仍在；基线文件为未跟踪（未入库） |
| 代理配置 | `git config --get http.proxy` | 仍为 `http://127.0.0.1:58182`；端口未监听 |
| 网络 | TCP/TLS 探测 | 直连经 TUN 间歇重置；空代理覆盖 + 重试成功；未改 remote URL/历史 |

**注：** 本轮未重新运行 C-02 运行时（容器/DB/MinIO）验证；以下是已关闭的既有证据，仅用于报告完整性，并非本轮新验证。

| 既有能力 | 任务/对象 | 结果 |
|---|---|---|
| M1 含图图片 `image_assets`（CLOSED） | 任务 `572ce25a704f4e99844ebd52624f5500` | units_in=3，mapped=3，admitted=3，persist_committed=3，map_failed=0；MinIO 已确认 3 个 `_imgs` 对象 |
| D7 PDF 回归 | 任务 `16d61a530c4c4f8bb5f676e461b6f208` | succeeded；14 units / 14 mapped / 12 admitted；0 map_failed / 0 rollback |
| D7 文本图片回归 | 任务 `9134985cf21f4886bb4251682351510a` | succeeded；3 units / 3 mapped / 3 admitted / 2 committed / 1 revision_added；0 rollback |
| 正式发布 | Q `dba45700-6ecc-4306-a8af-97e345e791a8` / R `32ebb8ac-a9d7-44f0-b16b-2a2be8ef23c9` | 通过 `approve_revision` → `publish_revision` → `append_state_snapshot`：`PENDING_REVIEW/UNPUBLISHED` → `APPROVED/PUBLISHED`，无直接 DB 状态 UPDATE |
| Student API | 同上 revision | HTTP 200，返回已发布 revision |
| DeepTutor Practice/Attempt/Evidence | attempt `c02-acceptance-image-1` | HTTP 200；持久化；learning record `ungraded` / `needs_review` / `no QCore answer key`；无伪造答案键或评分 |

---

## 5. 未完成项、限制与 OPEN 事项

- **失败矩阵 2 项明确 OPEN（未通过）：**
  1. Admission 失败 + 事务回滚隔离测试（NOT FULLY EXERCISED）；
  2. 真正 Worker 超时边界测试（NOT FULLY EXERCISED）。
- **已知失败（保留不美化）：**
  - 大 DOCX `be39587fdbef49848107bf6cfcd401c1`：LLM `max_tokens=16000` 截断，failed；
  - 75KB DOCX `8c8f7601dd6f40e18b92943e8f8b095f`：最终 failed，attempts=3；
  - 旧图片任务 `ca85ef5e6e50441caeed7dc6d7c6cef9`：修复前 `map_failed=3`，已被 M1 修复覆盖。
- 新准入 AI 候选默认 `pending_review / unpublished`；仅指定测试题按正式 Review/Publication 路径处理。
- PDF D7 复用/审计说明仍成立；MIMO 未重新查询 MinIO 列表（磁盘 `_imgs` 早前已验证）。
- **Production Ready / Deployed = NO**；历史 Stack 退出为单独事项，不由本任务覆盖；228k 题目回填未做。
- 网络侧：默认 git 配置仍指向不可用的 `127.0.0.1:58182`，后续 git 网络操作仍需空代理覆盖或修复本地代理配置；本轮按约束未改 git config。

---

## 6. MIMO 结论（独立只读复核，非 DSH 撰写）

来源：`MIMO_C02_RUNTIME_OVERALL_FINAL_REVIEW.md`（2026-12-27）

- **Overall C-02 Preprocessing Runtime verdict: `PASS WITH DOCUMENTED LIMITATIONS`**
- M1 image_assets：**CLOSED / PASS**
- D7：**PASS WITH DOCUMENTED LIMITATIONS**
- 正式 Review/Publication：**PASS**（无 DB hack）
- Student API：**PASS**（HTTP 200 + body）
- DT Practice / Attempt / LearningEvidence：**PASS**（HTTP 200 + `c02-acceptance-image-1`）
- Ungraded / no fake answer key：**PASS**
- Failure/recovery matrix：**PASS WITH DOCUMENTED LIMITATIONS**，2 项诚实 OPEN
- Production Ready / Deployed：**NO**
- 建议：Option A — 接受为 `ACCEPTED WITH DOCUMENTED LIMITATIONS`（记录 2 项 OPEN 等限制）；或 Option B 保持 PARTIAL。
- 说明（2026-12-27 治理文档固化时修正措辞）：`MIMO_INDEPENDENT_FINAL_REVIEW.md` 是**较早的实质性独立复核**，后续被更完整的 `MIMO_C02_RUNTIME_OVERALL_FINAL_REVIEW.md` 取代为最终 verdict。Owner 已选 **Option A**。

---

## 7. Git 提交、推送与远端核对小结

| 项目 | 值 |
|---|---|
| Root 本地 HEAD | `a0489cdb764b7ac25bbb34f6230a63325bbf5951` |
| Root 远端 `origin/main` | `a0489cdb764b7ac25bbb34f6230a63325bbf5951` ✅ 一致 |
| Root 父提交 | `950ae04648ba155ad8fab266e6b74855069b4b62` |
| Preprocessing 本地 HEAD | `a664641270158851c713b166a07de502e594219e` |
| Preprocessing 远端 `origin/main` | `a664641270158851c713b166a07de502e594219e` ✅ 一致 |
| DeepTutor 基线 | `8b74e70f745ea6835a1dff758f9ec2dc02f1e98a`（未改） |
| Push 结果 | `950ae0464..a0489cdb7  main -> main` |

- Git 固化：**COMPLETE**（两仓库远端均已 `ls-remote` 核对一致）。
- 未改 remote URL、未改历史、未提交无关 dirty 文件。

---

## 8. 受保护资产与边界确认

- Windows 8668 生产入口：**未修改**；
- 历史 `aitutor-production`：**未停止、未修改、未触碰**；
- 历史数据库/数据卷/备份、498 条 T8 候选、`.acceptance`/`.backups`/`.build` 等：**未删除、未覆盖**；
- NAS 上 C-02 之外的旧 OI-029 证据（`11/12/13/14` 与 `mimo/`）：**未覆盖、未重做**；
- 未执行 `docker compose down -v`、未删卷、未重置数据库、未 `reset --hard`、未 `clean -fd`；
- 未在报告中写入 secret/token 值；
- 本次动作仅限 Root 仓库推送与本地治理基线文档更新。

---

## 9. 最终状态

| 维度 | 状态 |
|---|---|
| Owner 裁决 | **Option A — `ACCEPTED WITH DOCUMENTED LIMITATIONS`** |
| MIMO 独立复核 | **`PASS WITH DOCUMENTED LIMITATIONS`** |
| Git 固化 | **COMPLETE**（Root `a0489cdb7…`，Preprocessing `a6646412…`，远端已核对） |
| C-02 Preprocessing Runtime | 已按 limitations 接受（非 Production Ready / 非 Deployed） |
| 后续事项 | 2 项 OPEN 矩阵项如要严格关闭，需另行授权测试；历史 Stack 退出与 228k 回填为独立事项 |
