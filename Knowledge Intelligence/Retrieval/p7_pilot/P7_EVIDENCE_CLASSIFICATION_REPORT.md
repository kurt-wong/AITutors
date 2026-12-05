# P7 证据分类报告

## 规则（确定性）

- 支持（E2/E3 候选）：5-gram 主题短语且 coverage≥0.30，或 4-gram 且 coverage≥0.50，或 coverage≥0.70；
  排除“基本内容/是什么/我国人民”等泛化短语；
- 相关拓展（E1）：同科、coverage≥0.12 但不满足支持；
- 其余：不展示；无可信来源时 AI 披露；
- E1 不进入 LLM 证据上下文，单独渲染“相关拓展（非答案依据）”。

## 60 条结果

`HAS_SUPPORT 44 / EXPANSION_ONLY 6 / NO_EVIDENCE 10`；跨学科泄漏 0；untrusted 0。

## A3 缺陷与修复

首轮把 p054/p076 误判为支持（泛化 4-gram）。修复后 A3 的“人民代表大会”类短语不在库中，
应只产生 E1；浏览器复验待补（INCONCLUSIVE）。
