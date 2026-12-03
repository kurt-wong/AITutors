# AITUTORS-TEACHING-MATERIALS-PAPER-LIBRARY-MINIMAL-REAL-SAMPLE-01 — DSH 执行报告

- Task: `AITUTORS-TEACHING-MATERIALS-PAPER-LIBRARY-MINIMAL-REAL-SAMPLE-01`
- Executor: DSH
- Date: 2026-12-03
- MIMO independent review: PENDING
- Owner acceptance: PENDING
- Scope: one real teaching PDF, one complete chapter, minimal real closed loop
- Not done: RAG / Embedding / Vector DB / batch import / QCore questions / DeepTutor changes

## A. Paper Library

### A.1 调查结果（实际代码）

现有 `DeepTutor/deeptutor/services/paper_library.py` 已经有一套 **试卷 PDF 资产库**：

- PostgreSQL schema `aitutors_library`；
- `paper`：title/subject/exam_type/year/region/sha256/object_key/page_count；
- `paper_question_link`：paper → QCore question_id/revision；
- PDF 字节放 MinIO（`aitutors-papers`），元数据放 PostgreSQL。

它是**试卷**库，不是 Teaching Material 内容库；本轮**没有调用、修改或写入**它，也没有写 QCore/MinIO。原因是：

1. 本轮对象是教辅材料，不是正式试卷；
2. 向 DeepTutor 的 schema/MinIO 写数据会越过“DeepTutor 不修改”的边界；
3. 该库没有 material unit / page location / material type / KFC binding 模型。

现有 `Knowledge Intelligence/Teaching Materials/README.md` 与 `Knowledge Intelligence/Knowledge Canonical/contracts/material_node_binding.schema.json` 只定义了未来绑定契约，尚无实际 Teaching Material 实现。

### A.2 本轮新增（KI 内独立最小 Paper Library）

`Knowledge Intelligence/Teaching Materials/teaching_materials/paper_library.py`：

- `SourceDocument`：source id、title、subject、edition、原始文件路径、SHA-256、字节数、PDF 页数、选中 PDF 页范围、印刷页范围、章节；
- `register_pdf()`：校验 `%PDF-`、计算 SHA-256、读取真实页数、校验页范围；
- **不复制、不改写原始 PDF**；source of truth 仍是原始 PDF；
- `render_page_asset()`：只生成明确标注 `derived=true` 的页面渲染资产；
- `page_locator()`：PDF 页 / 印刷页 / source id / pdf hash。

### A.3 本轮复用与新增

| 项 | 结果 |
|---|---|
| 复用 | DeepTutor Paper Library 的 identity/hash 思路；KFC-0.1；无修改 |
| 复用 | 现有 Python/PyMuPDF 读取 PDF；KFC CanonicalStore |
| 新增 | KI 内 file-based Paper Library（source/page/asset locator） |
| 新增 | Teaching Material unit 模型、binding 模型、验证器、测试 |
| OCR | 复用现有 Preprocessing OCR 约定，但本机无 `OCR_API_TOKEN` / `~/.aitutors/ocr_token`；本轮最小补充使用 **Windows.Media.Ocr（zh-Hans-CN）**，300 dpi 灰度页，输出派生 OCR；原始 PDF 未改 |
| 未做 | 不改 Preprocessing OCR pipeline、不改 V0.1-usable、不写 Preprocessing dirty |

## B. Teaching Material

### B.1 Source identity

| 字段 | 值 |
|---|---|
| 文件 | `26版 化学 必刷题 狂K重点 （必修一）(1).pdf` |
| 路径 | `Knowledge Intelligence/tests/教辅书/26版 化学 必刷题 狂K重点 （必修一）(1).pdf` |
| source_document_id | `tm-src-c0cc8bdd7ca5d9ee` |
| PDF SHA-256 | `c0cc8bdd7ca5d9ee90fafe76d0ee784cedb7d6809f88599f26c9282113b733da` |
| 文件大小 | 159,197,381 bytes |
| PDF 总页数 | 66 |
| 选中页 | PDF 7–23 / 印刷 1–17（17 页） |
| 章节 | 第一章 物质及其变化 |
| 学科 | 化学 |
| 版本 | 26版 |
| source_truth | `original_pdf` |

该 PDF 是扫描图像型（PyMuPDF text layer 为空），因此文本是 **OCR 派生数据**；原始页面图像始终保留，任何 OCR 错误不覆盖 source truth。

### B.2 Material units

| 指标 | 数量 |
|---|---:|
| 页面 | 17（PDF 7–23，连续覆盖） |
| Material units | 27 |
| 来源页资产 | 4（p07/p10/p11/p22，均 150 dpi 派生 PNG） |
| 文本来源 | Windows OCR `zh-Hans-CN`，300 dpi |
| 页面覆盖 | PDF 7–23 / 印刷 1–17，无缺口 |

类型分布：

| 类型 | 数量 | 说明 |
|---|---:|---|
| explanation | 16 | 章节/知识点讲解 |
| example | 1 | 第22页 `《例` 例题 |
| solution | 2 | 第22页 `解析` + 第23页 `答案` |
| summary | 6 | 疑难突破/应试拓展/全章高难 |
| image | 1 | 第7页氧化物分类树状图 |
| table | 1 | 第10页几种分散系的比较 |
| method | 0 | `NOT_PRESENT_IN_SAMPLE`（本轮真实样本未识别出独立 method unit） |

example → solution 关系：

```text
tmu-...-p22-u024 (example)
  ├── tmu-...-p22-u025 (solution / 解析)
  └── tmu-...-p23-u026 (solution / 答案)
```

每个 unit 保存：

- `source_document_id`、`pdf_page_start/end`、`printed_page_start/end`；
- 逐行 `line_refs`（line_id/page/bbox）；
- 原文 OCR 文本、material type、bbox；
- image/table unit 的 `asset_ids`；
- `derived=true` / `text_origin=ocr:windows_media_ocr`。

### B.3 Asset traceability

4 个资产均记录：

- `pdf_page`、`source_document_id`、`pdf_sha256`；
- 渲染文件相对路径、文件 SHA-256、宽高、dpi；
- `derived=true`。

验证器逐一检查 **文件存在 + SHA-256 + 页范围 + source id**；4/4 通过。

### B.4 真实类型核验

- 文本：27 个 unit 均有真实 OCR 文本与 line refs，页码来自 PDF；
- 图片：第7页分类树作为 image unit，绑定 p07 资产；
- 表格：第10页比较表作为 table unit，绑定 p10 资产；
- 例题：第22页 `《例` unit；解析/答案各自独立 unit，并与例题建立 material-level 关系；
- 例题仅作为 Teaching Material / Example，**没有进入 QCore**。

## C. Knowledge Intelligence

### C.1 Binding

本轮从 27 个 unit 中选 8 个代表性 unit 做锚定式 KFC 绑定（每种真实类型优先，再补候选充分 unit）：

| 指标 | 数量 |
|---|---:|
| 绑定尝试 | 8 |
| `accepted` | 3 |
| `needs_review` | 5 |
| `candidate` | 0 |
| 绑定 KFC 节点 | image: 碱性氧化物/两性氧化物/酸性氧化物；example: 离子方程式；explanation: 同素异形体 |
| 跨学科节点 | 0 |
| 无逐字证据 accepted | 0 |

`needs_review` 原因：

- 表格式 unit 的候选节点不匹配（OCR 表格结构/候选不足）；
- 说明性 unit 只有标题 anchor，没有可支撑的正文 anchor；
- summary/solution 选中了标题或过短 anchor，按规则降级；
- 无候选节点时不强行映射。

### C.2 证据机制

优先复用 Anchored Evidence 思路：

```text
unit OCR text
  → 程序切分 anchor（id/text/start/end）
  → LLM 只选 anchor_id 与候选 node_id
  → 程序还原 quote = anchor 原文
  → 确定性检查：node 存在/同科、quote 逐字、unit hash、confidence
```

规则：标题/章节 heading/过短 anchor 不能支撑 accepted；无逐字证据或低置信度自动降级为 `needs_review`。**没有让 LLM 自由生成 evidence_quote。**

## D. 数据安全

| 对象 | before | after |
|---|---|---|
| QCore questions / revisions / instances | 175 / 193 / 175 | 175 / 193 / 175 |
| answer_rows / asset_refs / candidates | 375 / 424 / 193 | 375 / 424 / 193 |
| evidence_records / material_refs / state_history | 796 / 133 / 585 | 796 / 133 / 585 |
| published / unpublished | 169 / 6 | 169 / 6 |
| DeepTutor Attempt / Evidence / ErrorRecord | 9 / 9 / 2 | 9 / 9 / 2 |
| KFC-0.1 manifest SHA | `9cbc31c3…` | `9cbc31c3…` |
| V0.1-usable manifest SHA | `56076aee…` | `56076aee…` |
| Preprocessing tracked dirty | 8 | 8（未 stage） |

- 未写 QCore、未创建 Question/Revision/Answer、未改发布状态；
- 未修改 DeepTutor 代码/学生数据；
- 未修改 Preprocessing 原始知识基线或 dirty work；
- 未做 Embedding/Vector/RAG。

## E. Git

| 项 | 值 |
|---|---|
| 起始 HEAD | `a04f79b166b734c6042d03c14b0e47de3002efbf` |
| 起始 origin/main | `a04f79b166b734c6042d03c14b0e47de3002efbf` |
| 起始 ahead/behind | 0 / 0 |
| 本轮提交 | `a88aeb2d1 feat(knowledge): add Teaching Materials minimal real sample`（本地） |
| push | 未 push |
| working tree | 既有 dirty work（AGENTS.md、submodule 内容、root untracked）原样保留；本任务只精确 stage 新增文件 |

未执行 reset/clean/rebase/force push，未使用 `git add .`。

## F. 测试

| 测试 | 结果 |
|---|---|
| KI 全量（含 Teaching Materials 11 + 既有 anchor/v0.3/rulebook） | **50 passed** |
| KFC tests | 29 passed |
| QCore 映射/Student API（此前回归） | 18 passed |
| DeepTutor P1/P0 focused（此前回归） | 23 passed |
| TM 负向测试 | 通过：无 source/page、无 asset、无 evidence、无 node、hash mismatch 均拒绝 |

关键负向：

```text
unit 页超出 source PDF 页范围 → 拒绝
image unit 无 asset → 拒绝
accepted binding 无 quote → 拒绝
accepted binding quote 不在 unit 文本 → 拒绝
accepted binding 无 node → 拒绝
source PDF hash mismatch → 拒绝
```

未执行：全量 DeepTutor tests/api、前端 typecheck；本任务未改 DeepTutor 代码。

## G. 产物与哈希

| 文件 | SHA-256 |
|---|---|
| `v0.1/manifest.json` | `2998327a1d497dbc760fd343bca1d71f98f23781ee179a4993c1b3ee03c853d4` |
| `v0.1/source.json` | `dc6187b5023048eabbdd39f8fec76194af4b899779e4a5de0404b13e944e31fb` |
| `v0.1/pages.jsonl` | `eb690ce837e76ad053227edbd8e890b27dfeff8d70244723cf112e684ec5add3` |
| `v0.1/units.jsonl` | `d8fca2e4482aeab9e1b3eb9e199fe93c837c72d6085c429b9a195ca30be8e1b1` |
| `v0.1/assets.jsonl` | `d681c2214b5ab20c72e17820d2a0b326a79c41cfce97a74be8ab8429930e8e4e` |
| `v0.1/bindings.jsonl` | `51700761b23ea7d32be0b18ea1bcd2631fe60ba5dea96135ddae31d6d95ddab5` |
| `v0.1/validation.json` | `01346af25d2f529c95a1f637f6260dfc21ad787408960be5a653ae9b67e80295` |
| OCR payload | `a48d1966327fc12f00d26d0c31770c4f5672ed1a7ba68cb1d838e71b3f9cc9d8` |
| raw bindings | `013cfee1e5707262390c278fd1438b0b7e907e1c980da9298be7ff90179a7773` |

`v0.1/manifest.json`：`validation_status=passed`，`acceptance_status=minimal_sample_accepted`。

## 最终状态

```text
PAPER_LIBRARY_MINIMAL_REAL_SAMPLE    PASS
TEACHING_MATERIAL_STRUCTURE          PASS
SOURCE_TRACEABILITY                  PASS
KNOWLEDGE_BINDING                    PASS
QCORE_ISOLATION                      PASS
DATA_SAFETY                          PASS
REGRESSION                           PASS

DSH_EXECUTION                        COMPLETE
MIMO_REVIEW                          PENDING
OWNER_ACCEPTANCE                     PENDING
```

说明：

- `KNOWLEDGE_BINDING PASS` 指“绑定路径、证据逐字校验、无证据不 accepted”成立；3 accepted 是规则化结果，不是专家认证。
- 5 条 `needs_review` 保留为待复核，不为覆盖率强行映射。
- `method` 为 `NOT_PRESENT_IN_SAMPLE`，未人工制造。
- 原始教辅 PDF 未复制进 Git（159 MB），只保存路径/哈希/页范围；原始文件仍是 source of truth。
- 本轮只本地 commit，不 push；等待 MIMO 复核与 Owner 接受。
