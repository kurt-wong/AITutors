# AITutors 项目记忆

> 定位：跨会话的**经验与索引**，不是事实源。
> 与 `AGENTS.md` 冲突时以 `AGENTS.md` 为准；涉及试卷内容时以原始 PDF 为准。
> 维护协议见同目录 `README.md`。最后整理：2026-12-25（真实学习接续与历史状态恢复）。

## 1. 开工先读

- 硬规则：`AGENTS.md`（P0 原则、根因词表、四层职责、禁止清单）
- 入口：`Preprocessing/`、`Question Core/`、`DeepTutor/`、`runs/`（运行产物，不入库）
- 当前状态：以最新 run 的 gate/状态文件为准，不要凭记忆判断“已修好”

## 2. 环境事实（本机；变了就改）

| 事实 | 值 | 验证时间 |
|---|---|---|
| Harness | DSH Desktop 0.2，profile `web` | 2026-11-30 |
| `dsh` CLI | 不在 PATH（桌面版内置） | 2026-11-30 |
| Bun | 未安装 | 2026-11-30 |
| uv | 0.11.24 | 2026-11-30 |
| Python | 3.12 | 2026-11-30 |
| 沙箱 | workspace-write；写用户目录需单次提权 | 2026-11-30 |
| 会话存储 | `~/.dsh/sessions`，zstd，约 214MB / 52 个会话 | 2026-11-30 |
| pytest 临时目录 | `runs/_pytest_tmp`，部分目录 ACL 拒绝访问 | 2026-11-30 |

## 3. 架构决策

| 日期 | 决策 | 理由 | 证据 |
|---|---|---|---|
| 2026-11-30 | 记忆分三层：`notes.md`（会话草稿）→ `checkpoints/`（会话状态）→ `MEMORY.md`（跨会话稳定知识） | 每轮重写 MEMORY.md 会噪声膨胀；只提升跨会话稳定的条目 | `.agents/memory/README.md` |
| 2026-11-30 | 主 agent 只写 `notes.md`；`MEMORY.md` 只由收尾整理写入 | 单写者不变式，避免边干活边改记忆导致不一致 | 同上（参考 MiMo Code 的 writer 机制） |
| 2026-12-02 | Owner 方向：RAG/NLP 是实现手段而非完整方案；先整合 Knowledge Foundation 语义底座并校准题目—知识映射，再教辅入库/混合 RAG，最后接通学习证据分析；知识图谱现阶段不引入 Neo4j，正式关系仍用 PostgreSQL | 避免“先建 RAG、后补知识”导致检索到资料但不知道考什么/弱在哪 | Owner 2026-12-02 信息同步；相关项目仍 DEFERRED |
| 2026-12-04 | 真实教辅资料库 P1：MinIO 存原始 PDF，隔离 `qcore_dev_test.learning_materials` 存 material/unit/chunk；来源身份带书名/章节/PDF页；不写生产 QCore | 证明真实教辅可进学生证据链，且不污染正式题库 | `docs/architecture/AITUTORS-LEARNING-MATERIAL-LIBRARY-P1-END-TO-END-INTEGRATION-01.md` |

## 4. 已验证的技术事实

- `Question Core` 的 run 产物在 `runs/<run-id>/`；判断是否发布看 `qcore_state_history` 最新快照，不看 revision 快照列。—— 证据：`AGENTS.md` §6.9
- MD 双轨：导入读 R1 封存副本，manifest 生成读 `Ocr-markdown` 工作副本；两轨人工同步、无自动校验。—— 证据：`AGENTS.md` §6.7
- `resolved: true` 不是文件存在的证据；asset 可能“生成时有效、当前不可达”。—— 证据：`AGENTS.md` §6.6/§6.7
- `qcore_six_subject_accept_01`（2026-12-02 实测）：175 questions / 193 revisions / 175 instances；最新状态 169 published、6 unpublished。题型：single 70、short 43、multi 22、fill 13、reading 11、essay 4、grammar 2、cloze 2、seven_to_five 2。—— 证据：psycopg2 直查 + `docs/architecture/AITUTORS-REAL-LEARNING-LOOP-P1-01.md`
- 知识映射产物 `Question Core/data/knowledge_map/question_knowledge_v1.jsonl` 169 行：162 已映射、7 `no_match`；角色 primary 162 / secondary 144 / supporting 133；映射为词法候选（confidence 0.5–0.7）。—— 证据：同报告
- P1 学习闭环：文本/拍照作答经 `practice.py` 重新读取 QCore → `paper_grading` 判分 → `QcLearningStore` 写原生 `LearningProgress`；主观/不可判题以 `ungraded` 留痕，不建 ErrorRecord、不更新 SRS。—— 证据：`AITUTORS-REAL-LEARNING-LOOP-P1-01.md`
- 拍照作答原图保存在 `<DEEPTUTOR_HOME>/data/answer_photos/`，`visual_context` 记录 `image_path/image_sha256/ocr_engine`。—— 证据：同上 + `tests/api/test_qc_text_learning.py`
- TSC `/api/search/photo` 依赖外部 PaddleOCR-VL 服务与本地代理；实测单题 OCR 约 10–100 秒。—— 证据：P1 E2E `runs/p1_e2e/`、`runs/tmp/tsc_photo_resp.json`
- `AITUTORS-REAL-LEARNING-LOOP-P1-01` 于 2026-12-02 通过 MIMO 独立复核与 Owner 验收（P1 ACCEPTED / MIMO PASS / KNOWLEDGE_MAPPING PARTIAL）。P1 成果已 push：Root `312646583`、DeepTutor `d864ff8bf`（各 0/0）；Preprocessing 仍为 `3a5e822` 未动。—— 证据：`AITUTORS-KNOWLEDGE-FOUNDATION-UNIFICATION-AND-P1-SOLIDIFICATION-01.md`
- `V0.1-usable` 基线已核验：Manifest SHA-256 `56076aee5556b3dcdc4dc5d4c3e9e4a3597ce306481333c43d92d4a4df4598ea`；7,230 nodes / 12,744 contents / 5,056 relations（source 4,758 / derived 298 / prerequisite 90）/ 3,210 quarantine / 9 课织文件；全部输出文件哈希与行数匹配。Manifest 状态文本仍为 `closure_completed_pending_mimo`（生成早于 MIMO 关闭，未重写），MIMO 关闭报告为 PASS。—— 证据：同报告 §3
- 历史数字口径：`4,829` = legacy 节点对齐行（`05_legacy_alignment/legacy_node_alignment.jsonl`，exact 71/containment 1,622/unmatched 3,136），不是 V0.1-usable 节点数；`4,355/0` 是 2026-11-27 候选阶段；`6,629/6,354` 是 v0.1_chapter 中间管线；`57/36` 映射与 `4,584` edges 未在当前 checkout 找到，不作为当前口径。—— 证据：同报告 §3.3
- 统一知识语义层 `Knowledge Intelligence/Knowledge Canonical/`（KFC-0.1）：只读覆盖 7,230 节点/5,056 关系；节点 ID 复用基线、状态不升级、quarantine 排除；QCore 283/283 映射节点可解析；`children/parents` 默认只用 source_evidence 结构关系。—— 证据：该目录 manifest、29 passed
- V0.1-usable 已纳入 Preprocessing Git：commit `5c3f4d3`，428 files / 73,561,701 bytes，Manifest SHA 不变；`.gitattributes` 对 `knowledge_foundation/v0.1_usable/**` 设 `-text` 以保 CRLF 字节。—— 证据：Preprocessing commit
- Knowledge Intelligence（2026-12-03）：`Knowledge Relations/v0.2` = KR-0.2（90 条：10 accepted prerequisite / 62 accepted related / 18 needs_review；DAG 0 环；10 path_eligible）；`Question Mapping/v0.2` = QKM-0.2（169 题：144 rule_accepted / 24 needs_review / 1 no_match；roles primary 129 / secondary 115 / supporting 78）。本地模型 `qwythos-9b:latest` digest `771170c6…`；Rulebook/Prompt/输入输出哈希均在 manifest。—— 证据：`AITUTORS-KNOWLEDGE-INTELLIGENCE-FOUNDATION-AND-RULED-MAPPING-01.md`
- 生产 Rulebook：`KR-RULEBOOK-0.2`、`QKM-RULEBOOK-0.2`；方向固定 `source→target = source 是 target 前置`；`rule_accepted` 仅是规则化接受，不是专家认证；证据引文必须逐字，否则降级 needs_review。—— 证据：rulebooks + validation tests
- Teaching Materials 最小真实样本 TM-0.1：化学必修一第一章（PDF 7–23/印刷 1–17）→ 17 pages / 27 units（explanation16/example1/solution2/summary6/image1/table1）+ 4 page assets + 8 KFC bindings（3 accepted/5 needs_review）。原始 PDF `c0cc8bdd…733da` 只读；Windows OCR 为派生。DeepTutor 既有 Paper Library 是试卷库，未写入。—— 证据：`AITUTORS-TEACHING-MATERIALS-PAPER-LIBRARY-MINIMAL-REAL-SAMPLE-01.md`
- 教辅资料库 P1（2026-12-04 Owner ACCEPTED / MIMO PASS）：material `lm-c0cc8bdd7ca5d9ee`；PDF SHA `c0cc8bdd…733da`、159,197,381 B、66 页、选 PDF 7–23；MinIO `aitutors-learning-materials/materials/lm-c0cc8bdd7ca5d9ee/original.pdf`；隔离 PG `qcore_dev_test.learning_materials` 1 material/27 unit/27 chunk（3 accepted / 24 needs_review）；生产 QCore DELTA 0。—— 证据：`AITUTORS-LEARNING-MATERIAL-LIBRARY-P1-END-TO-END-INTEGRATION-01.md` + `Knowledge Intelligence/Retrieval/learning_material_*.json`
- 扫描教辅 PDF 无嵌入文本层，页码靠 TM-0.1 OCR/line_refs + 原页渲染核对；学生端来源 footer 带书名/章节/unit/PDF页。—— 证据：`learning_material_page_checks.json`；`DeepTutor/runs/learning_material_pdf_page_7.png`、`_page_22.png`
- 教辅负向查询需 `STOP_TERMS` 过滤通用词（化学/高中/如何等）；teaching-only 负向应 0 来源且不生成 footer。—— 证据：`Knowledge Intelligence/Retrieval/service.py`、`learning_material_negative.json`、`fbf18c86e`
- P1 Git：Root `fbf18c86e`（origin 同，0/0 于验收时）；DeepTutor `68d9c5e74`（root gitlink 同）；验收记录 docs-only `806b3ea76` 因代理不可达尚未 push。—— 证据：报告 §8/§11
- 教辅资料库 P3（2026-12-04 final closure，待 MIMO/Owner）：MIMO REVOKE_TRUST p30/p33 已落库，扫描 trusted=0、全库 eligible=100；C/H 真实重跑，H strict 明确证据不足；P3-20 查明实际 OCR 是 Windows OCR（非 PaddleOCR-VL，Paddle NOT_REPRODUCIBLE），p30 reading-order、p33 公式识别、mapping printed_page 错误已修。Root `75567c7`、DeepTutor `b474be4b`，ahead 9 未 push。—— 证据：P3 报告 §14 + `Retrieval/p3_*.json`
- KR-0.3/QKM-0.3 锚定式证据增量（2026-12-03）：只重审 43 条 v0.2 未通过记录；模型只选 anchor id、程序还原逐字引文。KR-0.3 = 7 accepted prereq / 3 related / 8 needs_review；QKM-0.3 = 22 accepted / 2 needs_review / 1 no_match；合计 32 accepted。旧 v0.2 逐字节未变；Root 提交 `45359b8c8`、`a04f79b16` 本地未 push。—— 证据：`AITUTORS-KR-QKM-ANCHORED-EVIDENCE-QUALITY-IMPROVEMENT-01.md`
- Notebook 投影同步（2026-12-16，MIMO PASS / Owner `ACCEPTED WITH DOCUMENTED LIMITATIONS`）：权威源为 `mastery_paths` 的 `student-papers` `state_json`；`StudentPaperStore(notebook_store=...)` 在 record_paper / resolve_paper / grade_pending / apply_visual_result 写后自动同步，`sync-notebook --user <id>` 幂等恢复；投影以 `assessment_status` 为准（非 graded 一律 ungraded），`practice_capture_update` 在 correct/ungraded/voided 时回落 `is_mistake=0`；live 834 条投影与权威零差异（仅修正 id=2691 旧答案/置信度），权威记录与 QCore 未变。—— 证据：`docs/reports/jojo_notebook_production_sync_integrity_fix_01/REPORT.md`、`Question Core/runs/jojo_notebook_production_sync_integrity_fix_01/`

## 5. 坑与反模式

- 不要把 `resolved: true` 当成文件存在证据（见 `AGENTS.md` §6.6）。
- 不要用记忆里的结论替代原始 PDF 核对；记忆条目必须带证据路径。
- 不要在 `D:\Project` 根目录写运行产物（`D:\Project\AGENTS.md`）。
- 不要把 `session checkpoint` 或记忆摘要当作 Admission 依据；Admission 只看证据与状态。
- DSH Windows 沙箱下：`Get-NetTCPConnection` 恒为空；Python 创建的临时目录/运行目录（pytest `--basetemp`、DT `data/user/logs`）会带仅所有者 ACL，连创建进程也可能无法写入。`pytest` 与运行时启动应使用不受限模式（danger-full-access），或用 PowerShell 预建目录并继承沙箱授权。—— 证据：2026-12-02 实测；`scripts/start-aitutors-runtime.ps1` 已改用 `netstat -ano` 探测端口。
- 同一台机器可能残留上一会话的服务进程（端口被占但 `Get-NetTCPConnection` 看不出来）；启动前用 `netstat -ano | findstr :3782` 核实，避免新进程绑定失败却误以为已启动。—— 证据：2026-12-02 13:26 旧栈。

## 6. 未决问题

- 主观题（short_answer/essay）自动评估：当前只记录 `ungraded`，尚无人机协同判分口径。
- 7/169 题无知识映射；映射来源为词法候选，待专家语义认证。
- 学习记录聚合 `qcore-practice` 仍是单用户键；多用户隔离未做。
- Knowledge Foundation 权威版本 `V0.1-usable` 已纳入 Git（5c3f4d3）。KR/QKM 43 条 v0.2 未通过记录已用锚定式证据重审：32 条 accepted、10 条 needs_review、1 条 no_match；剩余均无可用逐字 anchor 或候选不匹配，不得自动升级。
- **OCR API token 获取（2026-12-05 固化）**：`OCR_API_TOKEN` 在 Windows **User 环境变量**，DSH 进程不继承；调用 Preprocessing AIStudio PaddleOCR-VL-1.6 API 前，先 `$env:OCR_API_TOKEN = [Environment]::GetEnvironmentVariable('OCR_API_TOKEN','User')`。ARCHIVE `.ocr_config` 的旧 token 会 401，不要再用；401 时不要改本地 Paddle/Windows OCR。不得记录 token 值。—— 证据：AGENTS.md §5.1、本次语料扩充
- 教辅资料库 PaddleOCR-VL-1.6 集成（2026-12-05 MIMO ACCEPTED / Owner ACCEPTED）：正式 transport = AIStudio API；`material_ocr_run` 运行记录 `pvl16-api-425bfc` 为 130 units/18 trusted、page_count=23/unit_count=130；文件哈希 `bb4d7c…`、payload 哈希 `2877fd…`；Root final d13781a/f692ce2 已 push，DeepTutor ed65fbf68 已 push。—— 证据：Paddle 报告、finalization 报告

## 7. 运行中任务

- （无）

## 8. 2026-12-25 当前状态（C-08 候选基线；与上文历史条目并用）

- 条目按日期解释；上文较早的基础设施/P1/基线条目是历史证据，不应覆盖本节当前候选状态。
- 当前候选基线：Root `ee1c2cc3c135882e117c5d5e6ad37fa2247bb93b`；DeepTutor `0f40be3973025603a9b199a1c363cbafea75cdf9`；Preprocessing `dca741f83e960a5c23fa30948f134a4e5f219a13`；branch `candidate/deployment-readiness-2026-12`。C-02 candidate Stack 使用 `c02-ee1c2cc3`；C-07 候选阶段 `READY WITH DOCUMENTED LIMITATIONS`；Production Cutover NOT AUTHORIZED。证据 `.workspaces/c08-remediation/evidence/`。
- 当前 Windows 生产 8668 未被 C-08 更新，仍是历史工作树；以下为只读当前状态；只读计数：QCore 228,506 questions / 246,164 revisions；LML 159 materials / 12,973 units / 19,225 chunks。NAS 历史 production 8/8 healthy，QCore 229,004 / 246,662，LML 193 / 13,817 / 20,440；两者环境不同。
- Mastery Path：LML 原生接入已实现并有真实数据；3 个 teaching-material topic 路径，21/36/39 KPs，26 topic sources（23 teaching_material + 3 goal）。这 3 个路径当前 0 attempts/evidence；`student-papers` 路径有 1,870 evidence / 1,821 attempts，但所有 `knowledge_point_id` 为空；当前 4 个 mastery paths。
- QCore knowledge map：`Question Core/data/knowledge_map/question_knowledge_v1.jsonl` 仅 169 行（162 mapped / 7 no_match），是 2026-12-01 词面派生；QCore Student API 详情返回 `knowledge_mappings`，DeepTutor QCore practice 会消费；Mastery Path 使用 `topic_..._kpN` 本地 KP，未与 QCore `kfch` 节点或当前 22 万题映射。完整 LML/Mastery KP → QCore question → error/mastery 链 **未实现**；见 OI-029。
- 图片业务需区分：Jojo「学生练习卷 JPG → Preprocessing/Manifest → DeepTutor 学习记录/错题」历史与当前数据存在（834 notebook entries、86 review states、1,870 evidence、1,821 attempts、187 errors（101 legacy + 86 current：80 active + 6 review））；`practice` 的拍照识题/搜题接口存在，但明确 `created_learning_record=false`，不是图片题目直接进入 practice/错题本的通用导入；后者未实现。注意 `/api/question-notebook/practice/import/*` 目前只支持文本表格。
- Composite：Standard A/B 在 `composite.py`；LLM `llm_understanding.build_prompt` 接收完整 line plane；C-03 `dca741f8` 修复目标样本（19/19 standalone），但 deterministic `segment.py` 的 admin 前缀 anchor 仍有误伤正文的残余（OI-030）；不能把 C-03 目标成功说成普遍 Standard A/B 保证。
- 六格式（当前范围 DOC/DOCX/PDF/JPG/JPEG/PNG）：PDF/DOCX/JPG/PNG 有真实样本或代码路径但完整同一样本链仍 PARTIAL；DOC 依赖既有 DOC→DOCX 转换；TIFF/BMP 不是本轮目标（TSC HTTP 415；direct OCR 可用）。`exam_import/inventory.py` 当前候选仍只登记 DOC/DOCX/PDF；已提交 Preprocessing `fd26663f...`（JPG/JPEG/PNG inventory + batch 消费 + synthetic parse/Manifest 证据），未进 C-02 镜像。
- 历史题库质量：身份/Revision/Instance/occurrence 代码与历史治理存在；本轮未重跑 228k 全量审计。T8 498 保护仍有效、Owner 签认未完成（OI-007）。当前正式 QCore/LML 计数见上；NAS 历史与 Windows 不同。
- 本轮文档：`docs/operations/ENVIRONMENT_BASELINE.md`、`docs/operations/RUNTIME_AND_DEPLOYMENT_OVERVIEW.md`、`docs/history/OPEN_ISSUES_REGISTER.md`（新增 OI-029/030/031）、`docs/history/HISTORICAL_RECORD_INDEX.md`、本文件及 `docs/architecture/AITUTORS-REAL-LEARNING-CONTINUATION-AND-HISTORICAL-STATE-RECOVERY-01-REPORT.md`。

- 2026-12-25 文档/记忆更新为**主工作树未提交状态**，未进入 C-08 候选基线；候选基线的 docs 仍为 2026-12-23 状态；大量历史 Jojo/qcore 报告仍是 untracked。不要把这些文档当作已固化的候选基线。

## 9. 2026-12-25 C-09 成果固化 / OI-029 / OI-030 / 基线同步

- 候选分支 `candidate/deployment-readiness-2026-12`：DeepTutor `7b550074ec6d2035588ed222ed0d358a1b058b68`；Preprocessing `a87f38e57199334ea9b6b9141f1c26d7126e76a5`（inventory `fd26663` + OI-030 `b443efc`/`f86edaf`/`a87f38e`）；Root C-09 最终 SHA 见最终报告（Gitlinks 指向以上两 SHA）。C-08 的 `ee1c2cc3`/`0f40be39`/`dca741f8` 仍是历史基线。
- Phase-1 历史成果固化：Root docs `9b7714459`/`78a5f5b`，提交了历史 Jojo/qcore Markdown 报告、2026-12-25 报告/MIMO、项目记忆/checkpoint、环境基线/索引/Open Issues；未迁入大体积非文本证据。
- OI-029：机制已实现并做有界真实样本验证（显式 `KnowledgePoint.qcore_node_ids`、QCore knowledge-node API、DeepTutor bridge/API、可选 Mastery-target evidence）；首次 MIMO review FAIL，H1/H2 与 M2/M4 已修复，复评 PASS WITH DOCUMENTED LIMITATIONS。**OI-029 仍 OPEN/PARTIALLY_VERIFIED**：当前 228,506 题未映射、169 题旧图、96 KPs 中 0 exact / 44 substring 候选；0 生产链接/backfill；M3 默认 QCore reader 不读 linked Mastery book、M6 request_id 按 book 隔离仍是限制。
- OI-030：`b443efc`→`f86edaf`→`a87f38e` 修复 deterministic admin 前缀边界（首行 `准考证`、弱词 prelude、完整句 `本试卷/考生须` prelude）；27 passed, 1 skipped；2023 目标 19/19/0；LLM 仍完整 line-plane；**OI-030 仍 OPEN pending final MIMO/Owner**，不能声称普遍 A/B 保证。
- C-02 candidate：最终 Root SHA 后重建/更新，镜像 tag 含最终 Root 短 SHA；Tag/Digest/Compose SHA/8 容器健康与验证在 C-09 最终报告与 `.workspaces/c09/evidence/`。Windows 8668 与 NAS 历史 `aitutor-production` 未更新；Production Cutover NOT AUTHORIZED。
- 最终报告：`docs/architecture/AITUTORS-LEARNING-CONTINUITY-OI029-OI030-AND-BASELINE-SYNCHRONIZATION-01-REPORT.md`。本轮未做生产数据迁移/Backfill/Admission/Publication，未删除卷/证据。
- **Owner 验收（2026-12-25，OD-28）：`C-09 ACCEPTED WITH DOCUMENTED LIMITATIONS`。** OI-029 仍 OPEN/PARTIALLY_VERIFIED；OI-030 仍 OPEN；Production Cutover NOT AUTHORIZED。正式记录：`docs/authority/OWNER_FINAL_ACCEPTANCE_C09_2026-12-25.md`。
