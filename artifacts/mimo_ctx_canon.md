# ENGINEERING-CONTEXT-MANIFEST
- Task: canonical graph decision
- Index: .agents\memory\ENGINEERING-MEMORY-INDEX.md

## 1. Systems / repositories
- `.workspaces/graph-intelligence-complete-evaluation-01`
- `.workspaces/graph-intelligence-native-implementation-batch-1`
- `docs/architecture/AITUTORS-KNOWLEDGE-INTELLIGENCE-FOUNDATION-AND-RULED-MAPPING-01.md`
- `Knowledge Intelligence/`
- `.workspaces/qcore-knowledge-canonical-full-mapping-01`

## 2. Relevant historical implementations and decisions
- **Historical deliverables:**
  - **AITUTORS-GRAPH-INTELLIGENCE-COMPLETE-EVALUATION-AND-ARCHITECTURE-DECISION-01** [validity=PARTIALLY_VALID; integration=仅设计/实验]: Native-based selected; Graphify rejected; 7 materials/164 units; read-only experiments; no production integration
    - paths: `.workspaces/graph-intelligence-complete-evaluation-01`
    - commit: Baseline Root `0df39056228f0354ab95395f49321cc0054432d7`; no task commit; workspace: `.workspaces/graph-intelligence-complete-evaluation-01`
    - MIMO: MIMO final review pending in README; independent review not recovered; constraints: Owner 2026-12-29 deferred final graph/vector architecture; Graphify rejected; no production integration
  - **AITUTORS-GRAPH-INTELLIGENCE-NATIVE-IMPLEMENTATION-BATCH-1** [validity=PARTIALLY_VALID; integration=仅隔离工作区（未提交）]: GI-01..07/12 modules; immutable versioned views; read-only query; 35 tests; GI-05 hardening
    - paths: `.workspaces/graph-intelligence-native-implementation-batch-1`
    - commit: Baseline Root `0df39056228f0354ab95395f49321cc0054432d7`; no task commit; workspace: `.workspaces/graph-intelligence-native-implementation-batch-1`
    - MIMO: MIMO PASS for GI-05 hardening; Owner accepted batch 1 with documented limitations 2026-12-28; constraints: Production integration NOT AUTHORIZED; Owner 2026-12-29 deferral remains; do not restart final architecture
  - **AITUTORS-KNOWLEDGE-INTELLIGENCE-FOUNDATION-AND-RULED-MAPPING-01** [validity=PARTIALLY_VALID; integration=仅隔离/实验]: KFC-0.1 7,230 nodes/5,056 relations; QKM-0.2 mapping; rulebooks; constrained lexical mapping; partial/no_match
    - paths: `docs/architecture/AITUTORS-KNOWLEDGE-INTELLIGENCE-FOUNDATION-AND-RULED-MAPPING-01.md`; `Knowledge Intelligence/`
    - commit: UNKNOWN (documented in report); workspace: UNKNOWN (workspace not recovered in this check)
    - MIMO: MIMO conclusion UNKNOWN in current checkout; constraints: Owner 2026-12-29 deferred final Knowledge Canonical/graph/vector/Mapping architecture; do not restart as default
  - **AITUTORS-QCORE-KNOWLEDGE-CANONICAL-FULL-MAPPING-01** [validity=PARTIALLY_VALID; integration=仅隔离工作区（未提交）]: 228,054 visible questions; 90-sample; 338 candidates; 227,964 pending; full mapping not run; baseline 0df39056
    - paths: `.workspaces/qcore-knowledge-canonical-full-mapping-01`
    - commit: Baseline Root `0df39056228f0354ab95395f49321cc0054432d7`; no task commit; workspace: `.workspaces/qcore-knowledge-canonical-full-mapping-01`
    - MIMO: PASS_WITH_LIMITATIONS (sampled, not full); full mapping not executed; constraints: Owner 2026-12-29 deferral; 227,964 pending; do not resume full mapping without new authorization

## 3. Similar historical issues
- No EM issue matched; historical deliverables above are the relevant inherited work.

## 4. Current main-line state
- AITUTORS-GRAPH-INTELLIGENCE-COMPLETE-EVALUATION-AND-ARCHITECTURE-DECISION-01 = **PARTIALLY_VALID**; integration: 仅设计/实验
- AITUTORS-GRAPH-INTELLIGENCE-NATIVE-IMPLEMENTATION-BATCH-1 = **PARTIALLY_VALID**; integration: 仅隔离工作区（未提交）
- AITUTORS-KNOWLEDGE-INTELLIGENCE-FOUNDATION-AND-RULED-MAPPING-01 = **PARTIALLY_VALID**; integration: 仅隔离/实验
- AITUTORS-QCORE-KNOWLEDGE-CANONICAL-FULL-MAPPING-01 = **PARTIALLY_VALID**; integration: 仅隔离工作区（未提交）

## 5. Required regression tests / commands
- AITUTORS-GRAPH-INTELLIGENCE-COMPLETE-EVALUATION-AND-ARCHITECTURE-DECISION-01 evidence: .workspaces/graph-intelligence-complete-evaluation-01/README.md
- AITUTORS-GRAPH-INTELLIGENCE-COMPLETE-EVALUATION-AND-ARCHITECTURE-DECISION-01 evidence: .workspaces/graph-intelligence-complete-evaluation-01/DSH_FINAL_COMPLETE_EVALUATION_REPORT.md
  - reuse constraints: Owner 2026-12-29 deferred final graph/vector architecture; Graphify rejected; no production integration
- AITUTORS-GRAPH-INTELLIGENCE-NATIVE-IMPLEMENTATION-BATCH-1 evidence: .workspaces/graph-intelligence-native-implementation-batch-1/README.md
- AITUTORS-GRAPH-INTELLIGENCE-NATIVE-IMPLEMENTATION-BATCH-1 evidence: .workspaces/graph-intelligence-native-implementation-batch-1/reports/OWNER_FINAL_ACCEPTANCE_BATCH1.md
  - reuse constraints: Production integration NOT AUTHORIZED; Owner 2026-12-29 deferral remains; do not restart final architecture
- AITUTORS-KNOWLEDGE-INTELLIGENCE-FOUNDATION-AND-RULED-MAPPING-01 evidence: docs/architecture/AITUTORS-KNOWLEDGE-INTELLIGENCE-FOUNDATION-AND-RULED-MAPPING-01.md
  - reuse constraints: Owner 2026-12-29 deferred final Knowledge Canonical/graph/vector/Mapping architecture; do not restart as default
- AITUTORS-QCORE-KNOWLEDGE-CANONICAL-FULL-MAPPING-01 evidence: .workspaces/qcore-knowledge-canonical-full-mapping-01/REPORT_INDEX.md
- AITUTORS-QCORE-KNOWLEDGE-CANONICAL-FULL-MAPPING-01 evidence: .workspaces/qcore-knowledge-canonical-full-mapping-01/reports/MIMO_INDEPENDENT_REVIEW.md
  - reuse constraints: Owner 2026-12-29 deferral; 227,964 pending; do not resume full mapping without new authorization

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
