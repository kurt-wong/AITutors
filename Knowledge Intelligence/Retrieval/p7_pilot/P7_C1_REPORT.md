# P7-C1 原子浏览器复验报告

- Task: `AITUTORS-P7-C1-ATOMIC-BROWSER-REVERIFICATION-01`
- Date: 2026-12-05
- Query: 我国人民代表大会制度的基本内容是什么？
- Result: **C1 = CLOSED（2/2 PASS）**

## 1. 为什么之前证据矛盾

| 现象 | 根因 |
|---|---|
| `P7_CLOSURE_E2E.jsonl` 与 `closure_P7-51_r*.txt` 不一致 | TXT 是把**旧一轮** JSONL 记录转储后遗留的文件；随后新一轮运行覆盖了 JSONL，但没有覆盖旧 TXT |
| 浏览器出现 404 / 空页面 | Next dev `.next` 缓存陈旧，`/student/chat/[sessionId]` 动态路由返回 404；清理缓存并重启 dev server 后恢复 200 |
| 耗时不一致 | 上述两轮运行不是同一次运行；且 404 页面在等待计时中提前结束 |

结论：**不是新的业务规则缺陷**。业务规则（support=0、仅 E1、AI 披露）在修复后是对的；问题在测试捕获与 dev 缓存。
本轮未改动任何生产/业务规则；仅修复测试捕获（原子快照 + 自动重启浏览器 + 404 守卫）。

## 2. 原子证据设计

每次运行生成一个独立目录 `c1_runs/<run_id>/`：

```text
page.txt        同一次快照的完整页面文本
capture.json    run_id / 时间戳 / 文本 sha256 / markers / runtime 分类 / 截图信息
screenshot.png  同一时刻截图
checks.json     三份证据的一致性校验结果
```

`capture.json` 的 markers 由**同一份 text** 计算；校验时重新读取 `page.txt` 重算 hash 与 markers，
因此 JSON 与 TXT 不可能来自不同运行。截图与文本同一快照时刻，`capture_delay_s` 记录在 JSON 中。

## 3. 结果（两次独立运行）

| run_id | pass | footer | expansion | AI 披露 | runtime support | 截图 |
|---|---|---|---|---|---|---|
| 20261205T233500-c1-r1 | ✅ | false | true | true | 0 | 35,834 B |
| 20261205T233526-c1-r2 | ✅ | false | true | true | 0 | 34,696 B |

硬验收：

```text
same_run_id = true
page_text_json_consistent = true
screenshot_matches_page = true（同快照时刻，PNG 非空）
answer_support_footer_contains_p054 = false
answer_support_footer_contains_p076 = false
runtime_support = 0
expansion = valid（R1–R7，标注非答案依据）
ai_disclosure = correct
repeat_runs = 2/2 PASS
```

## 4. 证据路径

- `p7_pilot/P7_C1_ATOMIC_RESULTS.json`
- `p7_pilot/c1_runs/20261205T233500-c1-r1/`（page.txt / capture.json / screenshot.png / checks.json）
- `p7_pilot/c1_runs/20261205T233526-c1-r2/`
- 早期失败运行（20261205T2330xx、2332xx、2334xx）保留为 preflight 记录，未删除；其中 404 页面截图与 page.txt 保留了当时状态。

## 5. 结论

C1 关闭。P7 其余已接受项未重跑、未修改。
