# Historical Record Index

- Status: **ACTIVE — OWNER-APPROVED**
- Date: 2026-12-23
- Owner confirmation: 2026-12-23 — AITUTORS-P1-FINAL-AUTHORITY-CONFIRMATION-AND-CLOSEOUT-01 (OD-24)
- Authority class: AUTHORITATIVE
- Revision: 2026-12-23 — P1 final authority confirmation (v3); see `P1_FINAL_CLOSEOUT_REPORT.md` and `P1_FINAL_DIFF.patch`
- Revision history: v1 initial draft (2026-12-23) → v2 Owner P1 review revision (2026-12-23) → v3 final Owner confirmation (2026-12-23)
- Code/data baseline: NOT FINAL — P0 snapshot only; P2 six-dimensional baseline NOT AUTHORIZED/pending
- Purpose: make project history, Owner decisions, implementation evidence, reports and open issues findable without restructuring or deleting source material.
- Principle: a historical record is evidence, not a current rule. Existing files retain their original content and location; this index only points to them.
- Scope: history sources, key milestones, decision/conflict tracing, rejected items and coverage gaps.

**Positioning:** this file is a **navigation entry and coverage statement** for project history. It is **not** a proof that all project history has been archived or exhausted. Known gaps are listed in §5.

## 1. Source collections

| Collection | Location | Contents / use | Authority/reliability |
|---|---|---|---|
| Current Agent entry and basic rules | `AGENTS.md` | Agent entry/basic rules and authority-document index; detailed P0/OCR/data/engineering rules reside in the authority documents and `docs/engineering/ENGINEERING_WORKFLOW.md` | Owner-approved entry; detailed rules in authority docs; restructured 2026-12-23 (previously mixed AGENTS.md; prior versions in Git history). |
| Project memory | `.agents/memory/MEMORY.md`, `notes.md`, `checkpoints/` | Cross-session experience, prior facts, environment notes | Index/experience only; not fact source. Files manifest/hashes recorded in P0. |
| Owner decisions and task instructions | `docs/authority/OWNER_DECISION_REGISTER.md`; original task messages; `docs/operations/`, `docs/architecture/` reports | Owner rulings, accepted task closures, constraints | Owner decision register is the current index; original messages/records remain sources. |
| Historical DSH audit package | `.workspaces/project-consolidation-phase1/` | Phase-1 Windows/NAS/code/architecture audits, historical decision index, incident/lifecycle review, cleanup disposition, document drafts | Historical evidence; do not treat drafts as authority; disposition not executed. |
| MIMO independent history/review | `.workspaces/consolidation-phase1/mimo/`; `.workspaces/project-authoritative-baseline-unification/mimo/` | `MIMO_OWNER_DECISION_INDEX.md`, `MIMO_HISTORICAL_KNOWLEDGE_REVIEW.md`, `MIMO_ARCHITECTURE_AND_DOMAIN_RULES.md`, `MIMO_OPEN_ISSUES_AND_UNRESOLVED_DECISIONS.md`, `MIMO_ACCEPTED_IMPLEMENTATION_HISTORY.md`, `MIMO_VERIFICATION_OF_DSH_PHASE1.md`, source session notes; `MIMO_P0_P1_STAGE_REVIEW.md` (P0/P1 spot review), `MIMO_P1_REVISION_REVIEW.md` (10+5 revision checklist), `MIMO_P1_LINE_BY_LINE_CONFIRMATION.md` (line-by-line review of the v2 set) | Independent historical evidence; MIMO verdicts are not Owner decisions and do not authorize phase gates. `MIMO_P1_FINAL_AUTHORITY_VERIFICATION.md` was delivered on 2026-12-23 with verdict PASS WITH MINOR NOTES. |
| Operations documents | `docs/operations/` | Unified code baseline, NAS P3 plan/deployment/acceptance/MIMO package, Windows incident recovery | Mixed current/historical; some statuses are stale (e.g. the baseline's “DeepTutor no change” against the dirty worktree). |
| Architecture reports | `docs/architecture/` (92 top-level files at P0; 95 recursive entries in the P0 manifest) | Task reports, identity/P1/LML/runtime/deployment/security engineering evidence | Mixed accepted/historical/target; many untracked. Not authority by existence. |
| Quality reports | `docs/quality/` (44 files) | Contracts, target architecture, metrics | Target/historical; e.g. QCore→DeepTutor knowledge contract v1 is target, not implemented. |
| Reports | `docs/reports/` | Task evidence and investigation reports (many subdirectories) | Historical evidence; large artifacts preserved. |
| Security audit | `docs/security-audit-2026-11-30/` (17 files) | PBA/security baseline and MIMO verifications | Historical/accepted evidence; not re-audited in P1. |
| Task workspaces | `.workspaces/p1-acceptance/`, `.workspaces/p2-staging/`, `.workspaces/p3-production-migration/`, `.workspaces/consolidation-phase1/`, `.workspaces/project-consolidation-phase1/`, this P0 workspace | P1/P2/P3 packages, 189-package evidence, DB9/DB29/DB31, round results, MIMO, rollback, P0 snapshots | Evidence; do not delete or move without dependency review and Owner approval. |
| Archives | `ARCHIVE/` (93,346 files, ~6.07 GiB) | V3-era and root-cleanup history | Historical evidence; default retain/archive, not delete. |
| Git history/tags/branches | AITutors, Preprocessing, DeepTutor | Commits, fixed SHAs, old branches | Evidence of committed state only; uncommitted production code is outside Git history. |
| File/DB/object baselines | P0 workspace `audit/`; runtime volumes | Git hashes/patch, DB counts, MinIO S3 inventories, original corpus manifest, docs/memory hash manifest | Current P0 baseline; future comparison requires same granularity. |
| DSH session data | DSH local sessions/harness data | Conversation/tool history | Not exhaustively indexed here; DSH phase-1 reports capture accessible results. |
| MIMO original records | MIMO records + phase-1 files above | Owner–MIMO decisions/corrections | Independent; DSH cannot substitute. |

The P0 hash manifest of current `docs/` and `.agents/memory/` is `.workspaces/project-authoritative-baseline-unification/audit/historical-docs-manifest-2026-12-23.tsv` (336 files, 674,497,655 bytes; SHA-256 for files ≤20 MiB, sizes for all).

### 1.1 Required-category pointers (not exhaustive; the manifest indexes the rest)

| Required historical material | Primary / representative locations |
|---|---|
| Owner task instructions and directives | `AGENTS.md`; `docs/operations/` (e.g. `AITUTORS-UNIFIED-CODELINE-BASELINE.md`, `NAS-P3-DEPLOYMENT-PLAN.md`, `NAS-P3-CANDIDATE-DEPLOYMENT-AND-ACCEPTANCE-REPORT.md`, `WINDOWS-8668-502-INCIDENT-RECOVERY-REPORT-2026-12-23.md`); `.workspaces/consolidation-phase1/mimo/_src_sessionA_prev-mimo-notes.md` / `_src_sessionB_prev-mimo-notes.md` contain prior Owner context in MIMO records; Owner P1 comprehensive review (2026-12-23, OD-23); Owner final confirmation AITUTORS-P1-FINAL-AUTHORITY-CONFIRMATION-AND-CLOSEOUT-01 (2026-12-23, OD-24; recorded in `P1_OWNER_DECISION_CONFIRMATION.md`) |
| DSH reports and audits | `docs/architecture/`, `docs/operations/`, `docs/quality/`, `docs/reports/` (complete file list in manifest); `.workspaces/project-consolidation-phase1/` (DSH Phase-1 audit); `.workspaces/project-authoritative-baseline-unification/` (P0/P1) |
| MIMO reports / independent review | `.workspaces/consolidation-phase1/mimo/` (all `MIMO_*.md` and source notes, including `MIMO_VERIFICATION_OF_DSH_PHASE1.md`); prior report references in `docs/architecture/` and `docs/security-audit-2026-11-30/` |
| Owner decision records | `AGENTS.md`; `docs/authority/OWNER_DECISION_REGISTER.md` (Owner-approved 2026-12-23, OD-24); `.workspaces/project-consolidation-phase1/audit/HISTORICAL-DECISION-INDEX.md`; `.workspaces/consolidation-phase1/mimo/MIMO_OWNER_DECISION_INDEX.md` |
| ChatGPT–Owner communications | Not directly stored/preserved in DSH-accessible workspace in this pass; prior Owner context appears indirectly in MIMO session notes and task reports. Recorded as a coverage gap, not invented. DSH/MIMO scripts of integration must not attribute ChatGPT content as Owner decision. |
| Code commit/deployment records | Git logs/tags/remotes in the three repositories; `docs/operations/AITUTORS-UNIFIED-CODELINE-BASELINE.md`; `docs/operations/NAS-P3-CANDIDATE-DEPLOYMENT-AND-ACCEPTANCE-REPORT.md`; `.workspaces/p3-production-migration/round3/llm-multiformat/WINDOWS-FORMAL-REPOSITORY-INTEGRATION-REPORT.md`; P0 `audit/git-*` |
| Data migration / recovery / rollback records | `docs/operations/WINDOWS-8668-502-INCIDENT-RECOVERY-REPORT-2026-12-23.md`; `docs/operations/NAS-P3-DEPLOYMENT-PLAN.md` and acceptance report; `.workspaces/p3-production-migration/` (round3/rollback/imports); `docs/operations/ACCEPTED-WORKSPACE-CHANGE-MAP.md`; `.workspaces/p3-production-migration/local/` protected backups |
| Key test results / accepted baselines | `.workspaces/p3-production-migration/round3/llm-multiformat/FINAL-CLOSEOUT-REPORT.md`, `FINAL-ACCOUNTING-V3.md`, `DB29-DB31-READONLY-RECONCILIATION.md`, `MIMO-REVIEW-PACKAGE.md`; NAS acceptance reports; P0 DB/object baselines; `docs/architecture/` P1/LML/P3 acceptance reports |
| Historical problems and open items | `docs/history/OPEN_ISSUES_REGISTER.md` (P1); `.workspaces/consolidation-phase1/mimo/MIMO_OPEN_ISSUES_AND_UNRESOLVED_DECISIONS.md`; `.workspaces/project-consolidation-phase1/audit/PROJECT-CLEANUP-DISPOSITION.md`; prior DSH/MIMO decision indexes |

## 2. Key historical milestones (chronological)

- 2026-11-04 — deterministic importer final direction; V3-era pipeline shifts to deterministic Adapter/consumer boundary.
- 2026-11-10 — original source file as sole content fact source (P0; initially worded as “original PDF”, later clarified as multi-format source files in OD-01/OD-13), source-conflict preservation, answer fidelity priority.
- 2026-11-13 — four delivery conditions, eight principles, source-element identity, L1–L3, complexity guardrails.
- 2026-11-18 — product architecture terminal direction: QCore sole data center, DeepTutor student interaction, NLP knowledge organization; unified learning data target.
- 2026-11-19 — `OCR_SOURCE_ERROR` independent Admission block; DSH/MIMO roles.
- 2026-11-27 — QCore→DeepTutor knowledge contract v1 appears as target architecture (not implemented).
- 2026-11-30 — memory protocol; PBA/security baseline documents.
- 2026-12-02 — real learning loop P1 closed; RAG/NLP direction and no-Neo4j direction.
- 2026-12-04/05 — LML P1 (MinIO originals + isolated learning_materials) accepted; OCR token/root-cleanliness rulings.
- 2026-12-09 — LAN unified entry 8668; 6668 rejected.
- 2026-12-10 — question/occurrence identity production upgrade.
- 2026-12-12/13 — SQLite reliability, MiMo STT, runtime role split, repository cleanup accepted with limitations.
- 2026-12-15/16 — learning-record boundary, JPG direct-source ruling, notebook sync fix, LML P3, PaddleOCR integration.
- 2026-12-17→22 — Composite semantic correction (983 classification), three-layer separation, automation Admission policy, fixed-SHA repository integration, NAS identity/location confirmation.
- 2026-12-22/23 — P3 deployment/acceptance with documented limitations (P3 remains BLOCKED); Windows 8668 incident/restoration; Phase-1 consolidation audits; MIMO independent phase-1 history/verification; 498 operational location.
- 2026-12-23 — Owner consolidated baseline-unification/runtime-restoration task; P0 freeze and P1 authority drafts; MIMO P0/P1 stage review (`PASS WITH MINOR NOTES` for its checked scope; no gate authorization); Owner P1 review accepted P0 as baseline evidence and the 11-document structure, accepted P1 content for revision, and directed a focused revision round (v2); MIMO P1 revision review and line-by-line confirmation; Owner final P1 authority confirmation (OD-24) was recorded; 11 documents set to `ACTIVE — OWNER-APPROVED`; limited AGENTS.md source-format wording amended; MIMO final P1 verification received (PASS WITH MINOR NOTES); formal P1 closure still pending Owner decision. P2 remains NOT AUTHORIZED.
- 2026-12-24 — C-02 candidate acceptance and C-03–C-07 execution: C-02 accepted with documented limitations; C-03 false-Composite fix proposed; C-04 real OCR/LLM partial; C-05 R10/R11 verified via authorized DSM reboot, R01 retained NOT VERIFIED; C-06 inventory only; C-07 NOT READY at that time. Evidence: `.workspaces/c02/`, `.workspaces/c03-c07-execution/`.
- 2026-12-24/25 — C-08 remediation and baseline consolidation: C-03 committed `dca741f8...`; C-04 TSC direct-OCR fix and build changes committed `ee1c2cc3...`; Root Gitlinks updated; Fresh Clone verified; new core image `c02-ee1c2cc3` built and existing `aitutor-c02` updated in place; C-07 reassessed `READY WITH DOCUMENTED LIMITATIONS`; MIMO pre-commit and final reviews `PASS WITH DOCUMENTED LIMITATIONS`; Production Cutover NOT AUTHORIZED. Evidence: `.workspaces/c08-remediation/evidence/`.
- 2026-12-25 — Real-learning/history continuity review: current Mastery/LML/QCore/error/learning states and historical evidence index recovered; QCore knowledge mapping remains partial (169 historical/162 mapped), Mastery TopicSources are live in 3 topic paths, image import/learning records retain historical 834/86/1,870/1,821 data; authority docs and memory updated; no code commit authorized. Evidence: `docs/architecture/AITUTORS-REAL-LEARNING-CONTINUATION-AND-HISTORICAL-STATE-RECOVERY-01-REPORT.md`.

## 3. Decision and conflict tracing

- Owner decisions and status: `docs/authority/OWNER_DECISION_REGISTER.md` (OD-01…OD-24, OD-O-*).
- Detailed accessible-history index (DSH): `.workspaces/project-consolidation-phase1/audit/HISTORICAL-DECISION-INDEX.md` (D1–D24, C1–C14; MIMO's independent index is separate).
- MIMO independent history: `.workspaces/consolidation-phase1/mimo/MIMO_HISTORICAL_KNOWLEDGE_REVIEW.md`, `MIMO_OWNER_DECISION_INDEX.md`.
- Cross-check of DSH Phase-1 findings and 498 location: `.workspaces/consolidation-phase1/mimo/MIMO_VERIFICATION_OF_DSH_PHASE1.md` (PASS WITH MINOR NOTES; does not authorize Phase 2).
- MIMO P0/P1 stage review: `.workspaces/project-authoritative-baseline-unification/mimo/MIMO_P0_P1_STAGE_REVIEW.md` (PASS WITH MINOR NOTES on its checked scope; does not authorize P2–P7 or approve P1 content).
- Owner P1 comprehensive review of 2026-12-23: directed the v2 revision; its disposition is recorded in the Owner Decision Register OD-23 and the P1 revision report. The subsequent final confirmation and closure process are recorded in OD-24 and the P1 final records. Neither review is replaced by MIMO's verdict.
- P1 revision/final records (in `.workspaces/project-authoritative-baseline-unification/`): `P1-REVISION-REPORT-2026-12-23.md`, `P1_FINAL_CLOSEOUT_REPORT.md`, `P1_OWNER_DECISION_CONFIRMATION.md`, `P1_OPEN_ITEMS_AND_NEXT_PHASE_BOUNDARY.md`, `P1_FINAL_DOCUMENT_SHA256SUMS.txt`, `P1_FINAL_DIFF.patch`. The three `P1-REVIEW-PART*.md` files are v2 review convenience copies and are not final authority; the final authority is the 11 `docs/` files. The earlier `P1-AUTHORITY-RULES-SUBMISSION.md` and single-file package are retained as v1 history. `MIMO_P1_FINAL_AUTHORITY_VERIFICATION.md` was delivered by MIMO on 2026-12-23 with verdict PASS WITH MINOR NOTES.
- Open issues: `docs/history/OPEN_ISSUES_REGISTER.md`.
- Resolution rule: where records conflict, keep both; Owner decides; record the decision and preserve the losing record as historical evidence.

### 3.1 P1 final authority confirmation / closure record (2026-12-23)

- **Owner final confirmation:** `AITUTORS-P1-FINAL-AUTHORITY-CONFIRMATION-AND-CLOSEOUT-01`, recorded in the Owner Decision Register as **OD-24**. The 11 P1 documents were set to `ACTIVE — OWNER-APPROVED` with authority class `AUTHORITATIVE`.
- **`AGENTS.md`:** limited source-format wording amendment applied under Owner authorization; pre/post SHA-256 and exact diff are in `finalization-pre/`, `P1_FINAL_DOCUMENT_SHA256SUMS.txt` and `P1_FINAL_DIFF.patch`.
- **DSH final records:** `P1_FINAL_CLOSEOUT_REPORT.md`, `P1_OWNER_DECISION_CONFIRMATION.md`, `P1_OPEN_ITEMS_AND_NEXT_PHASE_BOUNDARY.md`, `P1_FINAL_DOCUMENT_SHA256SUMS.txt`, `P1_FINAL_DIFF.patch` under `.workspaces/project-authoritative-baseline-unification/`.
- **MIMO final verification:** COMPLETED 2026-12-23 — `PASS WITH MINOR NOTES` (`MIMO_P1_FINAL_AUTHORITY_VERIFICATION.md`); MIMO is read-only; its verdict is not an Owner decision.
- **Owner final P1 closure decision:** PENDING. DSH-side P1 status reads `P1 INCOMPLETE — PENDING OWNER / REVIEW` until Owner final decision; MIMO final verification is now complete.
- **Phase boundary:** P2–P8 NOT AUTHORIZED; P3 remains BLOCKED. No code, data, production, NAS, cleanup or commit/push action was authorized or performed by P1 finalization.

## 4. Superseded/rejected items that must not be silently revived

- Port 6668 (rejected/superseded by 8668).
- Running daily and automated `data_e2e` stacks simultaneously (rejected; shared ports).
- Direct `start_backend.bat` startup (kept as explicit refusal).
- Universal human review as Admission precondition (superseded/rejected; Owner 2026-12-22).
- Visual structure independent special project (rejected 2026-11-21); stored answer text write-back (rejected); shared-key login (rejected); 369 batch publication approval (rejected); treating DeepTutor LearningStore as final authority (rejected as final, remains interim).
- DeepTutor direct QCore DB access as the formal paper-library solution (forbidden by current rule; worktree/fixed-SHA mismatch is OPEN).
- Considering P1 dirty image as a fixed-SHA build or using `.build`/untracked working-tree material in formal build context (prohibited; historical acceptance was with limitations).

## 5. Coverage, gaps and non-claims

- DSH reviewed: AGENTS/rules, memory index (not all checkpoints), selected docs, prior Phase-1 audits, Git/diff, live Windows/NAS state, MIMO phase-1 reports. DSH did not exhaustively read every historical report or DSH session transcript.
- MIMO reviewed its own memory/session records and history; its report is independently preserved under its workspace. DSH does not claim to have performed MIMO's investigation.
- Historical decisions that exist only in old chats may still be missing; this index is a navigation entry and coverage statement, not a proof that all project history has been archived. Gaps are recorded rather than guessed.
- Unknown/old statuses (e.g., some reports say MIMO pending while later Owner records say accepted) remain evidence of the document's time. The Owner Decision Register resolves only items with supporting record; unresolved statuses remain OPEN.
- No historical report, task instruction, MIMO file or evidence file was deleted, moved or rewritten by this P1 work. New files are additive.

## 6. Related current baselines

- P0 freeze report and evidence: `.workspaces/project-authoritative-baseline-unification/P0-FREEZE-REPORT.md`, `audit/`.
- C-08 candidate baseline and evidence: `.workspaces/c08-remediation/evidence/`; current candidate Root `ee1c2cc3...`, DeepTutor `0f40be39...`, Preprocessing `dca741f8...`; existing C-02 candidate Stack image `c02-ee1c2cc3`; Production Cutover NOT AUTHORIZED.
- Source snapshot (untracked source-like files): `.workspaces/project-authoritative-baseline-unification/snapshots/untracked-source-snapshot-2026-12-23.zip`.
- P0 historical docs/memory manifest, original corpus manifest, MinIO S3 inventories, DB counts: P0 `audit/` files.
- `docs/operations/ENVIRONMENT_BASELINE.md`: P0 seed for P2.

## 7. 2026-12-25 C-09 continuity milestone

- Phase-1 historical consolidation: Root `9b7714459` → docs cleanup `78a5f5b`; Preprocessing inventory `fd26663`; historical Jojo/qcore reports (Markdown) and 2026-12-25 memory/checkpoint committed.
- OI-029 code: DeepTutor `a9e3854` then MIMO-hardening `7b550074e`; QCore knowledge-node API in Root `12a90132b`; reports `docs/architecture/AITUTORS-OI029-KNOWLEDGE-IDENTITY-AND-MASTERY-QCORE-BRIDGE-01.md`.
- OI-030 code: Preprocessing `b443efc` → `f86edaf` → `a87f38e5`; report `docs/architecture/AITUTORS-OI030-ADMIN-ANCHOR-BOUNDARY-FIX-01.md`; OI-030 remains OPEN pending final MIMO/Owner closure.
- C-09 final Root SHA, C-02 image tag/digest, Compose SHA and sync matrix are recorded in the C-09 final report; Windows 8668 and NAS historical production are unchanged; Production Cutover NOT AUTHORIZED.
