# ENGINEERING-CONTEXT-MANIFEST
- Task: revisit projection
- Index: .agents\memory\ENGINEERING-MEMORY-INDEX.md

## 1. Systems / repositories
- `.workspaces/aitutors-qcore-projection-and-student-summary-implementation-01/root`
- `Question Core/strict_adapter/student_api.py`
- `Question Core/strict_adapter/source_document_projection.py`
- `Question Core/strict_adapter/generate_source_document_projection.py`

## 2. Relevant historical implementations and decisions
- **Historical deliverables:**
  - **AITUTORS-QCORE-SOURCE-DOCUMENT-PROJECTION-AND-STUDENT-SUMMARY-IMPLEMENTATION-01** [validity=PARTIALLY_VALID; integration=仅隔离工作区（未提交）]: 10,600 projection records; 228,054 published count; 438 multi-published omissions; summary API 200/no-store; no DB writes
    - paths: `.workspaces/aitutors-qcore-projection-and-student-summary-implementation-01/root`; `Question Core/strict_adapter/student_api.py`; `Question Core/strict_adapter/source_document_projection.py`; `Question Core/strict_adapter/generate_source_document_projection.py`
    - commit: Baseline Root `cc622a749db1018bbb4d8e7971bb3b9938fa2a07`; DeepTutor `006a185bd44c45a184a559713240c3607b1cf76d`; Preprocessing `2144c7560261133a73dad516fe236bcc97fede6e`; no implementation commit; workspace: `.workspaces/aitutors-qcore-projection-and-student-summary-implementation-01`
    - MIMO: PASS WITH DOCUMENTED LIMITATIONS; constraints: 不重复设计 projection/summary API；不得把隔离实现当作主线已集成；不得写正式 projection

## 3. Similar historical issues
- No EM issue matched; historical deliverables above are the relevant inherited work.

## 4. Current main-line state
- AITUTORS-QCORE-SOURCE-DOCUMENT-PROJECTION-AND-STUDENT-SUMMARY-IMPLEMENTATION-01 = **PARTIALLY_VALID**; integration: 仅隔离工作区（未提交）

## 5. Required regression tests / commands
- AITUTORS-QCORE-SOURCE-DOCUMENT-PROJECTION-AND-STUDENT-SUMMARY-IMPLEMENTATION-01 evidence: .workspaces/aitutors-qcore-projection-and-student-summary-implementation-01/implementation-report.md
- AITUTORS-QCORE-SOURCE-DOCUMENT-PROJECTION-AND-STUDENT-SUMMARY-IMPLEMENTATION-01 evidence: .workspaces/aitutors-qcore-projection-and-student-summary-implementation-01/MIMO-IMPLEMENTATION-REVIEW.md
  - reuse constraints: 不重复设计 projection/summary API；不得把隔离实现当作主线已集成；不得写正式 projection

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
