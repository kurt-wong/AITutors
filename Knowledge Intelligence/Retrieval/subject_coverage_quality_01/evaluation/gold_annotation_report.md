# Gold 标注报告（120 条）

- 方法：每条问题给出 2–4 个**主题锚点**，在全部 eligible 单元正文中做子串匹配（不经过 FTS、不使用 Unit 标题），
  命中正文即为 gold；`evidence_grade = E3`（存在 ≥200 字的正文）否则 E2；无命中为 NO_EVIDENCE。
- 结果：120 条中 29 条 NO_EVIDENCE（资料库确实无正文），其余 91 条有正文 gold。
- `gold_source_ids` / `gold_pages` / `supporting_quotes` 均来自真实 corpus 单元；每次检索只与该 gold 比较。
- 局限（如实标注）：`annotation_status = AUTO_CONTENT_MATCH_NEEDS_MIMO`；锚点匹配可能高估“完整支持”，
  因此本报告不宣称 E3 语义正确率，只用其衡量**检索召回**。人工/MIMO 抽查是必要的。
