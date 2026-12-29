# AITUTORS-CROSS-DEVICE-STUDENT-CHAT-ARCHITECTURE-AUDIT-01 — 只读调查报告

- 日期：2026-12-07
- 执行方：MIMO（READ-ONLY）
- 状态：**INVESTIGATION COMPLETE — 未改任何代码/数据**
- 目标：手机拍照 → PC 实时可见；同一 Session 多入口；业务链路不变

---

## 1. 结论摘要

| 问题 | 结论 |
|---|---|
| 当前是否可以实现跨设备同步？ | **可以，主体能力已存在**；缺的是「空闲 Session 的跨端事件通知 + 前端接入」 |
| 是否需要新增后端组件？ | **否**（不需平行 Chat/同步服务） |
| 是否需要修改 Session 模型？ | **否** |
| 是否需要修改用户身份体系？ | **否** |
| 是否需要修改 WebSocket？ | **小改**：完善 Session 级订阅语义（或复用现有 `subscribe_session`） |
| 是否需要修改 ChatWorkspace？ | **小改**：打开 Session 时订阅 + 收到事件后 `loadSession`/合并消息 |
| 手机拍照能否用现有附件能力？ | **能**（`accept="image/*"` + base64 入 turn + 落盘 AttachmentStore）；建议补 `capture="environment"` |
| **推荐方案** | **方案 A：最小改造** |

**一句话**：身份、Session、Message、Attachment、Turn 事件回放、多订阅者 fan-out 都已在；真正缺口是 **前端未做 Session 级跨端订阅**，以及 **无活跃 turn 时后端 `subscribe_session` 立即返回**，导致 PC 无法自动感知手机新消息。

---

## 2. 现有能力矩阵

| 能力 | 当前实现 | 代码位置 | 主要缺口 | 是否需要修改 |
|---|---|---|---|---|
| 用户身份 | **已有实现** | `multi_user/models.py` `UserRecord.id`/`CurrentUser`；`services/auth.py` JWT；`api/routers/auth.py` `require_auth`/`ws_require_auth` | 无正式「设备表」强制单端在线（JWT 多端并存，属预期） | 否 |
| Session 归属 | **已有实现** | `sqlite_store.create_session` 绑 `workspace_id`；PocketBase 有 `user_id` 过滤；路径按 `user_id` 分 scope | sqlite 侧靠 workspace 隔离，非显式 session.user_id 列 | 否（跨设备同账号足够） |
| Message 持久化 | **已有实现** | `sqlite_store` messages 表；`get_session_with_messages`；`client_submission_id` 幂等 | 无 | 否 |
| Attachment 持久化 | **已有实现** | `services/storage/attachment_store.py`；`GET /files/attachments/{sid}/{aid}/{file}`；manifest `auth=learning` | 附件 URL 无签名，依赖 learning 鉴权（同账号跨端可读） | 否 |
| WebSocket 多连接 | **已有实现（Turn 级）** | `lifecycle.py` `execution.subscribers: list`；`_publish_live_event` 对多 subscriber `put_nowait` | **无 Session 房间注册表**；每连接须自行 subscribe | 部分 |
| Session 广播 | **部分实现** | `unified_ws.py` 支持 `subscribe_session` → `subscribe_turn`；`ProgressBroadcaster` 有 `dict[str, set[WebSocket]]` 多连接广播（仅 KB 进度） | `subscribe_session` 在**无活跃 turn 时立即 return**；前端**从未调用** `subscribe_session` | **是** |
| 事件恢复 | **已有实现** | 事件带 `seq`；`subscribe_turn(after_seq)` 持久化回放 + live tail；`TurnRuntimeClient` reconnect/replayProbe | Session 空闲期无「新消息」事件可补 | 小改 |
| ChatWorkspace 同步 | **部分实现** | `loadSession` 拉全量；`STREAM_EVENT` 合并；own-turn done 后 revalidate | **无**「他端写入 → 本端自动刷新」；无跨 tab/session 实时合并 | **是** |
| 移动端拍照 | **部分实现** | `ChatComposer` `type=file accept=image/*…`；`QCoreTeachPage` 已有 `capture="environment"` | **ChatComposer 无 `capture`**；无移动端布局专项 | 小改 |
| 多设备登录 | **已有实现** | JWT Cookie/Bearer；`device_credentials` 配对；无单 session 互踢代码 | 多端同 JWT 并存（合理） | 否 |

---

## 3. 实际代码调用链

### 3.1 登录与身份

```
POST /api/auth/login (auth.py)
  → authenticate / authenticate_pb / authenticate_device
  → create_token (user_id, role, 可选 dcid/dcs)
  → Set-Cookie: dt_token
HTTP/WS 后续
  → require_auth / ws_require_auth
  → decode_token → user_from_token_payload
  → set_current_user(CurrentUser{id, username, role, scope})
  → get_workspace_scope / path service 按 user_id 隔离
```

- **稳定主键**：`UserRecord.id`（`multi_user/models.py`）
- **username** 可改显示名；同步应以 **user_id** 为准
- **WS 认证**：`ws_require_auth` 读 `?token=` 或 cookie，失败 close 4001（`auth.py:597–632`）

### 3.2 Session 创建与读取

```
create_session (sqlite_store.py:1155+)
  → INSERT sessions + preferences.workspace_id
GET /api/sessions/{id}  (sessions.py:456)
  → require_learning_surface（manifest server.json auth=learning）
  → store.get_session_with_messages(session_id)
      → get_session + get_messages + list_active_turns
```

- **归属**：同 user 的 workspace path service 打开同一 sqlite；跨 user 不同 root，读不到他人文件
- **多端同账号**：同一 user_id → 同一 workspace → **可访问同一 Session** ✅

### 3.3 图片上传（聊天）

```
前端 ChatComposer / pending-attachments.toOutgoingAttachment
  → { type, filename, base64, mime_type } 挂在 start_turn/message
  → WS /ws → TurnApplicationService.start_turn
  → turn runtime：先 AttachmentStore.put(session_id, attachment_id, filename, bytes)
  → 记 URL 于 Message → 抽取/解析 → AI
其他设备
  → GET /api/sessions/{id} 拿到 message.attachments[].url
  → GET /files/attachments/{sid}/{aid}/{name}（auth=learning）
```

- **不依赖上传端临时状态**；落盘后任意同权限客户端可拉
- **大图不经 WS 广播**：base64 只在 **发起 turn 的那条上行命令** 里；他端靠 **HTTP 读附件 URL** ✅ 符合任务书原则

### 3.4 Message 持久化与幂等

```
start_turn → _reserve_submission / turn_submissions(client_submission_id)
  → BEGIN IMMEDIATE 防并发
  → 已存在且未 supersede → replay 同一 turn（不重复建用户行）
  → begin_turn：同 session 仅一个 active turn（queued/running/waiting_input）
```

- 双端同时发：第二端若 session busy 会被拒或等待（`request_preparer` / `begin_turn` active 检查）
- 重复提交：`client_submission_id` + `request_digest` 去重

### 3.5 WebSocket 建立与事件

```
前端 TurnRuntimeClient → scopedUrl("/ws")
  → ws_require_auth → accept
  → 命令: start_turn / subscribe_turn / subscribe_session / resume_from / ping…
后端:
  subscribe_turn(turn_id, after_seq)
    → store.get_turn_events 回放
    → execution.subscribers.append(本连接 queue)
    → live: _publish_live_event → for sub in subscribers: queue.put
  subscribe_session(session_id, after_seq)
    → get_active_turn；若 None → **直接 return（空）**
    → 否则 subscribe_turn(active.id)
```

- **同一 turn 多连接 fan-out：已有**（`lifecycle.py:418, 717–729`）
- **事件序号 `seq`：已有**；断线 `resume_from`/`after_seq` 补齐：**已有**
- **KB 进度多连接广播**：`ProgressBroadcaster` 已是 `set[WebSocket]` 模式（可作 Session 广播参考实现）

### 3.6 AI 处理回传

```
start_turn → TurnEngine/Capability → StreamBus 事件
  → 持久化 turn_events + fan-out 到 subscribers
  → DONE 后 Message 落库
  → 前端 STREAM_EVENT / done → loadSession revalidate（own turn）
```

- QCore / Unknown / 教学链路 **不因跨设备改变**
- 风险点：两端同时 start_turn 同一 session → **active turn 互斥**，不会双跑同一 turn；不同 turn 需排队/拒绝（现有语义）

### 3.7 ChatWorkspace 状态

```
loadSession(sid) → GET session → LOAD_SESSION / REVALIDATE_SESSION
start_turn → 乐观插入 → subscribe_turn(own turn) → STREAM_EVENT
done → loadSession(revalidate)
```

- **已有**：历史拉取、own-turn 流、附件渲染（`url` 优先）、去重（message id / submission id）
- **缺失**：
  1. 打开 Session 后 **不** 发 `subscribe_session`
  2. 无活跃 turn 时收不到「他端新消息」
  3. 无 visibility/focus 时的通用 revalidate 闭环（部分路径有，非 Session 同步策略）

---

## 4. 目标场景对照

| 场景 | 现状 | 判定 |
|---|---|---|
| 1. PC 开着，手机上传 | 数据与附件会落库；**PC 若未在 turn 进行中 subscribe，不会自动出图/出流** | **部分实现** |
| 2. PC 关闭期间手机上传，PC 再开 | `GET session` 全量恢复 Message+Attachment | **已有实现** |
| 3. 双端同时操作 | active turn 互斥 + submission 幂等；顺序按服务端创建 | **已有实现**（busy 时需产品语义） |
| 4. 手机拍照 | `accept="image/*"` 可走系统相册/部分浏览器相机；**缺 `capture="environment"`** | **部分实现** |

---

## 5. 三方案与推荐

### 方案 A：最小改造（**推荐**）

**已存在、不开发：**
- user_id / JWT / 多端登录
- Session+Message+Attachment 持久化与读取
- Turn 事件 `seq` 回放、多 subscriber fan-out
- 附件 HTTP 读取、active turn 互斥、submission 幂等
- AI/QCore/Unknown 全链路

**现有能力微调：**
1. **后端**：`subscribe_session` 改为可等待「下一个/当前活跃 turn」（长订阅），或增加轻量 `session_event`（message_persisted / turn_started）推给已订阅该 session 的连接；可复用 `ProgressBroadcaster` 的 `set[WebSocket]` 模式，key=`session_id`。
2. **前端**：打开/聚焦 Session 时发送 `subscribe_session`；收到事件后 `loadSession(revalidate)` 或合并 message；`visibilitychange`/reconnect 时补拉。
3. **ChatComposer**：增加 `capture="environment"`（与 QCoreTeachPage 一致）；移动端 CSS 断点可后补。

**真正新增（极少）：**
- Session 级连接注册（若不用轮询 loadSession 兜底）
- 可选：`message_persisted` 广播事件类型（协议小扩展）

**暂不开发：** 独立同步库、消息中间件、第二套 Chat、改 QCore。

### 方案 B：有限兼容扩展

仅当 A 中「空闲 Session 推送」无法用现有 WS 命令表达时：在 TurnApplicationService 增加 `subscribe_session_events` 只读订阅，契约与 `subscribe_turn` 对齐。**仍不建平行体系。**

### 方案 C：独立同步系统

**不推荐**；现有证据不支持必须另建。

---

## 6. 风险与兼容性

| 风险 | 说明 | 缓解 |
|---|---|---|
| 多客户端并发 | 同 session 第二 `start_turn` 被 active 挡住 | 产品上提示「对方正在作答」；不双跑 AI |
| 消息顺序 | 以服务端创建顺序 + `seq` | 前端按 id/seq 合并，禁止本地重排覆盖 |
| 断线恢复 | Turn 事件已有 after_seq；**Session 空闲无事件** | 订阅 + loadSession 兜底 |
| 附件权限 | URL 无签名，靠 learning 鉴权 | 同账号可接受；跨账号依赖 workspace 隔离（已存在） |
| 多设备登录 | JWT 不互踢 | 与「同账号多端」目标一致 |
| 重复 AI | submission 幂等 + active turn | 保持 client_submission_id 必填 |
| 单设备体验 | 方案 A 不改 start_turn 主路径 | 兼容 |

---

## 7. 后续 DSH 实施任务建议（本轮不实施）

**建议 Task ID：** `AITUTORS-CROSS-DEVICE-SESSION-SYNC-MINIMAL-01`

范围（最小）：

1. 后端：Session 级订阅/事件（或证明 `subscribe_session` 长等即可）；补 1–2 个集成测试（双 WS 同 session、一端 start_turn 另一端收到）。
2. 前端：打开 Session → `subscribe_session`；事件 → revalidate；reconnect 后 `loadSession`。
3. ChatComposer：`capture="environment"` + 移动端基本可用性。
4. 不改：QCore、Student API、Unknown、Attachment 存储格式、Session 表结构。
5. 自测：场景 1–4；双标签页；断网重连；报告 + MIMO 复核。

---

## 8. Git 与环境状态

| 项 | 状态 |
|---|---|
| Root HEAD | `42c4ca3230009a666bc85e42dffda5711f3018eb` |
| DeepTutor HEAD | `ef08a64767ce90cb32d6ffe18200e529f74a2c3a` |
| Preprocessing HEAD | `5c3f4d388b01b38b9a06eafef7ae4cde1dd925f0` |
| 本轮修改 | **无**（只读调查；未写项目文件以外内容前的报告为交付物） |
| 服务 | 调查时业务端口未依赖启动；以代码/配置审计为主 |
| 数据库写入 | **无** |

---

## 9. 验证结论速查

| 验证项 | 结论 |
|---|---|
| 多 WebSocket 连接 | **已有实现（turn 级多 subscriber）**；session 级靠每连接自行 subscribe |
| 同 Session 广播 | **部分实现**：活跃 turn 有 fan-out；空闲期无新消息推送；KB ProgressBroadcaster 为多连接范本 |
| 附件跨客户端读取 | **已有实现**：稳定 attachment_id + HTTP GET |
| Session 历史恢复 | **已有实现**：`get_session_with_messages` |
| 事件断线恢复 | **已有实现（turn seq）**；session 空闲补偿不足 |
| 多客户端并发 | **已有实现**：active turn + submission 幂等 |
| 多设备登录 | **已有实现**：JWT 多端并存，无互踢 |
| 移动端拍照 | **部分实现**：accept image/*；缺 capture |
| 学生端权限 | **已有实现**：learning 鉴权 + workspace/user 隔离 |
| AI 任务重复执行 | **已有实现**：active turn 互斥 + client_submission_id |

---

**最终产品目标对齐**：不同设备 = 同一 user_id 下同一 Session 的不同连接；附件与消息只有一套持久化；WS 只做事件；AI 只跑一次。  
**现有架构已覆盖约 80%；推荐方案 A 做最小闭环，不建第二套 Chat。**
