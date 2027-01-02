# 项目记忆协议（AITutors）

本目录把 MiMo Code 的记忆机制压缩成 DSH 能执行的版本：**三层文件 + 单写者 + 稳定才提升 + 定期整理**。
不依赖任何守护进程；触发靠 `AGENTS.md` 的指令和任务收尾动作。

## 三层结构

| 层 | 文件 | 生命周期 | 写者 | 作用 |
|---|---|---|---|---|
| 草稿 | `notes.md` | 当前会话 | 主 agent（append） | 随手记候选观察，一行一条，带证据 |
| 会话状态 | `checkpoints/<日期>-<主题>.md` | 当前任务 | 收尾 writer | 长任务的 11 字段快照，可恢复现场 |
| 项目记忆 | `MEMORY.md` | 跨会话 | 收尾 writer（唯一） | 只放跨会话稳定、有证据、可复核的知识 |

`MEMORY.md` 是**索引与经验**，不是事实源。与 `AGENTS.md` 冲突以 `AGENTS.md` 为准；试卷内容以原始 PDF 为准。

## 三个触发点

1. **开工**：读 `MEMORY.md`（预算 ≤ 4K token）；只取相关章节，需要细节再 grep 文件或 `runs/`。不要一次读完所有 checkpoint。
   涉及工程历史、复用判断或回归验证时，同时读 `ENGINEERING-MEMORY-INDEX.md`，用 `scripts/engineering-memory/memory_tool.py context` 生成任务上下文，并在实施前用 `memory_tool.py gate --manifest ...` 校验。
2. **过程中**：只往 `notes.md` append。格式：
   `- [YYYY-MM-DD] 观察 | 证据(path:line / run-id / 命令) | 待确认|可提升|已提升|丢弃`
   长任务（工具步数 > 10 或明显进入后半程）写一份 checkpoint，再继续。
3. **收尾**：合并 `notes.md` 与本次产出 →
   - 更新/新建 checkpoint；
   - 只把满足“提升标准”的条目写进 `MEMORY.md`；
   - 清空 `notes.md`（已提升的删，没价值的删）。
   - 涉及工程历史问题时，更新 `ENGINEERING-MEMORY-INDEX.md` 的 `EM-###` 行、当前主线状态和测试证据；历史报告 PASS 不能直接标为 VERIFIED。
   长任务可 `subagent_fork` 一个只读 writer 做整理，避免占用主线程注意力；短任务自己做。

## 手动 rebuild（上下文接近上限时）

DSH 没有自动 rebuild。接近上限时：

1. 写/更新 checkpoint；
2. 开新会话（同一 workspace）；
3. 新会话先读 `checkpoints/<最新>.md` + `MEMORY.md` + 最近一条用户消息原文，再继续。

这等价于 MiMo 的 rebuild，只是由人触发。

## 提升标准（同时满足）

1. 跨 ≥ 2 个任务/会话仍然成立（不是一次性现象）；
2. 有可核对证据：文件路径、run-id、命令或报告；
3. 与 `AGENTS.md` 不冲突；冲突时保留双份并标注冲突，不擅自裁定；
4. 不是时效性状态（“某题当前 not_ready”属于状态，不升入记忆；应去查状态文件）。

## 写 `MEMORY.md` 的规则

- 单写者：只有收尾 writer 改；主 agent 只写 `notes.md`。
- 预算：≤ 150 行 / 约 4K token。超了先合并、去重、删过时，再考虑新增。
- 每条必须能回到证据；禁止记密钥、隐私、试卷原文、大段代码。
- 过期条目不删历史，标 `（已被 <新条目> 替代）` 并移到文末“归档”段。
- 日期用绝对日期（`2026-11-30`），不用“昨天/上次”。

## 定期整理（Dream）

每周或每完成一个大阶段：

1. 去重、合并同义条目；
2. 验证路径是否仍存在（`Test-Path` / 读文件头）；
3. 删除或降级过时条目；
4. 把反复出现的流程固化成 skill 或脚本（对应 MiMo 的 Distill）。

## Checkpoint 字段（11 项）

当前意图 / 下一步动作 / 工作约束 / 任务树 / 当前工作 / 涉及文件 / 跨任务发现 / 错误与修复 / 运行时状态 / 设计决策 / 杂项笔记。

只写“恢复现场需要的”，不复制大段输出；涉及文件写路径，不贴全文。

## 与 MiMo 的差距（知情）

- MiMo 由运行时在预算 20%/45%/70% 自动触发 writer、并在窗口将满时 rebuild 注入；DSH 没有这些钩子，只能靠任务收尾和人工指令。**长任务要主动 checkpoint**，不要等上下文满了再补。
- DSH 的 history 是 `~/.dsh/sessions`（zstd），没有 SQLite 查询接口；需要回溯时用会话恢复或 grep 解压后的记录，成本更高，所以 checkpoint 要写得可独立阅读。
