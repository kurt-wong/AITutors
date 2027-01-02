# ENGINEERING-CONTEXT-MANIFEST
- Task: image asset coverage
- Index: .agents\memory\ENGINEERING-MEMORY-INDEX.md

## 1. Systems / repositories
- Question Core/strict_adapter/rebuild_ui_maps.py
- Question Core/strict_adapter/asset_whitelist_server.py
- runs/qcore_six_subject_accept_01
- DeepTutor/web/lib/qcore-adapter
- Question Core/strict_adapter/mapper.py
- Question Core/tests/strict_adapter
- DeepTutor student practice (isolated Round 2 only)
- Question Core/strict_adapter/student_api.py
- DeepTutor practice/find (isolated Round 2 only)
- DeepTutor
- Question Core/strict_adapter
- .workspaces/knowledge-node-resolver-student-stabilization-02
- docs/architecture

## 2. Relevant historical implementations and decisions
- **EM-002**: `Question Core/strict_adapter/rebuild_ui_maps.py` (commit `9d628ff24`); asset map commit `60f6b9bfe`; isolated rerun qid 228492 / asset 93; active allowlist 93 entries, root 278 files
  - MIMO: Round1 PWDL per Owner-provided context; Round2 NOT PERFORMED
- **EM-001**: main not fixed; candidate `.workspaces/knowledge-node-resolver-student-stabilization-02/patches/qcore_mapper_option_fallback.patch`; candidate reports/OPTION_LINEAGE_87.md
  - MIMO: Round1 PWDL per Owner-provided context; Round2 NOT PERFORMED
- **EM-004**: isolated `deeptutor/` and Round 2 qid-map 228492; no main code change
  - MIMO: Round1 PWDL per Owner-provided context; Round2 NOT PERFORMED
- **EM-005**: no fix; historical audit only; do not conflate with EM-001
  - MIMO: not independently reviewed in this session; historical finding

## 3. Similar historical issues
- **EM-002** [PARTIALLY_VERIFIED]: Asset map and active asset package cover only 9/102 sample rows; 84/85 image questions unserved; global `asset_id` collisions
  - Root cause: map and active allowlist bound to old 169-question acceptance state; new data has 605 distinct published asset IDs; asset IDs reused across sources
  - Regression: old 9 assets still served; 84/85 unresolved; map rebuild mechanism works, package/identity contract incomplete; no new main regression
- **EM-001** [NOT_INTEGRATED]: Manifest `options_lines` declared but standalone choice with no `options[]` is silently dropped
  - Root cause: `mapper._refine_option_specs` only reads `unit.options` or table labels; no text `options_lines` fallback
  - Regression: main mapper still returns 0 options for the 87; isolated candidate restores 85/87; no new main regression
- **EM-004** [NOT_INTEGRATED]: Resolver → QCore Student API → Practice integration exists only in isolated workspace; main DeepTutor has no `/student/find` and no rebuilt qid map
  - Root cause: task isolation; no main integration; feature and rebuilt map remain candidate
  - Regression: isolated 30/30 journeys and 30/30 identity; main feature absent; existing main practice/chat not changed
- **EM-005** [UNRESOLVED]: Historical 29,799 published choice questions have no OptionItem because options are in images; no image-option contract
  - Root cause: options expressed only inside image blocks; existing contract has no image-option structure; Owner decision pending
  - Regression: unresolved; no option contract change; no new main regression

## 4. Current main-line state
- EM-002 = **PARTIALLY_VERIFIED**
- EM-001 = **NOT_INTEGRATED**
- EM-004 = **NOT_INTEGRATED**
- EM-005 = **UNRESOLVED**

## 5. Required regression tests / commands
- EM-002: python .workspaces/knowledge-node-resolver-student-stabilization-02/scripts/asset_audit.py  # needs QCORE_DATABASE_URL and read-only 8812
  - evidence: .workspaces/knowledge-node-resolver-student-stabilization-02/reports/ASSET_IDENTITY_REPORT.md
  - evidence: .workspaces/knowledge-node-resolver-student-stabilization-02/artifacts/eval/asset_audit_500.json
  - evidence: .workspaces/knowledge-node-resolver-student-stabilization-02/artifacts/logs/rebuild_ui_maps.log
- EM-001: python -m pytest "Question Core/tests/strict_adapter/test_option_same_line_split.py" "Question Core/tests/strict_adapter/test_option_span_clamp.py" "Question Core/tests/strict_adapter/test_manifest_line_range_contract.py" -q
  - evidence: .workspaces/knowledge-node-resolver-student-stabilization-02/reports/OPTION_LINEAGE_87.md
  - evidence: .workspaces/knowledge-node-resolver-student-stabilization-02/artifacts/eval/option_candidate_mapper_test.json
- EM-004: python .workspaces/knowledge-node-resolver-student-stabilization-02/scripts/audit_e2e30.py  # needs Round-2 stack/evidence
  - evidence: .workspaces/knowledge-node-resolver-student-stabilization-02/reports/E2E30.md
  - evidence: .workspaces/knowledge-node-resolver-student-stabilization-02/artifacts/eval/e2e30_question_identity.json
  - evidence: .workspaces/knowledge-node-resolver-student-stabilization-02/reports/REGRESSION.md
- EM-005: no automated regression; requires image-option contract/Owner decision
  - evidence: docs/architecture/AITUTORS-GRADE10-MATH-CHINESE-CHEMISTRY-QUESTION-RECOVERY-01-PART2-AUDIT.md
  - evidence: docs/architecture/AITUTORS-GRADE10-MATH-CHINESE-CHEMISTRY-QUESTION-RECOVERY-01-PART3-PROGRESS.md

## 6. Allowed and forbidden operations
- Follow the current Owner task instruction; it overrides this generated context.
- Default: read-only history; do not modify formal QCore/NAS/production data or 18687/28688/8668 without explicit authorization.
- Do not commit, push, reset, clean, stash, or delete historical files/workspaces/tests.
- Do not treat an isolated candidate or historical PASS as current main-line VERIFIED.
- Only make the changes the current task authorized; read related evidence, not all archives.

## 7. Update required at close
- Update the affected EM row(s): current state, test/evidence, regression, MIMO verdict.
- If a new issue is confirmed, allocate the next EM ID; do not duplicate an existing issue.
- If a historical fix is still in a workspace, keep status NOT_INTEGRATED/PARTIALLY_VERIFIED.
- If no history is relevant, state that explicitly.
