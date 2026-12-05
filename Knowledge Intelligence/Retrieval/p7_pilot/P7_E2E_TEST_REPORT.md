# P7 端到端浏览器验证报告

环境：`http://127.0.0.1:3000/student/chat`，隔离 headless Edge（CDP 9333），真实 DeepTutor + FTS + DeepSeek 回答。

## 已验证

| 样本 | 学科 | 结果 |
|---|---|---|
| P7-21 牛顿第二定律 | 物理 | PASS：来源 footer + “相关拓展（非答案依据）”分区，E1 未混入答案 |
| P7-41 光合作用 | 生物 | PASS：footer + 相关拓展分区 |

## 发现并修复的缺陷

**P7-51（政治 A3）首轮**：模型在回答中明确写“你给的材料与本题无关”，但 footer 仍把 p054/p076 列为来源。
根因：支持判定用了“基本内容/会制度”等泛化 4-gram。修复：过滤泛化短语，改为
“5-gram 且 coverage≥0.30 / 4-gram 且 coverage≥0.50 / coverage≥0.70”才判支持；其余进 E1 或不展示。

## 未完成

修复后 P7-51/P7-21 复跑时，浏览器消息捕获出现 send/stream 竞态（无 blocks、无标记），结果记 **INCONCLUSIVE**。
需补一次 A3 浏览器复验，确认：无答案 footer、仅“相关拓展”、AI 披露存在。

## 结论

E2E = **PARTIAL**：2 例 PASS、1 例缺陷已修复待复验、3 例首轮未捕获。
