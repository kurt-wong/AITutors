# AITUTORS-CROSS-DEVICE-SESSION-SYNC-MINIMAL-01 — 实施报告

- 日期：2026-12-07
- 执行方：DSH
- 复核方：MIMO（待）
- 结论：**IMPLEMENTATION COMPLETE — AUTOMATED TESTS PASSED — REAL-DEVICE E2E NOT EXECUTED**
- 数据边界：本任务未写正式 QCore / Session 历史数据；未 commit、未 push。

---

## 1. 实施摘要

在 DeepTutor 现有架构内补齐跨设备 Session 同步：

1. 后端新增进程内 **Session Event Bus**（`TurnLifecycle._session_subscribers`）；
2. `subscribe_session` 在无 active turn 时不再立即返回，而是持续等待该 Session 的事件；
3. 用户消息、assistant 消息、Turn 终态在**数据库提交后**发布 `"session"` 事件；
4. 前端新增 `SessionSubscriptionClient`，打开正式 Session 时建立持续订阅；
5. 收到事件后不 append 消息，而是 `loadSession(revalidate)`，以服务端快照为准；
6. 增加 queued / pending 保护，避免跨设备刷新覆盖本地未确认提交；
7. Session 切换/卸载时取消旧订阅；
8. ChatComposer 增加 `capture="environment"`。

实际部署模式：`data/user/settings/system.json` 中 `backend_workers = 1`，因此本轮使用进程内事件总线；**未实现多 Worker 跨进程通知**，见 §8 限制。

---

## 2. 代码变更清单

### 后端

| 文件 | 修改 |
|---|---|
| `deeptutor/services/session/turns/lifecycle.py` | 新增 `_session_subscribers`、`publish_session_event()`；重写 `subscribe_session()` 为空闲 Session 持续订阅；`close()` 清理所有 Session 队列 |
| `deeptutor/services/session/turns/executor.py` | 用户消息 `add_message` 后发布 `user_message_persisted`；assistant `link_turn_message` 后发布 `assistant_message_persisted`；DONE 后发布 `turn_state_changed`；所有发布异常仅记录，不影响 Turn |
| `deeptutor/app/service.py` | `subscribe_session` 委托给 `runtime.subscribe_session`，不再在 active-turn 缺失时返回 |

### 前端

| 文件 | 修改 |
|---|---|
| `web/features/chat/transport/SessionSubscriptionClient.ts` | 新增；单 Session WebSocket 订阅、心跳、断线重连、unsubscribe、按 `session_id` 过滤 |
| `web/features/chat/ChatStateAdapter.tsx` | 打开 Session 时建立订阅；`session` 事件触发 150ms 合并的 revalidate；queued/pending/streaming 保护；focus/visibility/pageshow 兜底；切换/卸载取消订阅 |
| `web/components/chat/home/ChatComposer.tsx` | 文件输入增加 `capture="environment"` |

### 测试

| 文件 | 内容 |
|---|---|
| `tests/services/session/test_session_subscription_events.py` | 空闲订阅、双订阅者 fan-out、无订阅发布、空 session id |
| `tests/api/test_session_subscription_ws.py` | WebSocket `subscribe_session` 空闲订阅收到 session 事件 |
| `tests/app/test_turn_application_service.py` | 新增用户/assistant 消息持久化后的事件 |
| `web/tests/session-subscription-client.spec.ts` | subscribe、事件过滤、unsubscribe |

---

## 3. 实际调用链

### 3.1 建立订阅

```text
前端 ChatStateAdapterProvider
  selectedSessionId 变化
  → new SessionSubscriptionClient({sessionId})
  → WebSocket /ws
  → {"type":"subscribe_session","session_id":...}
unified_ws.py:160 subscribe_session
  → app/service.py:409 TurnApplicationService.subscribe_session
  → runtime.subscribe_session
  → lifecycle.py:630
      注册 queue 到 _session_subscribers[session_id]
      若 active turn 存在：先 replay subscribe_turn
      否则：await queue.get() 持续等待
```

### 3.2 用户消息持久化后

```text
executor.py:_run_turn
  store.add_message(role="user")   # sqlite_store._add_message_sync 内 commit
  → publish_session_event(session_id, "user_message_persisted", turn_id)
  → 每个订阅 queue 收到 {"type":"session",...}
  → unified_ws safe_send → 前端 SessionSubscriptionClient
  → ChatStateAdapter requestRevalidate
  → loadSession(sessionId,{revalidate:true})
  → GET /api/sessions/{id} → LOAD/REVALIDATE_SESSION（服务端快照）
```

### 3.3 Assistant 消息持久化后

```text
executor.py
  store.add_message(role="assistant")
  store.link_turn_message(...)
  → publish_session_event(..., "assistant_message_persisted")
  ...
  _publish_live_event(DONE)
  → publish_session_event(..., "turn_state_changed")
```

DONE 的原 Turn 事件序列未改变；Session 事件只追加通知。

### 3.4 前端合并与去重

- 事件不携带消息正文/图片；
- 事件只触发 `loadSession(revalidate)`；
- `LOAD/REVALIDATE_SESSION` 用服务端 messages 整体替换；
- 重复事件只增加 GET，不会重复消息；
- 旧 Session 事件由 `SessionSubscriptionClient` 的 `session_id` 过滤 + 切换时 close 双重隔离。

---

## 4. 测试结果

### 4.1 后端

命令：

```text
pytest tests/services/session/test_turn_runtime_subscribe.py
       tests/services/session/test_session_subscription_events.py
       tests/app/test_turn_application_service.py
```

结果：

```text
75 passed, 10 warnings in 54.60s
```

新增 WebSocket 测试：

```text
pytest tests/api/test_session_subscription_ws.py
1 passed
```

覆盖：

- BE-01 空闲 Session 订阅不返回；
- BE-02 多订阅者 fan-out；
- BE-03/BE-04 用户/assistant 持久化后事件（service 级集成）；
- BE-06/BE-07 取消/清理（runtime 测试）；
- BE-08 重复订阅由 `unified_ws` 现有 `stop_subscription(key)` 保证；
- BE-10 事件只通知、不依赖轮询；
- BE-12 原有 turn 订阅测试 35 passed。

### 4.2 前端

```text
vitest run tests/session-subscription-client.spec.ts
2 passed

vitest run tests/chat/ChatWorkspace.smoke.spec.tsx
12 passed

tsc --noEmit
通过

eslint changed files
0 errors；仅 ChatComposer 既有 5 条 i18n 警告
```

### 4.3 未执行

- 真实手机/PC 双端 E2E：未执行（当前环境没有可用的真实手机浏览器和已登录测试账号）；
- 多 Worker 跨进程验证：当前部署为单 Worker，未执行；
- 真机拍照：未执行；仅验证 `capture` 属性和现有附件链路代码。

不能把上述自动化测试等同于真实设备验收。

---

## 5. 可靠性与边界

| 项目 | 实现 |
|---|---|
| 事件丢失 | 消息已持久化；前端 focus/visibility/pageshow 和重连均 revalidate |
| 短 Turn | 通过消息持久化事件通知，不依赖 active-turn 轮询；订阅建立后 onStateChange(connected) 先 revalidate 一次 |
| 重复事件 | 只触发 GET；服务端快照替换；不 append |
| 订阅取消 | 前端 close() 发 unsubscribe；后端 stop_subscription + 生成器 finally 清理 |
| 旧 Session 事件 | client 按 session_id 过滤；切换时 close 旧 client |
| queued/pending | revalidate 检查 `queuedMessages`、`pendingSubmissionIdsRef`、streaming/running |
| 附件 | 仍走 AttachmentStore 和 `/files/attachments/...`；未改格式/鉴权 |
| 事件内容 | 只含 session_id/reason/turn_id/status；不含正文/base64 |
| 事件失败 | publish 异常捕获并 warning；不回滚消息、不失败 Turn |
| 多 Worker | 当前 `backend_workers=1`；未实现跨 Worker 总线 |

---

## 6. 移动端拍照

- `ChatComposer` 文件输入增加 `capture="environment"`；
- 保留 `accept={ATTACHMENT_ACCEPT}`（含 `image/*`）、`multiple`；
- 不改变附件数据结构、大小限制（20MB/25MB）和 URL；
- 支持浏览器可能忽略 `capture` 的情况，仍可从相册选择。

---

## 7. 数据与 Git

```text
Root HEAD        42c4ca3230009a666bc85e42dffda5711f3018eb
DeepTutor HEAD   ef08a64767ce90cb32d6ffe18200e529f74a2c3a
Preprocessing    5c3f4d388b01b38b9a06eafef7ae4cde1dd925f0
```

- 未 commit / push；
- 未修改 QCore 题目、Session/Message/Attachment 正式数据；
- 未删除正式消息或附件；
- 保留了 DeepTutor 原有未提交 REVIEW/临时工件；
- 本任务修改均在 DeepTutor；Preprocessing 未改。

现有 DeepTutor 工作区仍有大量既有未提交/未跟踪文件（REVIEW 工件、环境锁文件等），本任务未清理、未覆盖，建议提交时只选择本报告 §2 文件。

---

## 8. 限制

1. **真实设备 E2E 未执行**：没有真实手机/PC 双端登录环境；自动化测试不能替代真机验收。
2. **多 Worker 未实现**：当前配置 `backend_workers=1`，进程内 Session Event Bus 成立；若改为多 Worker，需增加跨进程通知或接受轮询补偿。
3. `capture="environment"` 是浏览器提示，不是所有手机都强制调用后置摄像头；相册能力仍保留。
4. 未做图片客户端压缩；手机常见照片在 20MB 内可上传，超大图仍按现有前后端限制拒绝。
5. 事件队列满时静默丢弃，依赖 focus/visibility/reconnect revalidate 兜底；正常情况下事件量很小。

---

## 9. 结论

代码与自动化测试已完成：

- 后端空闲 Session 持续订阅已实现；
- 用户/assistant 消息提交后事件已接入；
- 前端订阅、revalidate、queued/pending 保护、Session 切换清理已实现；
- 移动端 `capture` 已补；
- 单 Worker 部署与实现一致；
- 原 Turn 事件/流式/幂等链路未改。

**IMPLEMENTATION COMPLETE — AUTOMATED TESTS PASSED — MIMO REVIEW READY**  
真实设备 E2E 与多 Worker 验证未执行，必须在 MIMO 复核和 Owner 定版时作为明确限制处理。
