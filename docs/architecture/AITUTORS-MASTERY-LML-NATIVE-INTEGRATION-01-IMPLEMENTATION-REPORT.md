# AITUTORS — MASTERY PATH × LML NATIVE INTEGRATION

- 日期：2026-12-09
- 状态：**OWNER ACCEPTED WITH DOCUMENTED LIMITATIONS**
- Git：DeepTutor **`7dab9a07a`**；Root 收口提交见最终答复；**未 push**

## 1. 已实现

### 1.1 LML 只读 Adapter

新增 `deeptutor/learning/lml.py`：

```text
available()
list_materials(subject, search, limit, offset)
material(material_id)
chapters(material_id)
units(material_id, chapter, unit_ids, limit, offset)
read_units(unit_ids)
search(query, subject, top_k)
validate_source(...)
```

- 直连 `learning_materials` schema；
- 只返回 `eligible = TRUE`；
- `LEARNING_MATERIAL_DB_URL` 缺失时 fail closed；
- 九科均可查询（化学/物理/生物/数学/历史/语文/英语/地理/政治）；
- 不写 LML，不建 KB，不建第二套数据库。

### 1.2 原生 `teaching_material` Source

- `TopicSourceKind.TEACHING_MATERIAL = "teaching_material"`
- `source_id = material_id`
- `metadata` 支持 `selection / chapter_keys / unit_ids / material_version / subject`
- 复用 `mastery_topic_sources`（kind TEXT + metadata_json，无 DDL）
- `_topic_sources()` 增加 material/unit/chapter 校验；跨 material、非 eligible、无效 chapter 拒绝。

### 1.3 Topic Materials + read_source

`build_topic_materials` 新增 `_load_teaching_material`：

- `selection=material`：整本，按章节分组、受现有 budget/40 章限制；
- `selection=chapters`：章节内 eligible Units；
- `selection=units`：精确 unit_ids；
- `sid = "lml:{material_id}:{unit_id}"`，保持 material_id 的前缀不被重复拼接；
- `TopicMaterial.metadata` 带 `material_id / unit_id / PDF页 / source_hash / quality_status`；
- `[Topic Materials]` manifest 行显示 material/unit/page/hash；
- `read_source` 返回单元正文与 citation metadata。

### 1.4 大纲 grounding

`topic_generation._ground_teaching_material_source`：

- 按选择范围读取 eligible Units；
- 生成 bounded excerpt（≤4,000 字符）；
- metadata 写入 `grounded_for_route / category / material_id / unit_ids / documents`；
- 失败标记 `unavailable_during_generation`，不伪造引用；
- `ground_topic_sources` 增加 teaching_material 分支；
- `_source_payload` 向模型提供 material_id/selection/unit_ids/material_version。

`mastery_build` 增加兜底：如果模型没有给某个知识点 `topic_source_ids`，自动绑定该主题的全部 `teaching_material` Source.id，避免“只在目标文字里写书名”。

### 1.5 API

新增/扩展：

```text
GET /api/dashboard/source-library/teaching-materials
GET /api/dashboard/source-library/teaching-materials/{material_id}/chapters
GET /api/dashboard/source-library/teaching-materials/{material_id}/units
PUT /api/mastery-paths/topics/{path_id}/sources
```

`PUT` 只更新 sources，不自动重建已有大纲。

### 1.6 前端

- `SourceLibrary` 增加 `teachingMaterials`
- `useTopicSourceLibrary` 支持 material → chapter → unit 懒加载
- `TopicWizardSteps` 增加“教辅库”tab
- 整本 / 章节 / Unit 三级选择；父子互斥；不要求手动勾 1,243 个 Unit
- 类型检查通过。

### 1.7 Lesson Evidence

`prepare_teaching_material_lesson`：

- 由 `topic_source_ids` 选择 LML Source；
- 读取 Unit，生成 `mode=teaching_material_text` 的 ready evidence；
- citation 含 `material_id / unit_id / page_start / page_end / source_hash / retrieval_method`；
- `validate_evidence` 校验 unit 存在、eligible、source_hash 未变；
- 不宣称读取 PDF 图像。

### 1.8 FTS Reader

`Knowledge Intelligence/Retrieval/indexer.py` 的 LML reader 现在**只产出 eligible/trusted Units**：

```text
LML total units = 9,723
eligible teaching_material = 5,048
```

已验证九科均进入 reader；不再把 non-eligible 写入检索语料。

### 1.9 普通 Chat LML 工具

`teaching_material_search` 已从 mastery-owned 注册移到 `knowledge` 模块的 built-in 注册，并加入 always-on 工具集：

```text
knowledge.json tools.teaching_material_search
tool_composition._ALWAYS_ON_TOOLS
```

Mastery 仍通过 `MASTERY_TOOL_NAMES` 自动挂载；普通 Chat 现在也能直接调用同一只读工具。未创建 LML KB。

## 2. 真实验证

### 2.5 真实 mastery turn trace（成功）

通过 WebSocket 启动真实 `mastery_path` outline turn（临时 topic，验证后已删除）：

```text
session = unified_1796789034401_4c749053
path    = topic_818f26665a124f4e96073472fc8c18d4

tool_call read_source                       ×3
tool_call teaching_material_search          ×1
tool_result [TM1] 2026高考化学... PDF页=270 unit=tmu-7c44ea4a-p270-u00
tool_call mastery_build
result: modules_added=5, knowledge_points_added=15
```

`mastery_topic_sources` / `mastery_paths` 实查：

```text
db modules/kps = 5 / 15
db topic_source_ids =
  [['source_c04ec008b35f42a68013234fe3ed8262'],
   ['source_c04ec008b35f42a68013234fe3ed8262'],
   ...]
```

关键点：

- Mastery 实际调用了 `read_source` 和 `teaching_material_search`；
- **未使用 `rag`**；
- 未创建 LML KB；
- `mastery_build` 生成 5 模块 / 15 知识点；
- 所有知识点的 `topic_source_ids` 都指向同一 LML `TopicSource.id`；
- 临时 topic/session 已删除。

### 2.1 Adapter / Topic Materials

真实 LML：

```text
material lm-c0cc8bdd7ca5d9ee
26版 化学 必刷题 狂K重点（必修一）
```

`build_topic_materials`：

```text
materials = 3
warnings = []
index = 3
source_meta = 3
first unit = tmu-7ca5d9ee-p07-img
PDF page = 7
```

manifest 行包含：

```text
material_id=lm-c0cc8bdd7ca5d9ee
unit_id=tmu-7ca5d9ee-p07-img
PDF页=7-7
hash=c0cc8bdd7ca5...
```

### 2.2 Source API

通过 HTTP 创建真实 teaching_material Topic：

```text
path_id = topic_54ff15614f8f4436a3552d3dd716b206
source.id = source_76d32078545f447c995154e2baee458d
source.kind = teaching_material
source.source_id = lm-c0cc8bdd7ca5d9ee
source.metadata.selection = material
```

验证后已删除该临时 topic。

### 2.3 Lesson Evidence

临时 store 实际生成：

```text
status = ready
mode = teaching_material_text
citations = 3
first citation:
  material_id=lm-c0cc8bdd7ca5d9ee
  unit_id=tmu-7ca5d9ee-p07-img
  page_start=7 page_end=7
  source_hash=c0cc8bdd7ca5d9ee...
  retrieval_method=lml_unit_read
```

### 2.4 测试

```text
pytest -q tests/test_lml_native.py \
  deeptutor/learning/tests/test_topic_materials.py \
  tests/capabilities/test_mastery_capability.py \
  tests/capabilities/test_mastery_loop_pipeline.py
113 passed

vitest run tests/learning-source-picker.spec.tsx \
  tests/learning-source-library-incremental.spec.tsx
5 passed

npm run typecheck
pass
```

非阻断备注：

- 同一 Mastery turn 中出现过一次额外的 `teaching_material_search` 调用；原生 `read_source` 和 `mastery_build` 主链路均已成功。
- MIMO 报告中提到的既有 assessment 测试失败不属于本次修改范围，本任务测试子集未包含该失败用例。
- 已有 Topic 的 Sources 编辑 API 已实现，前端入口尚未接。
- 无 chapter 元数据的资料暂时归入“未分章”。

## 3. 尚未完成

### 3.1 `.index` 已完成 LML 重建

- 已备份 `.index/rag.sqlite3`；
- 只替换 derived index 的 `teaching_material` 行，QCore/知识节点保持；
- manifest：

```text
knowledge_node = 118
qcore_question = 109,155
teaching_material = 5,048
unpublished_qcore = 0
```

- `Retrieval /retrieve` 已实际返回 `teaching_material`（化学“离子反应”）；
- 未引入 Embedding/Reranker/Judge。

### 3.2 Chapter 粒度

- 已使用 `material.chapter` 作为 Unit 章节为空时的 fallback；
- 仍有无 chapter 元数据的资料，会退化为“未分章”；
- 未修改 LML 数据，也未引入 PDF TOC 投影。

### 3.3 剩余工作

- 现有 topic 的 sources 编辑 API 已有，但前端入口尚未接入。

### 3.4 Git

- DeepTutor：`7dab9a07a`（本地 commit）
- Root：收口 commit 见最终答复（本地 commit）
- **未 push**；按 Owner 授权仅完成本地 Git 固化。

## 4. ID 对照

```text
Material identity:
  LML material_id = lm-...

Source row:
  TopicSource.id = source_...
  TopicSource.source_id = material_id
  metadata.material_id = material_id

Curriculum provenance:
  topic_source_ids = TopicSource.id
  (not material_id, not unit_id)

Unit citation:
  lesson_evidence.sources[].unit_id = tmu-...
  material_id = lm-...
```

## 5. 修改文件

```text
DeepTutor/deeptutor/learning/lml.py                         (new)
DeepTutor/deeptutor/learning/models.py
DeepTutor/deeptutor/learning/topic_materials.py
DeepTutor/deeptutor/learning/topic_generation.py
DeepTutor/deeptutor/learning/lesson_evidence.py
DeepTutor/deeptutor/capabilities/mastery/tools.py
DeepTutor/deeptutor/capabilities/mastery/loop.py
DeepTutor/deeptutor/api/routers/dashboard.py
DeepTutor/deeptutor/api/routers/mastery_path.py
DeepTutor/deeptutor/services/session/_turn_runtime_shared.py
DeepTutor/deeptutor/services/session/turns/executor.py
DeepTutor/deeptutor/tools/builtin/__init__.py
DeepTutor/tests/test_lml_native.py                          (new)
DeepTutor/web/hooks/useTopicSourceLibrary.ts
DeepTutor/web/components/space/learning/TopicWizardSteps.tsx
DeepTutor/web/lib/learning-api.ts
DeepTutor/web/tests/... (fixtures)
Knowledge Intelligence/Retrieval/indexer.py
```

## 6. 数据不变性

- QCore：228,506 Questions / 246,164 Revisions（未变）
- LML：141 Materials / 9,723 Units / 14,006 Chunks（只读）
- DeepTutor KB：未创建 LML KB 副本
- 测试临时 Topic 已删除
