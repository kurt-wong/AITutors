# Open Issues Register

- Status: **ACTIVE — OWNER-APPROVED**
- Date: 2026-12-23
- Owner confirmation: 2026-12-23 — AITUTORS-P1-FINAL-AUTHORITY-CONFIRMATION-AND-CLOSEOUT-01 (OD-24)
- Authority class: AUTHORITATIVE
- Revision: 2026-12-23 — P1 final authority confirmation (v3); see `P1_FINAL_CLOSEOUT_REPORT.md` and `P1_FINAL_DIFF.patch`
- Revision history: v1 initial draft (2026-12-23) → v2 Owner P1 review revision (2026-12-23) → v3 final Owner confirmation (2026-12-23)
- Code/data baseline: NOT FINAL — P0 snapshot only; P2 six-dimensional baseline NOT AUTHORIZED/pending
- Scope: P0-established open issues relevant to the unified baseline/runtime restoration. It does not create a task or grant authorization.
- Legend: phase = where resolution is expected; `Owner?` = an Owner decision or explicit authorization is needed before the relevant change; Status is `OPEN` unless stated.
- Detailed evidence: `.workspaces/project-authoritative-baseline-unification/P0-FREEZE-REPORT.md`, `audit/`, and `mimo/MIMO_P0_P1_STAGE_REVIEW.md`, `MIMO_P1_REVISION_REVIEW.md`, `MIMO_P1_LINE_BY_LINE_CONFIRMATION.md`; prior history: `.workspaces/project-consolidation-phase1/`; MIMO: `.workspaces/consolidation-phase1/mimo/`.

## Priority and dependency summary (read before the tables)

This summary is an aid to sequencing, not an authorization or a requirement to close every OPEN item before proceeding. “High” here is a priority tier, not the P0 stage.

| Priority tier | Issue IDs | Blocking / dependency effect |
|---|---|---|
| High — P3 promotion blockers | OI-001, OI-002 | Must be fixed in formal code, candidate rebuilt from clean SHA and re-accepted before any P3 promotion. |
| High — Windows production reliability | OI-003, OI-004, OI-015; OI-016 optional | `OI-003`/`OI-015` implementation needs separate Owner authorization; low-risk read-only investigation may run in parallel with P0/P1. `OI-004` needs firewall/routing verification. `OI-016` audit is optional/deferred. |
| P1 — formal code baseline | OI-008, OI-009, OI-010, OI-011, OI-020 | Required to establish a reproducible formal code/build baseline; do not block documentation or unrelated verification. |
| P1 — baseline data/contract | OI-006, OI-012, OI-013, OI-021 | Need recording/reconciliation in P2/P4; `OI-006`/`OI-013` cleanup would require Owner approval. Not all block code integration. |
| P1 — 498 protection / cleanup | OI-007 | Protection is immediate; Owner sign-off on the full ID list is required before cleanup/migration; not a code-baseline blocker. |
| P1 — NAS deployment assets | OI-014 | Reconcile after formal source/architecture fixes; rebuild/deploy needs Owner authorization. |
| P1 — multi-format formal acceptance | OI-005, OI-024 | Requires implementation, real samples and any paid-call budget; blocks final multi-format acceptance, not all baseline work. |
| P2/P5 — historical documentation cleanup | OI-018 | Old report statuses/untracked reports remain historical cleanup; not a P1 gate. Cleanup/archival needs Owner authorization and must preserve history. |
| Later / final acceptance / product | OI-022, OI-023, OI-025, OI-026, OI-027 | Known limitations, final acceptance gates and future product directions. Do not convert them into new governance gates or delete their data. |

Note: P1 formal confirmation was recorded on 2026-12-23 (OD-24); OI-028 is resolved by the limited `AGENTS.md` source-format wording amendment. P2 remains **NOT AUTHORIZED**; MIMO final P1 verification completed 2026-12-23 (PASS WITH MINOR NOTES); Owner final closure remains pending, not tracked as a technical OI here. P3 remains BLOCKED.

## 1. Architecture and runtime

| ID | Issue | Evidence / current fact | Needed action | Phase | Owner? | Status |
|---|---|---|---|---|---|---|
| OI-001 | NAS Candidate cross-container Retrieval fails: DeepTutor→`core:8810` connection failure / curl 000 | P0 §3; fixed core Retrieval binds 127.0.0.1; env host/port support only in Windows worktree (not committed); prior 189-package acceptance did not cover this path | Fix source/env support in formal baseline, rebuild candidate from clean SHA, test core/cross-container/business retrieval; do not promote P3 before pass | P4/P6 | Yes for production/NAS build & deployment | OPEN |
| OI-002 | Paper Library QCore DB boundary mismatch: worktree DT calls QCore `/internal/paper-library`; fixed SHA DT uses psycopg2 + `QCORE_DATABASE_URL`; fixed core image lacks internal API | P0 source check; prior audit; current P0 | Decide formal API owner/contract (QCore API), implement/commit both sides, remove direct DB as formal solution, integration tests, rebuild | P4/P6 | Yes for formal design/build | OPEN |
| OI-003 | Windows production service lifetime: 2026-12-23 502 left Docker infra running while host processes vanished; DSH Desktop restart inside window; process→Job/session relationship not proven; Startup item currently only logon mechanism | Incident report; P0 process ancestry; MIMO root-cause PROBABLE/UNPROVEN | Read-only investigation may proceed in parallel with P0/P1; implementation needs separate Owner authorization. Define/test a persistent lifecycle mechanism (Task Scheduler logon task/service/watchdog by Owner choice), test DSH shutdown, logoff/logon, reboot, partial failure, duplicate start, misconfiguration; start production not from agent sessions | P4 | Yes for implementation system-level/service/watchdog/audit choices | OPEN |
| OI-004 | Actual Windows listeners include `0.0.0.0:3782` and `0.0.0.0:18010`, while 8668 is the sole authoritative entry and comments describe loopback-only operation; LAN reachability from NAS returned connect_ex 11 | P0 netstat, script/command lines, NAS check | Verify Windows firewall/routing, ensure 8668 remains the sole authorized access path; fix binding/reverse-proxy policy only with Owner authorization; no change made | P4 | Yes if changing production binding/firewall | OPEN |
| OI-015 | `scripts/start-aitutors-runtime.ps1 -Stop` port list omits 8810; both daily/test launchers share ports; `-Stop` can kill wrong stack; scripts uncommitted; daily script cannot prove which home serves 18010/3782 | P0/prior lifecycle audit | Add 8810, ownership/guard checks, explicit role/port ownership, tests; commit through formal baseline process | P4/P3 | Yes for production behavior change | OPEN |
| OI-016 | Windows process auditing/attribution is absent (4688/ScriptBlockLogging etc.); enabling audit policy is system-level | Incident review | Owner decides whether to authorize audit policy as future diagnostic; not enabled now | P4/later | Yes | OPEN (deferred) |
| OI-014 | NAS live compose SHA `0f27dee4...` / env `6c084b03...` differs from repo copy (`C515357C...` for Windows `Infrastructure/deploy/nas`); candidate images have historical labels/deploy-assets | P0 snapshot | Reconcile live vs repo deployment assets after formal source/retrieval/paper-library decisions; record image/build provenance; rebuild candidate | P2/P6 | Yes for NAS deployment/rebuild | OPEN |

## 2. Source, build and Git baseline

| ID | Issue | Evidence / current fact | Needed action | Phase | Owner? | Status |
|---|---|---|---|---|---|---|
| OI-008 | DeepTutor fixed SHA vs production worktree: 52 modified tracked files, 47 source-like untracked files, 3 P1-only variants (CSRF guard in `api/main.py`, relative-path behavior in `tool_runtime.py`, workdir in `exec_tool.py`) unresolved | P0 Git snapshot; prior DEEPTUTOR-P1-VS-FIXED-SHA-AUDIT | Per-file classification preserved as evidence; decide final SHA/subset; add tests for variants; no reset/clean before reviewed commit | P2/P3 | Yes (baseline decision/commit scope) | OPEN |
| OI-009 | Root production code uncommitted: `paper_library_api.py` untracked; `student_api_server.py`, `Retrieval/server.py`, startup scripts modified; Preprocessing has 10 modified + 1,013 source-like untracked (incl. 12 `exam_import` modules) | P0 Git snapshot; current source checks | Review and integrate required production/tooling changes into formal GitHub baseline under authorization; do not delete untracked as junk | P2/P3 | Yes (commit/push scope) | OPEN |
| OI-010 | Windows 8668 production runs dirty worktree, not committed SHAs; Git baseline incomplete across root/DeepTutor/Preprocessing | P0/P1 history | Establish reproducible clean SHA baseline and build; design rollback/backup before replacing production code | P3/P6 | Yes (production deployment) | OPEN |
| OI-011 | Historical P1 image was built from dirty `ctx2` snapshot (46 tracked changes + 23 new source modules), not fixed SHA; provenance partly verified; P1-only variants may be lost if not resolved | Prior DSH audit; P0 history | Preserve P1 rollback asset and snapshot; resolve variants and rebuild from formal SHA; record OCI revision/build context | P2/P6 | Yes for baseline/rebuild | OPEN |
| OI-020 | Build traceability not yet complete: no OCI label/image trace chain from final formal SHA→clean context→digest→container for all current images; `latest`/dirty context risks | P0 images; prior reports | Build from formal SHAs with clean context; record SHA, Dockerfile, dependencies, labels, digests, logs, tests; forbid untracked build context | P6 | Yes (build/deploy) | OPEN |

## 3. Data, MinIO and protection

| ID | Issue | Evidence / current fact | Needed action | Phase | Owner? | Status |
|---|---|---|---|---|---|---|
| OI-006 | MinIO historical 621→661 file count lacks historical object-level baseline; `.minio.sys` churn; object versioning not yet verified; current S3 counts differ from filesystem counts | P0: Windows 162 objects / NAS 196 objects; prior 606 bucket-file figure; `.minio.sys` 47 files on NAS; current/prior snapshots | Compare object key/size/ETag/version/time; distinguish system metadata; produce independent object-level report; no deletion | P4 | No for read-only verification; Yes for any cleanup | OPEN |
| OI-013 | Orphan MinIO object `materials/lm-e3c9542eceee3768/original.pdf` (436,842 B, ETag `e0d8ccc0...`) exists in both Windows and NAS learning-materials buckets but has no LML `material` row | P0 comparison (Windows 160 objects/159 rows; NAS 194/193); same key/size/ETag | Understand origin/need; keep protected; reconcile with LML data without deletion; include in object-level report | P4 | Yes if any deletion/cleanup | OPEN |
| OI-007 | 498 T8-frozen candidate protection: operational difference located but no Owner-approved full ID list/provenance sign-off; protection is immediate | P0/MIMO: published 228,492 both; NAS unpublished 512, Windows 14; 498 = NAS unpublished beyond Windows; review-state 499 pending_review + 13 not_ready for 512 to be confirmed; T8 consistency | Export complete 498 IDs; compare to original T8 task/source; record each current DB state on both; Owner sign-off on protected list; no state change. Do not equate “located” with data sign-off | P2/P5 | Yes (sign-off) | OPEN (located, not signed; protection continues) |
| OI-012 | LML database naming/boundary: LML lives in `qcore_dev_test.learning_materials`; working-tree DT requires `LEARNING_MATERIAL_DB_URL`; fixed SHA derives/uses QCore DB URL in some paths; do not confuse with formal QCore data | Prior DSH C5; MIMO and NAS deployment plan; P0 counts | Document canonical LML DB/URL and exact read boundary; keep data separate; align working-tree/fixed-SHA code or decide baseline; do not rename/migrate DB without Owner | P2/P4 | Yes if DB name/migration changed | OPEN |
| OI-021 | Windows vs NAS data differ (QCore 228,506 vs 229,004; LML 159/12,973/19,225 vs 193/13,817/20,440; DeepTutor data independent) and must not be assumed equal | P0 DB queries; 498 definition | Keep environment/source labels in every comparison; do not copy/merge formal data; P2 records separate six-dim data baselines | P2 | No for read-only; Yes for any copy/migration | OPEN (expected difference, needs documentation) |

## 4. Preprocessing and multi-format

| ID | Issue | Evidence / current fact | Needed action | Phase | Owner? | Status |
|---|---|---|---|---|---|---|
| OI-005 | Native multi-format support not demonstrated for JPG/TIFF/BMP source documents; repository inventory supports only `.doc/.docx/.pdf`; prior 189 packages cover PDF/DOCX only | P0 source check; MIMO Owner 2026-12-15/22; task §8.4 | Implement/support acceptance for JPG/TIFF/BMP directly as source pages (not via DOCX→PDF), with real independent samples, Source/Asset evidence, Manifest expressiveness, Composite/Admission/idempotency, failure states; preserve originals; no parallel path | P4/P7 | Yes if paid OCR/LLM budget or production data; implementation/acceptance authorization needed | OPEN |
| OI-022 | MD dual-track (sealed R1 copy vs Ocr-markdown working copy) lacks automatic consistency check; `extra_image_blocks` has no code rebuilder; image-answer/composite ownership contract gaps remain | PREPROCESSING_AND_ADMISSION_RULES.md §10; prior audits | Treat as known technical gaps; assess only with evidence and task authorization; do not expand into full refactor; do not delete historical assets | P4/future | Maybe for scope/budget | OPEN |
| OI-023 | Single package/admission exceptions (e.g., 16 map_failed source gaps, 2 excluded-duplicate unresolved, 008-b002 L1501) remain closed-task limitations; not to be “fixed” by relaxing rules or deleting source | FINAL-CLOSEOUT/DB9; MIMO open | Preserve as explicit unresolved/limitations; only a new evidence-based task may modify; do not let them block unrelated baseline work | future | Yes if new task | OPEN (historical limitations) |
| OI-024 | Full paid OCR/LLM/acceptance budget not defined for P4/P7 multi-format and end-to-end real tests | Current task §14.11; project history | Owner approves budget/scope before paid calls; mock vs real separated; no unauthorized calls | P4/P7 | Yes | OPEN |

## 5. Documentation, knowledge and acceptance

| ID | Issue | Evidence / current fact | Needed action | Phase | Owner? | Status |
|---|---|---|---|---|---|---|
| OI-018 | Historical report status conflicts and untracked reports remain; some old reports contain stale “MIMO pending/DeepTutor no change” statements. P1 authority is now confirmed; this is not a P1 gate. | P0 docs manifest; prior C1/C8; MIMO/DSH verification; Owner final confirmation OD-24 | Future documentation cleanup/archival only with Owner authorization; keep old reports as evidence; no bulk deletion; P1 authority docs take precedence over historical reports | P2/P5 | Yes for cleanup/archival | OPEN (historical cleanup only) |
| OI-028 | prior (pre-restructure) `AGENTS.md` §1 previously said “original PDF” as sole content fact source, while OD-01/OD-13 clarify original source files including PDF/DOC/DOCX/JPG/TIFF/BMP | prior (pre-restructure) `AGENTS.md` §1; Owner final confirmation 2026-12-23 (OD-24) | **RESOLVED 2026-12-23** — limited Owner-authorized source-format wording amendment applied; other AGENTS.md rules unchanged; evidence in `P1_FINAL_DIFF.patch` and final SHA-256 sums. Further AGENTS.md changes require a new Owner decision. | P1 (closed) | — | RESOLVED |
| OI-025 | Acceptance requirements for final project not yet met: Windows real business flows, lifecycle/rollback tests, NAS independent candidate flows, MinIO/object and 498 sign-off, multi-format real evidence | Task §11; P0 baseline shows several blockers | Execute P4–P7 only after staged authorization; bind real tests, not health-only; MIMO and Owner final acceptance | P4–P7 | Yes (stage authorization/final) | OPEN |
| OI-026 | Knowledge mapping/subjective grading/multi-user isolation and other product open items remain (ungraded semantics, 7/169 lexical mapping, qcore-practice single-user key) | `.agents/memory/MEMORY.md` §6; MIMO open issues | Do not mark as resolved or delete their data; future Owner product tasks | future | Yes | OPEN (outside this P1) |
| OI-027 | Target unified learning-data authority in QCore (and student-upload second entry) not implemented; current DeepTutor SQLite is interim authority | OD-05; MIMO open issues | Keep as TARGET, not implemented; do not migrate/delete current learning data; future task | future | Yes | OPEN |

## 6. What was resolved/advanced in P0/P1

- **498 located operationally** by MIMO and confirmed in the current Owner instruction: 229,004 − 228,506 = 498; published 228,492 both; owner sign-off/list export remains open.
- **P3 cross-container Retrieval** was independently reconfirmed failing in P0; it had been missed by prior 189-package acceptance. It remains a blocker, not a resolved item.
- **Current MinIO S3 object baselines** for Windows (162) and NAS (196) and the orphan object are new; historical object-level proof remains open.
- **P0 source/Git/data/runtime snapshot** is established. No cleanup, production change, commit/push or migration was performed. P3 remains BLOCKED; Windows 8668 remains sole authoritative production.
- **Owner P1 comprehensive review (2026-12-23, OD-23):** P0 freeze accepted as baseline evidence; P1 structure accepted; P1 content accepted for revision; a focused revision was applied as v2. The subsequent Owner final confirmation is recorded in the next bullet. The Windows-reliability read-only investigation may proceed in parallel with P0/P1, but implementation still requires separate authorization.
- **Owner final P1 confirmation (2026-12-23, OD-24):** 11 P1 documents set to `ACTIVE — OWNER-APPROVED` / `AUTHORITATIVE`; limited `AGENTS.md` source-format wording amendment applied; OD-08/09/12/14/16/17 confirmed; MIMO final verification completed 2026-12-23 (PASS WITH MINOR NOTES); P1 closure still pending Owner final decision. P2–P8 remain NOT AUTHORIZED; P3 remains BLOCKED.

## 7. Related

- `docs/authority/OWNER_DECISION_REGISTER.md`
- `docs/operations/RUNTIME_AND_DEPLOYMENT_OVERVIEW.md`
- `docs/domain/DATA_AUTHORITY_AND_PROTECTION.md`
- `docs/preprocessing/PREPROCESSING_AND_ADMISSION_RULES.md`
- `.workspaces/project-authoritative-baseline-unification/P0-FREEZE-REPORT.md`

## 8. 2026-12-25 current-state addendum (C-08 candidate baseline; P0/P1 history preserved)

The P0/P1 issue rows above remain historical records. The following current issues are added from the
2026-12-25 real-learning continuity review; no existing issue is silently closed or renumbered.

| ID | Issue | Current evidence (2026-12-25) | Needed action | Owner? | Status |
|---|---|---|---|---|---|
| OI-029 | Mastery Path / LML knowledge points are not yet connected to current QCore questions and student evidence. | LML native sources are live in 3 Mastery topic paths (21/36/39 KPs; 26 topic sources; current LML 159/12,973/19,225). QCore Student API exposes a file-derived lexical `knowledge_mappings` artifact for only 169 historical questions (162 mapped; 7 no_match; 228,506 current QWindows questions), and DeepTutor QCore practice consumes that mapping for `knowledge_point_id`. DeepTutor Mastery Path topic generation does not consume QCore question IDs/knowledge nodes; the 3 topic paths have 0 learning evidence/attempts. The separate `student-papers` path has 1,870 evidence/1,821 attempts, all with empty `knowledge_point_id`. | Keep existing LML/QCore/practice components; define a bounded reuse plan for mapping current QCore questions and linking error/mastery evidence to the same knowledge nodes before any new feature/schema work. Do not create a second knowledge graph. | Yes for schema/contract/backfill scope | OPEN |
| OI-030 | C-03 deterministic admin-prefix heuristic can still misclassify genuine passages. | C-08/`dca741f8` fixed the 2023 target (19/19 standalone) and documented the residual: anchor terms (`注意事项|本试卷|准考证|2B铅笔|黑色签字笔`) can occur in a legitimate passage; MIMO reproduced a passage containing `准考证` losing Standard B. LLM understanding uses full line-plane context (`llm_understanding.build_prompt`) and does not use the deterministic anchor heuristic; deterministic `segment.py` (batch/dual_source) still has the heuristic. | Prefer LLM/full-context handling or a leading-block design over adding keyword exceptions; add explicit regression coverage before production acceptance. Candidate-stage acceptance preserves the documented residual. | Yes for production acceptance/hardening | OPEN |
| OI-031 | Current candidate-only C-02/Windows production distinction and scope limits need to remain visible. | C-02 candidate is `c02-ee1c2cc3` (8 healthy; QCore 7/8; LML 2/3/3); Windows 8668 remains historical production (228,506/246,164; LML 159/12,973/19,225) and was not updated by C-08; NAS historical production remains `baseline-e502` (229,004/246,662; 193/13,817/20,440). C-07 candidate readiness `READY WITH DOCUMENTED LIMITATIONS`; Production Cutover NOT AUTHORIZED. | Keep C-02 records labeled candidate; do not treat P0/P1 or C-02 counts as production switch evidence. | Yes for any production promotion | OPEN (protection) |

## 9. 2026-12-25 C-09 implementation addendum (rows above preserved)

- **OI-029 remains OPEN / PARTIALLY_VERIFIED.** C-09 added an explicit Mastery `KnowledgePoint.qcore_node_ids` link field (local IDs preserved), QCore-owned `GET /student/knowledge/{node_id}/questions`, DeepTutor `knowledge_bridge.py`, an explicit-link API, a Mastery-path QCore-question endpoint, and optional target-Mastery evidence recording from QCore practice. Isolated real-data E2E passed for one real LML-grounded KP and real QCore API questions; 0 production links were written. Dry-run: 96 KPs, 283 nodes, 169 mapped questions, 0 exact-name matches, 44 substring candidates, 52 no-name candidates. MIMO's first review found H1 (route Response decode) and H2 (ungraded→graded mastery TypeError); both fixed in DeepTutor `7b550074...`, plus M2 node-link validation and M4 evidence node field. M3 (linked attempts absent from default QCore-practice reader routes) and M6 (per-book request_id scoping) remain documented limitations. Full 228,506-question mapping and production backfill remain unauthorized/unimplemented; Owner mapping policy is needed. Do not mark OI-029 closed on this evidence.
- **OI-030 remains OPEN pending final MIMO/Owner closure.** Preprocessing `b443efc` → `f86edaf` → `a87f38e` restrict global anchor stripping to a leading short prelude and separate strong/weak admin terms, including full-sentence `本试卷/考生须` preludes. Local regression: 27 passed, 1 skipped; 2023 target 19/19/0; new first-line `准考证`, later `注意事项`, weak-only admin prelude and `考试时间安排表` boundary tests. MIMO re-review: PASS WITH DOCUMENTED LIMITATIONS; its full-sentence prelude residual was fixed in `a87f38e` with test. C-03 target remains valid; LLM path unchanged. Final sync review/Owner closure still required.
- **OI-031 scope note remains OPEN (protection).** C-09 carries the previous C-08 candidate; final candidate/C-02 tag and digest are recorded in the C-09 final report after build. Windows 8668 and NAS historical production remain separate and were not switched; Production Cutover NOT AUTHORIZED.
- **Inventory image fix (`fd26663`)** is committed and verified through synthetic inventory→batch image listing→parse/Manifest; this does not claim OCR correctness or full same-sample OCR→LLM→Manifest chain.
