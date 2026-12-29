# B1 代码审计：正式导入链路与 `exam-import-manifest/1` 的真实差异

- 任务：`AITUTORS-GRADE10-QUESTION-IMPORT-ARCHITECTURE-RECOVERY-AND-DELIVERY-01`
- 审计对象（实际代码，不是历史文档）：
  - `Preprocessing/scripts/reslice_pipeline.py`
  - `Preprocessing/scripts/answer_binding.py`、`question_identity.py`
  - `Question Core/strict_adapter/generic_executor.py`
  - `Question Core/strict_adapter/mapper.py`
  - `Question Core/strict_adapter/extract.py`
  - `Question Core/strict_adapter/admission.py`、`ingest.py`
  - `Question Core/strict_adapter/student_api.py`
  - `Preprocessing/exam_import/`（本轮新增的简化适配器）
- 审计方式：直接阅读当前工作区代码与调用关系；未依据架构图或测试名称推断。

---

## 1. 正式链路（现状）

```
PDF
 └─ OCR（PaddleOCR-VL API，Preprocessing/ocr_service 与 scripts/pac_ocr_runner.py）
      ├─ <paper>.md                （带行号的 Markdown，图片引用/表格 HTML）
      ├─ <paper>.ocr_raw.jsonl     （元素级结构/坐标证据）
      └─ _imgs/                    （页面/题目图片）
           ↓
 reslice_pipeline.py（LLM 标注，MIMO 模型；PROMPT_VERSION=v4-g3-structure-20261116）
      ├─ <paper>.annotated.md      （锚点批注版）
      ├─ <paper>.manifest.json     （正式 Manifest：units + image_assets + 元数据）
      └─ <paper>.md                （切片展示视图）
           ↓
 strict_adapter.generic_executor.py
      ├─ 输入：paper_id / subject / manifest_path / source_md_path / source_pdf_path
      ├─ 校验输入哈希（manifest/md/pdf）
      ├─ mapper.map_unit(unit, MappingContext)
      ├─ admission.admit(mapping, ctx)   ← enforce_content_audit
      └─ ingest.persist_mapping(...)     ← Identity/Revision/State
           ↓
 QueryCore PostgreSQL（qcore_questions/revisions/instances/candidates/state_history）
           ↓
 strict_adapter.student_api.py（只读 Student API）
```

### 1.1 正式 Manifest 生成入口

- `Preprocessing/scripts/reslice_pipeline.py:2226 write_outputs()`。
- 输入：带行号的 OCR Markdown（行号即 Manifest 的 `stem_lines/options_lines/...`）。
- LLM prompt 输出结构：`reslice_pipeline.py:1397-1503`。
- Manifest 校验：`reslice_pipeline.py:1534 validate_manifest()`。
- 顶层字段（`write_outputs` 生成/透传）：
  ```
  source_file, model, annotation_meta{prompt_version, validation_issues, warnings,
  json_evidence, json_struct_verification, image_layout},
  units[], source_content_sha256, identity_version, sections,
  grade, subject, image_assets,
  original_file, original_sha256, ...
  ```
- `source_content_sha256` = 源 md 原始字节 SHA256（`reslice_pipeline.py:2262-2264`）。
- `image_assets` 由 `package_image_assets()`（`reslice_pipeline.py:2066`）生成：
  `src / 行号 / artifact_path / sha256`，并复制图片实体到产物目录。

### 1.2 正式 Manifest unit 字段（prompt 契约 + mapper 消费）

`units[]` 至少：

```
unit_id, unit_type, classification, section, printed_number, question_numbers,
original_question_type, stem_lines, options_lines, extra_lines,
materials[], sub_questions[], figures[], grouping_statements[],
answer_lines, answer_evidence{type,lines,value,shared},
answer_completeness, answers[], answer_conflicts[], explanation_lines
```

复合题还要求：

```
material_lines, questions_lines, sub_questions[]（小问实体+层级+区间+归属）
```

`original_question_type` 取值包含：
`single_choice|multiple_choice|fill_in|short_answer|essay|cloze|reading|grammar_fill|vocabulary_fill|seven_to_five|reading_expression|true_false`。

### 1.3 Strict Adapter 实际消费

- `generic_executor.py` 只接受：
  `paper_id, subject, manifest_path, source_md_path, source_pdf_path, annotated_md_path(可选)`。
- 哈希由入口重算，不信任外部声明；目标库名有保护名单。
- `mapper.map_unit()` 消费：
  - `stem_lines/options_lines/material_lines/questions_lines/answer_lines/explanation_lines` → 内容块；
  - `materials[]` → `Material`；
  - `sub_questions[]` → `QuestionBody` 父子树；
  - `answers[]` + `answer_evidence` → `TypedAnswer` 与证据；
  - `image_assets` + md 中的图片引用 → `Asset`（`extract.py` 解析 `![](…)` / `img_in_*`）；
  - `<table>…</table>` → `TableBlock`（`extract.py:75 parse_html_table`）。
- `admission.admit()` 强制 `enforce_content_audit`（A–H 规则），失败即拒绝。
- `ingest.persist_mapping()` 负责 identity anchor → Question/Revision/Instance/State，不做内容识别。

### 1.4 Asset / 展示

- `image_assets` 的 `artifact_path` 是图片实体交付位置；
- `student_api.py` 只读 Revision 内容并按 Asset allowlist 提供 URL；
- 图片引用来自 md 的图片标记，不是 DB 反推。

---

## 2. `exam-import-manifest/1`（本轮新适配器）与正式 Manifest 的差异

本轮 `Preprocessing/exam_import/` 生成的 `exam-import-manifest/1`：

```
schema, exam_id, subject, grade, year, exam_type, semester,
source{path,sha256,format}, source_structure, degraded,
canonical_text{path,sha256,lines}, exam_flags, answer_section, stats,
units[{unit_id, unit_type, question_numbers, printed_number,
       original_question_type, section, stem_lines, options_lines, questions_lines,
       material_lines, answer_lines, answers, answer_completeness, status, reasons}]
```

### 2.1 差异表

| 正式字段/能力 | `exam-import-manifest/1` | 影响 |
|---|---|---|
| `source_file`, `model`, `annotation_meta`, `prompt_version` | 缺失 | 无 LLM 标注 provenance |
| `source_content_sha256` | 有 `canonical_text.sha256`，但非正式字段 | 身份链不一致 |
| `identity_version`, `sections` | 缺失 | 身份版本/分节信息缺失 |
| `image_assets` | **无** | 图片/公式图无法进入 Asset 链 |
| md 图片引用 `![](asset_id)` / `img_in_*` | **无** | mapper 无图可映射 |
| `<table>` HTML | **无** | 表格题无法映射为 TableBlock |
| `materials[]` | 仅 `material_lines`（单区间） | 无法表达多材料/材料标题/嵌套 |
| `sub_questions[]` | 无（只按题号整题） | 复合题/小问/逐小问答案无法映射 |
| `figures[]`, `grouping_statements[]` | 无 | 图文归属/共享材料声明缺失 |
| `answer_evidence` 对象 | 只有 `answer_lines` | 答案表/解析型/共享答案无法表达 |
| `answers[]` 的 `sub_ref/slot_id/asset_ref/form/source_region` | 简化 | 多空/图片答案/小问绑定缺失 |
| `classification` | 无 | 题目结构分类证据缺失 |
| `extra_lines` | 无 | 漂移图/表无法表达 |
| `source_pdf_path` | DOCX 无 PDF | 正式 Adapter 入口要求 PDF |

### 2.2 结论

- `exam-import-manifest/1` **不是**正式 Preprocessing Manifest；它是本轮为快速闭环自建的简化生产前端。
- 它保留了 Candidate/Admission/State，但没有复用正式 Manifest → Mapper → Asset 链路。
- 因此 78,537 道历史题目应被标记为 `HISTORICAL_NONSTANDARD_MANIFEST`，不能伪装成正式 Manifest 产物。

---

## 3. DOC/DOCX 入口现状

- Preprocessing 的 OCR/Reslice 入口以 **PDF** 为输入；未发现 DOC/DOCX 处理入口。
- `original/高一` 的 DOCX 直接由本轮 `exam_import/extract.py` 用 `python-docx` 读取；DOC 先由 Word COM 转 DOCX。
- 这意味着 DOC/DOCX 目前**完全没有**进入正式 Preprocessing 链路，也没有正式 Manifest/Asset 产物。

---

## 4. 缺失能力清单与最小兼容扩展

### 4.1 已有能力（可直接复用）

| 能力 | 现有实现 |
|---|---|
| Manifest → Candidate/Revision | `strict_adapter.mapper` |
| 内容审计 | `content_audit.enforce_content_audit` |
| Admission/状态机 | `admission.admit` + `ingest.persist_mapping` |
| 图片 Asset | `image_assets` + `package_image_assets` + Student API |
| 表格 | `extract.parse_html_table` → `TableBlock` |
| 复合题/小问 | `sub_questions` 树 + mapper |
| 答案表/解析型答案 | `answer_evidence` + `answers[]` |
| LLM 标注 | `reslice_pipeline.py`（MIMO 模型） |

### 4.2 确实缺失（需最小扩展）

1. DOC/DOCX → 正式 Markdown：需生成带行号、`![](asset_id)`、`<table>` 的 md；
2. DOCX media / PDF 图像 → `_imgs/` + `image_assets`（sha256/页码/bbox/artifact_path）；
3. DOCX 表格 → HTML 表格 + `TableBlock`；
4. 复合题/小问结构 → `sub_questions[]` + 逐小问答案；
5. 答案表/解析型答案 → `answer_evidence`/`answers[]`；
6. DOCX 无 PDF → 需要派生 PDF（Word COM 导出）作为 `source_pdf_path`，并记录 `original_file/original_sha256` 指向 DOCX；
7. 正式 Manifest 顶层元数据（model/annotation_meta/source_content_sha256/identity_version/sections/grade/subject）。

### 4.3 最小兼容扩展设计（B2）

新增 **format-specific extractor**，输出**正式 Manifest 契约**：

```
DOCX/DOC/PDF
  → SourcePackage{
       source.md（行号、图片引用、HTML 表格）,
       _imgs/ + image_assets,
       source.pdf（DOCX 派生）,
       manifest.json（official schema）
    }
  → strict_adapter.generic_executor（现有入口）
  → mapper / admission / ingest / publish
```

约束：

- 不新增 Candidate/Admission；
- 不修改正式 Manifest 字段语义，只做向后兼容扩展（如 `extraction_meta`）；
- 图片/表格/复合题/答案表必须进入正式字段；
- 不能把 DOCX 直接转成“纯文本 Manifest”；
- LLM 可用于标注，但不得直接写 QCore；确定性结构也可作为标注来源，须在 `annotation_meta` 标明。

---

## 5. 审计结论

1. 正式生产链是 **OCR → reslice LLM Manifest → Strict Adapter → Mapper → Admission → QCore**。
2. 本轮历史数据走的是 **DOCX/PDF 文本 → 简化 Manifest → 自建 Candidate 构造 → 同一 Admission**。
3. 两者只共享后半段；Manifest/Mapper/Asset 前半段未复用。
4. DOC/DOCX 在正式链路中**没有入口**，这是既有架构的真实缺口，不是本轮才出现的。
5. 恢复架构的正确做法是补齐“格式提取器 → 正式 Manifest”，而不是继续扩展简化 Manifest。
6. 现有正式 Manifest 的字段、Mapper、Asset 能力足以表达图片、表格、材料、复合题、逐小问答案；缺口主要在提取器和 Manifest 生产器，不在 QCore 核心契约。
