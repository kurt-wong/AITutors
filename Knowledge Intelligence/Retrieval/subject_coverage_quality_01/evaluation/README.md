# 评估文件时间线

| 文件 | 状态 | 有正文样本 |
|---|---|---|
| retrieval_before_fix.json | 25 材料，修复前 | 91 |
| retrieval_after_fix.json | 恢复回退后 | 91 |
| retrieval_after_content.json | +9 份文言 docx | 94 |
| retrieval_after_english.json | +15 份褚老师语法 | 104 |
| retrieval_after_chinese.json | +72 份语文优先包 + 英语重评 | 107 |
| retrieval_baseline.json | 最近一次运行 | = after_chinese |

MRR 标准口径分母=有正文 gold 的问题数；`mrr_hit_only` 为旧“仅命中样本”口径。
