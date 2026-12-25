# DeepTutor Chat 首 Token 响应慢修复（DeepSeek Flash COT 过长）

日期：2026-12-16
范围：DeepTutor 生产单栈 `18010` / `3782`，当前模型 `deepseek-flash`

## 结论

首 Token 慢的主要可控原因之一是 **COT（隐藏推理）过长**：

- 当前模型配置为 `deepseek-flash`，profile 中 `reasoning_effort=medium`，请求会向 DeepSeek 发送开启 thinking 的参数。
- 模型在生成正文前先输出大量 reasoning；DeepTutor 把 reasoning 作为 `thinking` 流事件推送到前端，而正文 `content` 要等 reasoning/工具调用结束后才出现。
- 带来源（例如学习材料、mastery 主题材料）时会先执行 `explore_context` 预调查，预调查也会消耗一次完整模型调用；历史记录中该调用一度占 18.93s（4,096 个 reasoning tokens，正文为空），导致后续主循环才开始。

## 实测证据

### 历史慢 turn

`data/users/u_e02297ea16394d7a96f3adf051ade093/user/chat_history.db` 中 `turn_1797126965300_0175905cd6`：

- 总耗时：48.85s
- `stage_start` 前空白：21.58s
- 首个用户可见 `content`：45.99s

对应 `usage.sqlite3`：

- 09:56:05 的调用：prompt 15,588 tokens，completion 4,096 tokens，其中 reasoning 4,096 tokens，耗时 18.93s，ttft 0.403s。
- 该调用发生在 `stage_start` 之前，属于预调查/推理阶段；之后主循环还有多轮工具调用与长推理。
- 主循环多轮调用中 reasoning tokens 分别为 1,069 / 578 / 1,428 / 205，进一步推迟首个正文 token。

### 隔离探针

使用临时 `DEEPTUTOR_HOME` 与临时用户目录，不写入生产会话数据：

- 纯 provider 探针（同模型）：
  - `reasoning_effort=medium`：首个 content 约 1.255s
  - `reasoning_effort=none`：首个 content 约 0.209s
- 真实 Chat 管线、带来源上下文（冷启动进程）：
  - 修复前：首 content 约 9.67s，出现大量 `thinking` 事件
  - 修复后：首 content 约 5.80s–7.88s；主回答 loop 不再产生模型 `llm_reasoning`/`agent_loop_round` 推理流，直接输出 `content`。剩余 `THINKING` 事件仅为 `context_exploration` 来源调查 trace（待查来源时的预调查），不是模型 CoT。

## 修复内容

### 1. DeepSeek Flash 强制关闭 thinking

模型级策略：凡模型 id 命中 `deepseek-flash` / `deepseek-v4-flash`，无论 profile 或会话覆盖里配置的是什么 reasoning effort，都强制使用 `none`，并在请求中发送 DeepSeek 的 thinking-off 控制（`extra_body.thinking.type = "disabled"`）。

修改文件：

- `DeepTutor/deeptutor/services/llm/reasoning_params.py`
  - 新增 `forced_thinking_off_effort()`；
  - 命中 Flash 模型时在 `build_openai_compatible_reasoning_kwargs()` 强制 `none`；
  - 为绑定推断补充 Flash 模型的 DeepSeek thinking 风格。
- `DeepTutor/deeptutor/services/config/provider_runtime.py`
  - `resolve_llm_runtime_config()` 生效时把 Flash 模型的 `reasoning_effort` 归一为 `none`，覆盖 profile 默认和会话级 override。
- `DeepTutor/deeptutor/services/model_selection/llm.py`
  - 模型选项展示同步归一为 `none`，避免界面显示与实际请求不一致。

保留 `deepseek-v4-pro` 等推理模型的原有行为不变。

### 2. 生产模型配置同步

- `DeepTutor/data/user/settings/model_catalog.json` 中 `deepseek-flash` 的 `reasoning_effort` 从 `medium` 改为 `none`。
- 修改前备份：`Question Core/runs/jojo_chat_first_token_latency_01/backup/model_catalog.json.before-flash-cot-off`。

### 3. 回归测试更新

- 更新 `tests/core/test_agentic_client_provider_kwargs.py`
- 更新 `tests/services/llm/test_reasoning_params.py`
- 更新 `tests/services/llm/test_openai_compat_reasoning_content.py`
  - Flash 模型请求断言改为发送 `thinking disabled`，不再允许静默重新开启长 COT。

## 验证

- 定向测试：
  - `test_reasoning_params.py` + `test_agentic_client_provider_kwargs.py` + `test_openai_compat_reasoning_content.py`：139 passed
  - 加上 `test_provider_registry_workflow.py`：171 passed
- 扩展测试（`tests/services/llm`、`tests/services/test_provider_edit.py`、`tests/api/test_settings_router.py`）：
  - 1176 passed
  - 1 个与本改动无关的既有恢复逻辑测试失败：`test_response_recovery.py::test_pending_and_terminal_failures_pause_without_submitting_any_replacement[in_progress]`（期望 `retrieve.await_count <= 2`，实际 4；单独复跑仍失败，未修改该逻辑）
- 生产生效状态：
  - 后端已重启，`/api/health` 返回 `200`、`ready=true`；
  - 生产运行配置读取结果：`model=deepseek-flash`、`binding=deepseek`、`reasoning_effort=none`；
  - 隔离探针确认请求已发送 `extra_body.thinking.type=disabled`，主回答直接开始流式输出，不再生成模型 reasoning；仅保留预调查 trace 事件。
