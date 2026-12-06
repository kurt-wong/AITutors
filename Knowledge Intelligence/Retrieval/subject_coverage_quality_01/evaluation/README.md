# 评估文件时间线

| 文件 | 状态 | 样本/说明 |
|---|---|---|
| retrieval_before_fix.json | 修复前（25 材料） | 120 条，91 条有正文 |
| retrieval_after_fix.json | 恢复回退修复后 | 同一 120 条 |
| retrieval_after_content.json | 导入 9 份文言 docx 后 | 94 条有正文 |
| retrieval_after_english.json | 导入 15 份褚老师语法后 | 104 条有正文，英语 R@5 0.615 |
| retrieval_baseline.json | 最近一次运行副本 | 等于 after_english |

MRR 标准口径分母 = 有正文 gold 的问题数；`mrr_hit_only` 为旧“仅命中样本”口径。
