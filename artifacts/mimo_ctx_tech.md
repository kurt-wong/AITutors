# ENGINEERING-CONTEXT-MANIFEST
- Task: asset map rebuild
- Index: .agents\memory\ENGINEERING-MEMORY-INDEX.md

## 1. Systems / repositories
- Question Core/strict_adapter/rebuild_ui_maps.py
- Question Core/strict_adapter/asset_whitelist_server.py
- runs/qcore_six_subject_accept_01
- DeepTutor/web/lib/qcore-adapter
- `Question Core/strict_adapter/rebuild_ui_maps.py`
- `DeepTutor/web/lib/qcore-adapter/asset-map-current.json`
- `DeepTutor/web/lib/qcore-adapter/qid-map-current.json`
- `docs/business-flow/AITUTORS-CORE-LEARNING-WORKFLOW-IMPLEMENTATION-01.md`
- `.workspaces/knowledge-node-resolver-student-stabilization-02`

## 2. Relevant historical implementations and decisions
- **Historical deliverables:**
  - **AITUTORS-CORE-LEARNING-WORKFLOW-IMPLEMENTATION-01** [validity=PARTIALLY_VALID; integration=主线（重建脚本与映射存在；快照已过时）]: `rebuild_ui_maps.py`; qid 169; asset 93/185; knowledge map; Student API teaching content; worksheet PDF; 169-question browser flow
    - paths: `Question Core/strict_adapter/rebuild_ui_maps.py`; `DeepTutor/web/lib/qcore-adapter/asset-map-current.json`; `DeepTutor/web/lib/qcore-adapter/qid-map-current.json`; `docs/business-flow/AITUTORS-CORE-LEARNING-WORKFLOW-IMPLEMENTATION-01.md`
    - commit: Root `9d628ff24`; DeepTutor `60f6b9bfe`; workspace: `UNKNOWN` (report/docs; no task workspace recovered)
    - MIMO: MIMO PASS recorded in historical report; not independently re-run in this task; constraints: 93/169 是历史验收快照，不得当作 500 题或当前 228K 全量；优先复用重建机制，不得另造资产映射
  - **AITUTORS-KNOWLEDGE-NODE-RESOLVER-STUDENT-STABILIZATION-02** [validity=PARTIALLY_VALID; integration=仅隔离工作区（未提交）]: Recovered rebuild_ui_maps; qid 228,492 in isolated copy; asset 93; 85/87 option loss lineage; candidate mapper patch; 30/30 journeys; 30/30 identity
    - paths: `.workspaces/knowledge-node-resolver-student-stabilization-02`
    - commit: No task commit (isolated); candidate patch only; workspace: `.workspaces/knowledge-node-resolver-student-stabilization-02`
    - MIMO: NOT PERFORMED in DSH session; constraints: Formal QCore options/assets not fixed; candidate patch not integrated; do not re-open as new discovery
- **EM-002**: `Question Core/strict_adapter/rebuild_ui_maps.py` (commit `9d628ff24`); asset map commit `60f6b9bfe`; isolated rerun qid 228492 / asset 93; active allowlist 93 entries, root 278 files
  - MIMO: Round1 PWDL per Owner-provided context; Round2 NOT PERFORMED

## 3. Similar historical issues
- **EM-002** [PARTIALLY_VERIFIED]: Asset map and active asset package cover only 9/102 sample rows; 84/85 image questions unserved; global `asset_id` collisions
  - Root cause: map and active allowlist bound to old 169-question acceptance state; new data has 605 distinct published asset IDs; asset IDs reused across sources
  - Regression: old 9 assets still served; 84/85 unresolved; map rebuild mechanism works, package/identity contract incomplete; no new main regression

## 4. Current main-line state
- AITUTORS-CORE-LEARNING-WORKFLOW-IMPLEMENTATION-01 = **PARTIALLY_VALID**; integration: 主线（重建脚本与映射存在；快照已过时）
- AITUTORS-KNOWLEDGE-NODE-RESOLVER-STUDENT-STABILIZATION-02 = **PARTIALLY_VALID**; integration: 仅隔离工作区（未提交）
- EM-002 = **PARTIALLY_VERIFIED**

## 5. Required regression tests / commands
- EM-002: python .workspaces/knowledge-node-resolver-student-stabilization-02/scripts/asset_audit.py  # needs QCORE_DATABASE_URL and read-only 8812
  - evidence: .workspaces/knowledge-node-resolver-student-stabilization-02/reports/ASSET_IDENTITY_REPORT.md
  - evidence: .workspaces/knowledge-node-resolver-student-stabilization-02/artifacts/eval/asset_audit_500.json
  - evidence: .workspaces/knowledge-node-resolver-student-stabilization-02/artifacts/logs/rebuild_ui_maps.log
- AITUTORS-CORE-LEARNING-WORKFLOW-IMPLEMENTATION-01 evidence: docs/business-flow/AITUTORS-CORE-LEARNING-WORKFLOW-IMPLEMENTATION-01.md
- AITUTORS-CORE-LEARNING-WORKFLOW-IMPLEMENTATION-01 evidence: DeepTutor/web/lib/qcore-adapter/asset-map-current.json
- AITUTORS-CORE-LEARNING-WORKFLOW-IMPLEMENTATION-01 evidence: DeepTutor/web/lib/qcore-adapter/qid-map-current.json
  - reuse constraints: 93/169 是历史验收快照，不得当作 500 题或当前 228K 全量；优先复用重建机制，不得另造资产映射
- AITUTORS-KNOWLEDGE-NODE-RESOLVER-STUDENT-STABILIZATION-02 evidence: .workspaces/knowledge-node-resolver-student-stabilization-02/reports/ROUND2_REPORT.md
- AITUTORS-KNOWLEDGE-NODE-RESOLVER-STUDENT-STABILIZATION-02 evidence: .workspaces/knowledge-node-resolver-student-stabilization-02/reports/ASSET_IDENTITY_REPORT.md
- AITUTORS-KNOWLEDGE-NODE-RESOLVER-STUDENT-STABILIZATION-02 evidence: .workspaces/knowledge-node-resolver-student-stabilization-02/reports/OPTION_LINEAGE_87.md
  - reuse constraints: Formal QCore options/assets not fixed; candidate patch not integrated; do not re-open as new discovery

## 6. Allowed and forbidden operations
- Follow the current Owner task instruction; it overrides this generated context.
- Default: read-only history; do not modify formal QCore/NAS/production data or 18687/28688/8668 without explicit authorization.
- Do not commit, push, reset, clean, stash, or delete historical files/workspaces/tests.
- Do not treat an isolated candidate, uncommitted patch, design record or historical PASS as current main-line VERIFIED.
- Only make the changes the current task authorized; read related evidence, not all archives.

## 7. Update required at close
- Update the affected EM row(s) and/or historical deliverable row: current state, tests/evidence, commit/workspace, MIMO verdict, integration state and constraints.
- If a new issue is confirmed, allocate the next EM ID; do not duplicate an existing issue.
- If a historical fix is still in a workspace, keep status NOT_INTEGRATED/PARTIALLY_VERIFIED.
- If no history is relevant, state that explicitly.
