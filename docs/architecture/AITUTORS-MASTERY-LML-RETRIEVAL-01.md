# MASTERY PATH × LEARNING MATERIAL LIBRARY — RETRIEVAL BRIDGE

- 日期：2026-12-09
- 状态：**IMPLEMENTED / TOOL + PROMPT + STARTUP WIRING**
- 范围：所有学科，不只化学。

## 1. 背景

After the test learning-data cleanup, the mastery outline had only a `goal`
topic source (`topic_source_ids=[]`). The LML held 141 materials / 9,723 units /
14,006 chunks (5,048 eligible units; chemistry 1,243 eligible), but mastery
could not reach it:

- `mastery_topic_sources` only `goal`;
- DeepTutor KB config `knowledge_bases: {}`;
- `rag` requires an explicit `kb_name`;
- the derived retrieval index contained 27 old TM units, not LML;
- no `rag` / `read_source` tool call occurred in the outline turn.

## 2. What changed

### New read-only tool

`deeptutor/tools/teaching_material.py` → `TeachingMaterialSearchTool`

- name: `teaching_material_search`
- parameters: `query` (required), `subject` (optional), `top_k` (1–8)
- searches PostgreSQL schema `learning_materials` (all subjects)
- only `material_unit.eligible = TRUE`
- returns exact `material/unit/PDF page` citations `[TM#]`
- read-only; no QCore writes, no LML writes

### Mastery integration

- `deeptutor/modules/manifests/mastery.json`:
  - tool registered;
  - listed in `tools_used`.
- `deeptutor/capabilities/mastery/tools.py`:
  - added to `MASTERY_TOOL_NAMES` → auto-mounted in every mastery turn.
- `deeptutor/capabilities/mastery/pipeline.py`:
  - every mastery mode gets a prompt block requiring
    `teaching_material_search` when `[Topic Materials]` is empty or does not
    cover the subject knowledge points;
  - citations must be `[TM#]` with book/PDF page; no memory-only outline.

### Startup wiring

`Infrastructure/scripts/start-aitutors-lan.ps1` builds
`LEARNING_MATERIAL_DB_URL` in the DeepTutor process environment from the local
`Infrastructure/.env` (password never printed/committed) and targets
`qcore_dev_test`.

## 3. Verified searches

Direct tool execution against the real LML:

| 学科 | Query | Hits | First citation |
|---|---|---|---:|
| 化学 | 物质的分类 胶体 | 2 | 2025版 高中知识清单 化学 必修第一册 第一章… PDF 24 |
| 物理 | 牛顿第二定律 | 2 | 2025版 高中知识清单 物理… PDF 7 |
| 生物 | 细胞呼吸 | 2 | 2025版 高中知识清单 生物… PDF 86 |
| 数学 | 三角函数 | 2 | 高中数学【58讲大招390例】解析版 PDF 5 |
| 历史 | 工业革命 | 2 | 高中历史通关宝典 重要考点图解 PDF 39 |

Tool tests: `tests/test_teaching_material_tool.py` → **2 passed**.
Registry/mount checks: tool registered and in `MASTERY_TOOL_NAMES`.

## 4. Important behavior

- New mastery turns get the tool and the prompt block automatically.
- Existing topics do not retroactively gain `mastery_topic_sources`; the model
  can still call the tool in outline/study/review. To make the current path use
  books, start/rebuild the outline after this change, or ask the tutor to
  consult the teaching-material library.
- The tool is evidence-first: no hit → the model must say evidence is
  insufficient, not invent page/content.

## 5. Scope limits

- Only `eligible` LML units are returned; `needs_review` and
  `ocr_unverified` units remain excluded.
- The tool searches units, not arbitrary PDF pages; citations point to the
  unit’s PDF page span.
- No automatic topic-source backfill was added; this avoids silently changing
  existing paths.
