# Findings detail — AITutors audit

每条含：证据（文件:行 + 行为）、攻击/失败路径、影响、修复、验证方式。
所有路径相对于 `D:\Project\AITutors`。审计为只读源码审查。

---

## SEC-01 — qcore-teach Next 路由信任未验签 JWT

**Severity:** High · **Category:** authentication / authorization

**Evidence**

- `DeepTutor/web/lib/proxy-policy.ts:69-92`
  - `classifyToken` 只 `JSON.parse` payload，检查 `exp`，从不验签；payload 无 `exp` 也返回 `valid`。
- `DeepTutor/web/proxy.ts:82-89`
  - `AUTH_ENABLED && !isAuthExempt` 时，`classifyToken(...) !== "valid"` 才拦截。形状合法的伪造 token 直接放行。
- `DeepTutor/web/app/api/qcore-teach/bundle/route.ts:17-49`
  - 该 route handler 没有任何 `require_auth`/cookie 验签逻辑；校验 UUID 后直接 `createLessonAccess` + `getTeachingBundle`。
- `DeepTutor/web/lib/qcore-teach/server-client.ts:14-18`
  - 服务端把 `X-TSC-Token: TSC_SERVICE_TOKEN` 加到每个请求。
- `Teaching Script Compiler/tsc_compiler/qcore_source.py:169-192`
  - bundle 内含 `answer_display`、`answer_count`、`explanation_text`；`compiler.py:206-225` 生成 answer blocks。

**Attack path**

1. 用户设置 cookie `dt_token = x.<base64url({"sub":"x","exp":4102444800})>.x`。
2. 请求 `GET /api/qcore-teach/bundle?question_id=<known uuid>`。
3. 中间件判定 valid；route 无自身鉴权；TSC 返回含答案解析的 bundle。
4. 同理 `/api/qcore-teach/search-text` 可消耗 TSC/LLM；`/api/qcore-teach/search` 可上传图片。

**Impact**

- 多用户模式下鉴权被完全绕过（不是“越权到另一个用户”，而是“无需登录”）。
- 答案/解析泄露；TSC 计算资源被匿名消耗。
- 若 `AUTH_ENABLED=false`（默认），任何能访问 web origin 的客户端都直接可用，无需伪造。

**Fix**

- 在 `qcore-teach/*` route handler 内验签（`jose` + 与后端共享的密钥，或调用后端 `/api/auth/status` 做权威校验）。
- 或把这些路由改为 FastAPI 后端代理，由 `require_auth` 统一保护。
- 中间件继续做 UX 级跳转，但不得作为持有服务令牌路由的授权依据。
- 回归：伪造 exp-only cookie 必须 401；正常登录必须 200。

---

## SEC-02 — `submitted` 客户端布尔值控制答案可见性

**Severity:** High · **Category:** business logic / access control

**Evidence**

- `Question Core/strict_adapter/student_api.py:28-35`
  - `field_visible`：`student_after_submit` 仅看 `bool(submitted)`。
- `Question Core/strict_adapter/student_api.py:301-316`
  - `submitted: bool = Query(default=False)`，直接传给 `build_student_detail`。
- `DeepTutor/deeptutor/api/routers/practice.py:225-230`
  - `q = f"?submitted={'true' if submitted else 'false'}"`，原样转发到 QCore。
- `DeepTutor/web/lib/qcore-adapter/client.ts:294-301`
  - 浏览器按 UI 状态构造 `submitted`，可被任意修改。

**Attack path**

学习者（或任何能访问 practice proxy 的人）在答题前直接请求：

`GET /api/question-notebook/practice/qcore/proxy/student/questions/<id>?submitted=true`

QCore 返回 `answers` / `explanation_blocks`，即使从未提交。

**Impact**

`answer_visibility=student_after_submit` 的安全语义失效；考试/练习答案可在作答前获取。

**Fix**

- 新增 `qcore_attempts`（user_id, question_id, revision_id, submitted_at）或复用练习提交记录。
- `build_student_detail` 只接受服务端解析出的 `attempt_submitted`，忽略客户端参数。
- API 层拒绝 `submitted` query（400/忽略），由服务端注入。
- 回归：未提交时 `?submitted=true` 仍不返回答案。

---

## SEC-03 — 验收/候选 QCore 代理挂在 learner 路由

**Severity:** High · **Category:** authorization / data exposure

**Evidence**

- `DeepTutor/deeptutor/api/routers/practice.py:236-262`
  - `_acceptance_proxy_get` + `/qcore-acceptance/proxy/student/questions[/{id}]`。
- `DeepTutor/deeptutor/api/routers/practice.py:265-294`
  - `_candidates_proxy_get` + `/qcore-candidates/proxy/student/questions[/{id}]`。
- `DeepTutor/deeptutor/modules/manifests/questions.json:82-91`
  - practice router 的 `auth` 为 `learning`。
- `practice.py:196-198, 233-235, 265-267`
  - 注释明确：Owner 验收通道、隔离验收库/候选服务，不应是学生面。

**Attack path**

任何 learner token 请求：

`GET /api/question-notebook/practice/qcore-acceptance/proxy/student/questions`

即可枚举验收库中的题目（含未发布/未完成候选）；`/{id}` 读取单题内容。候选通道同理。

**Impact**

发布边界（PUBLISHED only）被绕过；未发布考题/候选内容泄露。若验收库含答案，泄露更严重。

**Fix**

- 把这两组代理移到 `require_admin` 路由（或独立 admin app），并做网络隔离。
- 生产构建不注册这些路由；至少加 `Depends(require_admin)`。
- 回归：learner 访问两个前缀必须 403，admin 才 200。

---

## FUNC-01 — 章节管线把目录页当正文并默认标“原文转录”

**Severity:** High (data integrity) · **Category:** business logic / provenance

**Evidence**

- `Preprocessing/knowledge_foundation/v0.1_chapter/chapter_build.py:85-102`
  - `start = ch.source_refs[0].page`，`end = next chapter start - 1`；没有排除 TOC/前置页，也没有校验章节起点是否正文。
- `chapter_build.py:132-136`
  - `content_origin` 缺省为 `"source_transcription"`。
- 实测（已交付的 `v0.1_chapter`）：
  - 数学 338/672、物理 306/553 个节点的来源页在目录区间（数学 9–21、物理 7–13）。
  - 七科 8,913 条 `source_transcription` 仅 1,221 条（13.7%）在声明页逐字可核。

**Impact**

目录“知识N …/页码”被当作知识内容，模型归纳被标成教材原文，形成合成知识与伪来源。后续 QCore 映射、讲题脚本、检索都继承该错误。

**Fix**

- 章范围只从已核验框架（V0.1-F）取，并显式排除目录/前置页。
- `content_origin` 不设默认值；缺失标 `unknown/normalized`。
- 入库前逐字校验；不通过不得标 `source_transcription`。
- 增加“章节起点落在 TOC 区间必须拒绝/告警”的回归测试。

---

## SEC-04 — OCR API 关闭 TLS 校验

**Severity:** Medium · **Category:** transport security

**Evidence**

- `Teaching Script Compiler/tsc_compiler/photo/ocr_client.py:70-75` — `session.verify = False`，并通过 `TSC_OCR_PROXY`（默认 localhost:58182）。
- `Preprocessing/knowledge_foundation/_ocr_work/ocr_parts.py:39-44` — `SESSION.verify = False`。
- `Preprocessing/scripts/pac_ocr_runner.py:67-68` — `SESSION.verify = False` + localhost proxy。
- `Preprocessing/ocr_service/batch_convert_pdf.py:63-68` — `session.verify = False` + `urllib3.disable_warnings`。

**Impact**

OCR bearer token、试卷图片、OCR 结果在到上游的链路上可被截获/篡改。localhost 代理缩小了攻击面，但上游证书仍未认证。

**Fix**

- `verify=True` + 系统 CA；私有网关用显式 CA bundle。
- 移除 `disable_warnings`；启动时拒绝 `verify=False`。
- 若必须用本地抓包代理，仅限开发环境并显式开关。

---

## SEC-05 — Student API 全表聚合 + 无分页

**Severity:** Medium · **Category:** availability

**Evidence**

- `Question Core/strict_adapter/student_api_server.py:32-57`
  - `_list_question_ids` 取全部 ID；`reader()` 对每个 ID 调 `get_question_aggregate`。
- `Question Core/strict_adapter/student_api.py:295-317`
  - `/student/questions` 直接 `reader()`；`/{id}` 也 `reader()` 后线性扫描。
- `DeepTutor/web/lib/qcore-adapter/client.ts:276-291`
  - 前端列表页会触发该端点。

**Impact**

每次请求 O(N) 次聚合查询；数千题时 CPU/DB 放大，易被重复请求拖垮，并使正常页面变慢。

**Fix**

- 列表：单条 SQL 只取 id/题型/来源/可见性，分页 + 游标。
- 详情：直接 `get_question_aggregate(question_id)`，不做全表扫描。
- 加缓存与限流；在反向代理层限制并发。

---

## SEC-06 — 状态历史追加不校验合法迁移

**Severity:** Medium · **Category:** workflow integrity

**Evidence**

- `Question Core/question_core/persistence/repository.py:545-597`
  - 校验 revision 存在、归属、content_hash、position 唯一；**没有**读取当前状态做迁移比较。
- `Question Core/question_core/contracts/v1/state.py:255-334`
  - `approve_revision`/`publish_revision` 有 `can_transition_review`/`can_publish`，但 repository 不强制调用。
- `state.py:147-194`
  - `StateSnapshot` 只校验三轴组合，不校验“从哪个状态来”。

**Impact**

内部写入者可构造 `approved`/`published` 快照直接 append，跳过 pending_review/changes_requested 与人审；历史表面完整，下游无法识别。

**Fix**

- `append_state_snapshot` 在同一事务读取当前快照，强制合法迁移（或显式 withdraw/re-publish 路径）。
- 记录 actor，并在 DB 层加触发/约束（至少禁止 `approved` 直接来自 `not_ready`）。
- 回归：跳过 pending_review 的 append 必须失败。

---

## FUNC-02 — 结构归属“最近前驱页”与 block 双向子串

**Severity:** Medium · **Category:** data integrity

**Evidence**

- `Preprocessing/knowledge_foundation/v0.1_chapter/assemble_chapter.py:58-64`
  - `by_page` 由 chapter/unit/topic 的 page 排序；对节点取最后一个 `p <= page` 的 structure_id，没有 `page <= end` 检查，topic 也可成为归属。
- `assemble_chapter.py:40-47`
  - `find_block` 接受 `q in c or c in q`；短名称会匹配到无关长块。

**Impact**

节点被挂到后续章/节，内容被挂到错误 OCR block；即使页面正确，章节与证据链仍可能错。

**Fix**

- 用显式 `[ocr_page_start, ocr_page_end]` 判定归属，gap 一律 unresolved。
- block 匹配改为“quote 精确/高比例包含”，限制长度比，优先同 reading order/bbox。
- 回归：跨章页、短名称、空页三类用例。

---

## FUNC-03 — `instances[0]` 决定来源卷/题号

**Severity:** Medium · **Category:** content correctness

**Evidence**

- `Question Core/strict_adapter/student_api.py:234`
  - `build_student_list`：`inst = agg.instances[0]`。
- `Question Core/strict_adapter/student_api.py:258`
  - `build_published_bundle`：同样取 `instances[0]` 的 `source_document_id`/`printed_number`。

**Impact**

同一题多次出现（多卷/多片段）时，列表与讲题包可能显示另一卷的卷名/题号；来源引用与教学标题错误。

**Fix**

- 在 aggregate 定义“主实例”规则（显式 ordinal/source segment），或返回全部实例。
- 消费方按 source_document_id 选择，不得用数组下标。

---

## SEC-07 — lesson token 省略 revision_id 时跨版本

**Severity:** Low · **Category:** authorization scope

**Evidence**

- `Teaching Script Compiler/tsc_compiler/auth.py:46-67`
  - 仅当调用方传 `revision_id` 才比较 `token_revision`。
- `Teaching Script Compiler/tsc_compiler/api.py:388-406`
  - `bundle_api` 的 `revision_id` 可省略，省略时服务当前发布版本。

**Impact**

R1 的 lesson token 在 TTL 内可通过省略 revision_id 读取 R2（同题新版本）。范围仅限同题已发布内容，故低危，但违背“question+revision”声明。

**Fix**

- 无 revision_id 时也要求 token_revision 等于当前 bundle revision，否则 403。

---

## SEC-08 — `/health` 信息泄露

**Severity:** Low · **Category:** information disclosure

**Evidence**

- `Teaching Script Compiler/tsc_compiler/api.py:210-233`
  - 返回 `qcore_snapshot.database`、`published_bundles`、`auth_required`、`service_token_configured`、`signing_configured`。

**Impact**

暴露库名与鉴权配置状态，便于定向攻击；不含题目内容。

**Fix**

- 公开 `/health` 只返回 `{status:"ok"}`；详细 readiness 放内部认证端点。

---

## SEC-09 — TSC 拍照任务单 worker / 无清理

**Severity:** Low · **Category:** availability

**Evidence**

- `Teaching Script Compiler/tsc_compiler/api.py:85`
  - `ThreadPoolExecutor(max_workers=1)`。
- `api.py:88-103`
  - 每个 job 写 `<job_id>.json`，无删除/保留策略。
- `api.py:105-173`
  - 单 worker 串行执行 OCR/LLM。

**Impact**

少量上传即可占满队列；job 文件无限增长，最终影响磁盘与响应。

**Fix**

- 有界队列 + 多 worker + 单 job 超时；按用户限流。
- 增加保留期清理与磁盘配额；job 结果过期返回 410。

---

## 附：已排除的候选

- **TSC job/search/bundle ID 路径穿越**：路由需要 service token，DeepTutor 侧还做了 UUID/hex 校验；未构成未授权边界跨越。
- **Strict Adapter 静默改写 OCR**：未在 admission/extract 主路径发现改写源文本的代码；归一化限于表示层，故不列为确认问题。
