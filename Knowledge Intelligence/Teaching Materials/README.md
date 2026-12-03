# Teaching Materials — TM-0.1 minimal real sample

本轮已在真实教辅 PDF 上建立最小闭环（不是 RAG、不是批量导入）：

```text
原始教辅 PDF（只读，不复制、不改写）
  → Paper Library source identity（路径 + SHA-256 + 页范围）
  → Windows OCR（扫描版 PDF 的派生文本）
  → 17 页 / 27 个 Teaching Material Unit
  → 6 类真实内容（explanation / example / solution / summary / image / table）
  → 4 个来源页资产 + KFC 锚定知识绑定（3 accepted / 5 needs_review）
  → 确定性验证 + 测试
```

- 样本：`tests/教辅书/26版 化学 必刷题 狂K重点 （必修一）(1).pdf`
- 章节：第一章 物质及其变化；PDF 7–23 页 / 印刷 1–17 页
- Source SHA-256：`c0cc8bdd7ca5d9ee90fafe76d0ee784cedb7d6809f88599f26c9282113b733da`
- 产物：`v0.1/`（source/pages/units/assets/bindings/validation/manifest）
- 结构契约：`contracts/material_unit.schema.json`、`contracts/knowledge_binding.schema.json`
- 边界：不写 QCore、不修改 KFC、不修改 DeepTutor、不做 Embedding/Vector/RAG。
- 状态：minimal real sample validated；MIMO/Owner 复核前不作为正式消费资产。
