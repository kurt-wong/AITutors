# 代表性案例

## 修复受益
- Q002（语文）：病句辨析的常见方法是什么？ — RETRIEVAL_MISS_RANKED_WRONG，gold 页 [53, 54, 59]，修复后排名 None
- Q007（语文）：现代文阅读中标题有什么作用？ — RETRIEVAL_MISS_RANKED_WRONG，gold 页 [32, 35, 36]，修复后排名 None
- Q008（语文）：诗歌鉴赏如何分析意象？ — RETRIEVAL_MISS_RANKED_WRONG，gold 页 [76]，修复后排名 None
- Q009（语文）：语言运用得体要注意什么？ — RETRIEVAL_MISS_RANKED_WRONG，gold 页 [87, 91, 91]，修复后排名 None
- Q048（生物）：酶的特性有哪些？ — FIXED_BY_RELAXED_FALLBACK，gold 页 [25, 45, 50]，修复后排名 1
- Q068（物理）：电容的定义式是什么？ — FIXED_BY_RELAXED_FALLBACK，gold 页 [43, 44, 63]，修复后排名 1
- Q069（物理）：变压器的原理是什么？ — FIXED_BY_RELAXED_FALLBACK，gold 页 [57, 79, 9]，修复后排名 1
- Q070（物理）：核反应方程怎么写？ — RETRIEVAL_MISS_EMPTY_AFTER_GATE，gold 页 [4]，修复后排名 None
- Q081（英语）：名词复数的变化规则是什么？ — RETRIEVAL_MISS_EMPTY_AFTER_GATE，gold 页 [53, 4]，修复后排名 None
- Q082（英语）：冠词a和the的用法区别是什么？ — RETRIEVAL_MISS_EMPTY_AFTER_GATE，gold 页 [53]，修复后排名 None

## 浏览器端代表结果
- 数学：ANSWER_SUPPORTED（footer=True, E1=True）
- 物理：ANSWER_SUPPORTED（footer=True, E1=True）
- 化学：ANSWER_SUPPORTED（footer=True, E1=False）
- 生物：ANSWER_SUPPORTED（footer=True, E1=True）
- 英语：NO_TRUSTED_EVIDENCE（footer=False, E1=False）
- 语文：EXPANSION_ONLY（footer=False, E1=True）
- 政治：EXPANSION_ONLY（footer=False, E1=True）
- 历史：ANSWER_SUPPORTED（footer=True, E1=True）
- 地理：EXPANSION_ONLY（footer=False, E1=True）
