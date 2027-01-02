# AGENTS.md — AITutors 项目基本规则与 Agent 入口

> 项目级长期规则，跨会话、跨 Agent 生效；修改需 Owner 明示。
> 状态：**ACTIVE — OWNER-APPROVED**
> 版本：2026-12-23 — 文档治理入口重整（AITUTORS-AUTHORITY-DOCUMENT-STRUCTURE-AND-GIT-BASELINE-01）
> 权威等级：Agent 基本规则与入口（AUTHORITATIVE）；具体规则以 `docs/` 下 Owner 批准的 11 份权威文档为准。
> 工程执行规范：`docs/engineering/ENGINEERING_WORKFLOW.md`
> 代码/数据基线：尚未最终确认（P0 快照；P2 未授权，未完成六维基线）。
> 本文件不复制权威文档全文；不得仅凭本文件替代对应权威文档。

## 1. 使用本文件与规则优先级

Owner 确认的权威层级（详见 `docs/authority/DOCUMENT_AUTHORITY_AND_CHANGE_POLICY.md`）：

1. **Owner Direct Instructions**（Owner 直接指令和明确裁决）；
2. **Owner-approved Charter + Decision Register**；
3. **`AGENTS.md`**（Agent 基本规则与执行入口）；
4. **Owner-approved Domain / Architecture / Data / Preprocessing / Operations Rules**；
5. **模块文档、开发规范和 Runbook**（包括 `docs/engineering/ENGINEERING_WORKFLOW.md`）；
6. **历史报告、审计报告、Agent Memory 和经验记录**（证据，不是当前规则）。

- Owner 直接指令优先；`AGENTS.md` 修改必须有 Owner 明确决策、范围和生效时间，不能被一般架构文档静默修改。
- 阅读顺序（本文件/当前任务 → Owner Charter/Decision Register → 相关权威文档 → Open Issues/History → 工程规范）不等于规则优先级。
- 现行文档冲突时，必须记录来源、日期和证据并提交 Owner 裁决；DSH/MIMO 不得自行选择版本。
- 历史报告可保留和引用关键证据，但不是当前规则。具体规则以对应权威文档为准；新增/修改规则需要 Owner 决策，而不是改本摘要。
- `ENGINEERING_WORKFLOW.md` 是工程执行规范，不是 Owner 决策文件；与权威文档冲突时以权威文档为准并记录冲突。

## 2. 项目定位与主要组件

AITutors 是本地/LAN AI 教学与学习系统，主要组件及边界：

- **QCore**：正式 Question / Revision / Instance、身份与 Occurrence、Admission、Review、Publication、答案/解析/证据和 Student API；**正式题目内容的唯一权威来源**。
- **Preprocessing**：多格式原始来源处理、OCR、语义理解与结构识别、Manifest、证据整理、确定性 Schema 校验和 Admission 前处理；不建立第二题库、不替源文纠错、不绕过 QCore Admission。
- **DeepTutor**：学生交互（认证、Chat、练习、Notebook、会话）及当前用户/学习数据（SQLite）；不得直接访问 QCore 数据库。
- **LML**：教学材料原件（MinIO）与隔离的 `learning_materials` 数据；与正式 QCore 数据分离。
- **Knowledge Intelligence / Retrieval**：知识底座、关系/映射与检索；不写入正式题目事实。
- **Teaching Script Compiler (TSC)**、**Assets / Runner / Gateway**：照片/题目处理编译、受控资源/沙箱和 LAN 网关；不成为第二个正式题目库或生产入口。

处理链路分层：原始来源文件（唯一事实源）→ PaddleOCR（识别与结构化表达，不决定题目业务结构）→ Preprocessing（语义识别与结构组织，不创造源事实）→ Manifest（结构声明 + 来源关联 + 缺失/冲突状态）→ Strict Adapter（确定性映射，不重新识别/切题/生成）→ QCore Admission（业务内容 + 块级来源引用，不存 OCR 原始 JSON、不维护溯源平台）；Provenance 保存文件级哈希、Run/版本与元素定位，不建独立数据库。

当前环境事实：**Windows 8668 是唯一正式生产入口**；**NAS P3 Candidate 保持 BLOCKED**；当前**代码基线仍未统一**，文档确认不等于代码/数据/运行基线确认。DeepTutor 当前 SQLite 用户/学习数据是受保护数据；QCore 统一学习数据是目标方向、尚未实现，任何迁移/覆盖/删除/结构变更需单独授权。P2/P3 及后续阶段以 Owner 单独授权为准；文档整理不构成后续阶段授权。

## 3. 角色、决策权与授权

- **Owner**：最终决策者；确认规则、授权高风险操作、最终验收和关闭。**DSH**：执行调查、实施、测试、自检、构建/部署（仅获授权时）和统一证据报告。**MIMO**：独立只读复核，直接检查最终工作树/拟提交内容并给 verdict，不修改文件、不提交/推送、不替代 Owner。**ChatGPT**：协助 Owner 整合报告和分析，不成为独立权威。
- 技术建议、MIMO 结论、ChatGPT 分析都不是 Owner 决策；只有记录到 `OWNER_DECISION_REGISTER.md` 的 Owner 批准内容才是决策。DSH 不得把中间状态报告为最终完成；验收需证据、MIMO 独立复核和 Owner 最终裁决。
- 授权只对明确范围有效；阶段授权不等于全项目授权。高风险操作（删除/移动/覆盖受保护资产、正式数据/数据库写入或迁移、生产配置/镜像/端口/服务、NAS 数据或部署、跨环境正式数据复制、系统级服务/防火墙、付费 LLM/OCR、改变题目语义或 Admission 规则等）必须获 Owner 明确授权。
- 诊断默认只读，修复需 Owner 任务指令；超范围必须停止并报告。完整停止条件见 `docs/authority/OWNER_CHARTER.md` §5。任何历史阶段的暂停/限制/未授权状态在 Owner 明确变更前继续有效。

## 4. 来源、数据与架构边界

- **原始来源文件是内容事实依据**：支持 PDF、DOC、DOCX、JPG、TIFF、BMP；JPG 可作为源页直接处理。源文件自身的错字、答案错误、选项错位、缺图、解析矛盾或内部冲突均按源事实保留；OCR/Manifest/Adapter 不得静默纠正、替换或删除。只修复数字化/传输失真，不修正源事实。
- **保留源错误 ≠ 数据库丢失错误**：选项、答案、解析及三者关联、来源定位应尽可能完整保留。**派生数据不得替代原件**：OCR/Markdown/JSON、Manifest、转换文件等不得覆盖、替代或删除原始来源。
- **Manifest 来源义务**：区分源文件原文（verbatim）、来源定位（page/region/栏位）、冲突状态、可确定映射和因源缺陷无法判定项（`NOT_OBSERVABLE`/`UNRESOLVED`）；禁止用一个来源覆盖另一个来源，冲突保留双份事实与定位。
- **QCore 是正式题目唯一事实来源**；DeepTutor/LML/Preprocessing 不得建立平行题库。**DeepTutor 不得直接访问 QCore 数据库**，只能通过 QCore Student API / QCore-owned internal API；Paper Library 必须经 QCore-owned API。
- **当前状态权威**：每题最新 `qcore_state_history` 快照才是当前状态；`qcore_revisions` 的创建时快照不是。未发布不等于审核端不可见；学生端按服务端发布/权限过滤。不得在 DB 手工补答案/改状态绕过上游修复；应修复对应层并重导受影响单元。
- **LML 与 QCore 分离**：原件在 MinIO，材料/Unit/Chunk 在隔离 `learning_materials` schema；不得混合正式 QCore 数据，默认不迁移/改名 LML 数据库。Windows 与 NAS 共用未来正式代码基线但数据库、对象存储、配置、凭据、测试数据独立；禁止未授权跨环境复制、合并、覆盖。
- **Source Element / OCR Run Identity 与 QCore Question Identity / Occurrence 是两个体系**：前者仅限封存 OCR Run 内（`source_document_id + page + element_ref`），优先 JSONL `block_id`，不得宣称 `block_order`/坐标/标签/内容哈希跨 Run 稳定；不建跨 Run 身份继承或独立 Provenance 数据库；引用失败显式 `provenance_missing`，禁止推断补齐。QCore 跨来源身份/出现关系不受单个 OCR Run 限制。
- 具体规则见 `docs/domain/DATA_AUTHORITY_AND_PROTECTION.md`、`docs/domain/QUESTION_DOMAIN_RULES.md`、`docs/architecture/ARCHITECTURE_OVERVIEW.md`。

## 5. 核心领域、Admission、Review 与 Publication 边界

- 每道 Question 必须同时满足四项：**内容完整、结构正确、内容忠实、来源可追溯**；数量一致不等于内容/结构一致，文件存在/哈希匹配/引用齐全不等于内容忠实，`resolved: true` 不是文件实际存在的证据。
- 验证分三层：**L1 完整性**（基础门槛）、**L2 源数据一致性**（当前最薄弱，优先补强）、**L3 Question 保真**。必须区分：OCR 准确性 ≠ 数据传递准确性；源数据存在 ≠ 归属正确；来源可追溯 ≠ 来源正确。
- 八项原则继续有效：原始来源事实源；OCR 双轨利用；最小源元素身份；Manifest 负责结构/来源；Adapter 确定性传递；QCore 保存完整业务内容、外部 Provenance 保存来源证据；验证升级至内容/结构/来源；人工校准服务自动化。
- 根因分类必须使用 `docs/preprocessing/PREPROCESSING_AND_ADMISSION_RULES.md` §3 的词表（如 `OCR_SOURCE_ERROR`、`MANIFEST_LLM_UNDERSTANDING`、`ADAPTER_FIELD_OMISSION`、`SOURCE_DOCUMENT_INTERNAL_CONFLICT`，完整词表见该处），不得把源缺陷误判为管线缺陷，不得为通过校验修改源内容、改题或排除题目。历史判例与详细根因定义保留在 Git 历史及历史/领域文档。
- **Question / Revision / Instance** 职责分离；`question_id`、`identity_fingerprint`、`content_hash` 分离。内容变化不自动改变逻辑身份；相同/相似不自动合并；Embedding/Lexical Similarity 仅用于召回。**Completeness / Review / Publication 三维独立**：`incomplete` 不得 `approved`；`approved` 不等于 `published`；`rejected` 不得 `published`；审批/发布绑定 `revision_id + content_hash`，新 Revision 不继承旧审批；同一 Question 同时至多一个当前发布版本。不得以删除数据实现审核可见性控制。
- **Composite**：标准 A（显式共享材料指令绑定多个指定题号/作答项）或标准 B（无显式指令但多个作答项真实共享同一材料/情境依赖）任一满足即为 Composite；单纯同页/多选项/多空格/多小问编号不足以证明；A 检查后无共享材料不能单独推导 B；标签与理由一致；一个 Composite 对应一个完整 Question，内部小问不拆成独立 Question。详细语义和已关闭的 983 分类结果见 `docs/domain/QUESTION_DOMAIN_RULES.md` §4，不在无关任务中重开。
- **Admission/Review**：LLM 负责语义理解/结构；确定性程序负责 Schema 校验/映射/Admission；Accepted Package 经确定性 Adapter/Importer 进入 QCore Admission。Importer 不得再次 OCR/切分/推断语义或题目关系；Adapter 不得绕过 QCore Admission 直接写正式状态；不得建立绕过既有 Schema 的平行入库通道。人工逐题审核不是普遍 Admission 前置，仅用于 QA/复杂/低置信调查或独立评估。
- **OCR_SOURCE_ERROR** 是独立 Admission 阻断：保留原始 OCR 证据、Manifest、Candidate、Revision，Admission pending，不发布、不补句、不替换/隐藏/重绘；OCR API 更新后从原始来源文件重新 OCR 并走完整处理/Admission。
- 防过度扩张：不建元素身份服务/跨 Run 身份继承/全量 MD↔JSON 映射/独立 Provenance 数据库；不把 OCR 原始 JSON 全量写入 QCore；不重写 R-02、不全量重构 Preprocessing/Manifest/Adapter；不改 QCore Schema/Student API/DeepTutor 业务，除非证据证明现有结构无法表达必要来源关系；不因孤立缺陷扩展为全量历史治理；不把逐题人工审核变成规模化生产永久门槛。
- 详细领域规则见 `docs/domain/QUESTION_DOMAIN_RULES.md`；处理/Manifest/Adapter/Admission 细则见 `docs/preprocessing/PREPROCESSING_AND_ADMISSION_RULES.md`。

## 6. 安全、保护与运行约束

以下资产受保护（RETAIN/PROTECTED），无明确 Owner 授权不得删除、移动、覆盖、重命名或迁移：Windows 正式 QCore/LML/DeepTutor 数据、MinIO 对象、正式配置/凭据/备份；`Preprocessing/original` 及全部唯一来源资料；DB6/9/29/31 等历史验收数据库和证据；498 条 T8 候选及来源；`.acceptance`、`.backups`、P1/P2/P3 回滚镜像、构建上下文和验收证据；来源不明/用途未确认资产（先保留登记，不得按体积、名称或未跟踪推断为垃圾）。

硬性禁止（除非 Owner 明确授权）：删除/覆盖原始资料、正式数据、回滚资产或历史证据；`docker compose down -v`；删除卷、MinIO 对象或 `.minio.sys`；修改 Windows 8668 生产启动/生产 Compose/Dockerfile/镜像/端口/服务；修改 NAS Compose/镜像/容器/运行配置或切换生产；直接改正式数据库/结构、迁移、发布/撤回题目、Identity Merge、绕过 QCore Admission/Student API；访问 NAS `/volume1/AITutor/` 之外、privileged/host network/Docker socket 边界绕过、挂载宿主根目录或其他共享目录；无预算/授权付费 LLM/OCR；测试账号/题目/材料/结果混入正式 QCore，或将测试 Admission 当作生产 Admission；secret/token 值写入仓库/日志/报告/聊天。

其他：`OCR_API_TOKEN` 只能从 Windows User 环境变量注入进程，不得使用 `ARCHIVE/Aitutors-preprocessing/data/.ocr_config` 旧 token；API 401 时先核查 process/User 环境差异，不得改用 Windows OCR 或本地 Paddle fallback。根目录清洁、临时/测试/清理规范和 Git 操作规范见 `docs/engineering/ENGINEERING_WORKFLOW.md`；未提交工作树和未跟踪文件受保护，不得以文档/清理/重试为由 reset/clean/覆盖。任何高风险或超范围操作必须停止并报告 Owner。

## 7. 任务执行、复核与报告

- 开工先读当前 Owner 任务指令、本文件、`OWNER_CHARTER.md`、`OWNER_DECISION_REGISTER.md`、相关权威文档及 Open Issues。
- 诊断/调查默认只读；仅明确授权范围实施；最小改动并保留证据、历史版本、回滚依据；不得把中间状态报告为最终完成。
- DSH 执行，MIMO 独立只读复核，Owner 最终裁决；DSH 不得以自检代替 MIMO、不得代签 MIMO 结论；MIMO 报告不是 Owner 裁决。
- 工程执行细则（Agent 职责/报告模板、Git/版本控制、测试与验收、数据/数据库、构建/部署、清理/资产处置、安全/secret、项目记忆、根目录清洁）统一以 `docs/engineering/ENGINEERING_WORKFLOW.md` 为准。
- 项目记忆是索引/经验，不是事实源：开工读 `.agents/memory/MEMORY.md`，收尾按 `.agents/memory/README.md` 整理；与权威文档冲突时以权威文档为准。所有 AITutor 工程任务还必须执行 §7.1 的工程记忆强制入口；工程记忆读取是强制前置条件，不是可选建议。
- 未获授权不得启动后续阶段（包括 P2 及 P3–P8）；文档确认不构成阶段授权、代码基线确认或生产切换。

### 7.1 工程记忆强制入口（DSH 与 MIMO）

**优先级**：当前 Owner 任务指令 > Owner-approved Charter/Decision Register > 本文件 > Owner-approved domain/architecture/data/preprocessing/operations rules > `docs/engineering/ENGINEERING_WORKFLOW.md` > 工程记忆索引/历史证据。历史报告是证据，不是当前规则；工程记忆不是事实源。

**DSH 开工（必须先于设计/实施）**

1. 读取本 `AGENTS.md`，再读 `.agents/memory/ENGINEERING-MEMORY-INDEX.md`；如索引缺失/读取失败，暂停并报告，不得静默跳过。
2. 执行：
   `python scripts/engineering-memory/memory_tool.py context --task "<任务名称和目标>" --keywords "<技术/模块/历史 Task ID/问题编号>" --out artifacts/ENGINEERING-CONTEXT-MANIFEST.md`。
3. 检查 Manifest 是否覆盖：相关架构决策、历史已完成成果、既有代码/补丁、历史问题和修复、相关回归测试、当前集成状态、禁止操作与生产边界；同时确认历史成果与 EM 问题都被检索到。
4. 设计/编码前先核对既有实现和历史决策；可复用则优先复用，不重写。历史已有调查结论不得重新包装成新发现。提出新增实现前必须说明既有方案为什么不能满足当前需求。
5. 在实施前执行 `python scripts/engineering-memory/memory_tool.py gate --manifest artifacts/ENGINEERING-CONTEXT-MANIFEST.md`；无 Manifest、gate 失败、工具失败或上下文异常时，暂停实施并报告，不得用自行编写的摘要冒充正式检索。
6. 不得把隔离 Workspace、未提交补丁或仅设计记录描述为主线已集成；不得把 `UNKNOWN`、未验证或仅设计记录描述为已完成。证据不足时保留 `UNKNOWN`/`NOT_INTEGRATED`。
7. 实施中遵守当前任务授权范围；不得擅自修改生产数据、执行生产切换、commit/push/reset/clean/stash、部署或清理受保护资源；发现超范围问题只登记/报告，不擅自扩展任务。
8. 明显与 AITutor 无关的任务，只有工具返回 `NO RELEVANT HISTORICAL ISSUE` 并记录后才可跳过本入口；不得由 Agent 自行随意判断跳过。

**DSH 收尾**

1. 更新 `.agents/memory/ENGINEERING-MEMORY-INDEX.md`：本轮新决策、已完成成果/修复、Commit/Workspace、验证证据、MIMO 结论、集成状态、未解决问题及后续约束；普通代码修改不新增治理报告。
2. 历史问题复发只更新原 `EM-###` 的 Regression/证据，不新建重复 ID；新问题才分配下一个唯一 ID。
3. 关键成果必须能通过既有工程记忆入口检索（Task ID、模块/技术名、EM ID）；不得只写入聊天或旧 Workspace。

**MIMO 独立审查（只读）**

1. 审查前必须独立读取本 `AGENTS.md` 和 `.agents/memory/ENGINEERING-MEMORY-INDEX.md`，独立执行或核实 `memory_tool.py context`（或等价检索）；不得只依赖 DSH 提供的 Context Manifest 或历史恢复报告。
2. 必须核查：DSH 是否继承相关历史架构决策；是否遗漏既有代码/能力；是否重复调查已有结论；是否重复开发已有功能；是否违反历史接口/数据边界；是否混淆主线、隔离、未提交补丁和设计记录；是否把历史验证错误扩大到当前环境；是否更新了本轮新成果/问题。
3. 如 DSH 未执行工程记忆检索：列为流程缺陷；如影响实现正确性，阻止 PASS。如工程记忆遗漏重要历史成果：指出具体遗漏和原始证据，核实是否导致重复开发或违反既有决策。
4. MIMO 保持独立、只读，不修改业务代码、不替 DSH 实施、不修改事实记录；MIMO 结论不是 Owner 决策，也不得由 DSH 代签。

## 8. 权威文档索引

以下 11 份为 2026-12-23 Owner 批准（OD-24）的核心权威文档；`ENGINEERING_WORKFLOW.md` 为工程执行规范，不是 Owner 决策文件：

- `docs/authority/OWNER_CHARTER.md` — 项目目标、角色、原则、环境姿态、授权/停止条件、规则层级。
- `docs/authority/OWNER_DECISION_REGISTER.md` — Owner 决策 ID/来源/状态/实施记录/冲突。
- `docs/authority/DOCUMENT_AUTHORITY_AND_CHANGE_POLICY.md` — 文档权威层级、元数据/变更规则、冲突与替代。
- `docs/architecture/ARCHITECTURE_OVERVIEW.md` — 组件、调用方向、数据边界、当前实现与目标。
- `docs/domain/QUESTION_DOMAIN_RULES.md` — 领域实体/身份/状态/Composite/答案/证据/可见性/API。
- `docs/domain/DATA_AUTHORITY_AND_PROTECTION.md` — 数据权威、环境/测试隔离、保护与备份基线。
- `docs/preprocessing/PREPROCESSING_AND_ADMISSION_RULES.md` — 多格式来源、OCR、Manifest、Adapter/Admission、幂等。
- `docs/operations/RUNTIME_AND_DEPLOYMENT_OVERVIEW.md` — Windows/NAS 运行角色、服务拓扑、构建/部署与缺口。
- `docs/operations/ENVIRONMENT_BASELINE.md` — P0 运行/数据/契约/知识基线种子；非最终六维基线；P2 未授权。
- `docs/history/HISTORICAL_RECORD_INDEX.md` — 历史资料导航、里程碑、决策/冲突追溯与覆盖缺口。
- `docs/history/OPEN_ISSUES_REGISTER.md` — 未解决事项、优先级/依赖和 P3/清理/验收限制。
- `docs/engineering/ENGINEERING_WORKFLOW.md` — 工程执行规范（Git、测试、数据、构建/部署、清理、报告、安全、记忆、根目录）。

上述详细规则优先于本摘要；文档状态和 Owner 确认以文档头部/Decision Register 为准，未决事项见 `OPEN_ISSUES_REGISTER.md`。历史版本和旧 AGENTS.md 的详细案例表、已知事实基线及变更记录保留于 Git 历史与历史/领域文档，不得以清理为名删除。

## 9. 维护

- 本文件保持简洁，只承载基本规则与入口，不重复完整权威文档；新增/修改具体规则应更新对应权威文档并按 `DOCUMENT_AUTHORITY_AND_CHANGE_POLICY.md` 获 Owner 批准。
- 每次 `AGENTS.md` 修改必须记录 Owner 决策、范围和生效时间；不得通过一般架构文档间接/静默修改硬规则。
- 旧版 AGENTS.md（2026-12-23 重整前）§1–§9 保留在 Git 历史；旧章节引用对应：§1–§3→本文件 §4–§5，§4→历史，§5/§5.1→§6，§6.1–§6.9→§5，§7→§7，§8→历史，§9→§6。
