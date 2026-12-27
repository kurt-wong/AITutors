# Final Unified Baseline — AITutors

- **Task:** `AITUTORS-UNIFIED-DEVELOPMENT-AND-NAS-ARCHITECTURE-CONSOLIDATION-01` — Final Closeout; governance-document solidification by `AITUTORS-UNIFIED-ARCHITECTURE-GOVERNANCE-DOCUMENTS-SOLIDIFICATION-01`
- **Date:** 2026-12-27
- **Executor:** DSH
- **Independent Reviewer:** MIMO — closeout review `PASS WITH DOCUMENTED LIMITATIONS` (`MIMO_UNIFIED_ARCHITECTURE_FINAL_CLOSEOUT_REVIEW.md`); solidification-task review PENDING
- **Decision Authority:** Owner
- **Status:** Unified Architecture: `ACCEPTED WITH DOCUMENTED LIMITATIONS`; **MIMO closeout review** `PASS WITH DOCUMENTED LIMITATIONS`; **MIMO independent review of this solidification task PENDING**; **Owner final documentation acceptance PENDING**
- **C-02 Preprocessing Runtime:** `ACCEPTED WITH DOCUMENTED LIMITATIONS` (Owner Option A)
- **Production Ready = NO**
- **Production Deployed = NO**

> This file is the single current baseline record for the unified development and NAS architecture.
> Historical stage snapshots (`UNIFIED_ENVIRONMENT_AND_CODE_INVENTORY.md`, `UNIFIED_MAINLINE_AND_WORKSPACE_STATUS.md`, `AITUTORS_UNIFIED_ARCHITECTURE_CONSOLIDATION_FINAL_REPORT.md`) remain as evidence of their own stage and do not reflect the current baseline SHAs/status.

---

## 1. Three-repository code baseline (verified read-only 2026-12-27)

| Repo | Local path | Branch | HEAD | Remote verified | Notes |
|---|---|---|---|---|---|
| Root / AITutors | `D:\Project\AITutors` | `main` | `a0489cdb764b7ac25bbb34f6230a63325bbf5951` | `origin/main` = `a0489cdb764b7ac25bbb34f6230a63325bbf5951` ✅ (`ls-remote`) | parent `950ae04648ba155ad8fab266e6b74855069b4b62`; contains TSC `TSC_OCR_PROXY` support + Preprocessing submodule pin |
| DeepTutor | `D:\Project\AITutors\DeepTutor` | `aitutor/deeptutor-integration` | `8b74e70f745ea6835a1dff758f9ec2dc02f1e98a` | `fork/aitutor/deeptutor-integration` = `8b74e70f745ea6835a1dff758f9ec2dc02f1e98a` ✅ (`ls-remote`) | accepted baseline, unchanged this round; `origin` = upstream `HKUDS/DeepTutor` |
| Preprocessing | `D:\Project\AITutors\Preprocessing` | `main` | `a664641270158851c713b166a07de502e594219e` | `origin/main` = `a664641270158851c713b166a07de502e594219e` ✅ (`ls-remote`) | parent `fbb702f57d180726ab93b94315f9e7589f74f046`; pushed and verified |

**Root submodule pointers (verified):**

- DeepTutor gitlink = `8b74e70f745ea6835a1dff758f9ec2dc02f1e98a` ✅ matches DeepTutor baseline
- Preprocessing gitlink = `a664641270158851c713b166a07de502e594219e` ✅ matches Preprocessing baseline

Note: All three working trees contain pre-existing dirty/untracked files; these are preserved and are not part of the committed baseline. No reset/clean/stash/overwrite was performed.

---

## 2. Environment model (single development + single active candidate stack)

### A. Local main development stack — `D:\Project\AITutors`

- The **only** long-term main development source; Root, DeepTutor and Preprocessing are integrated here.
- Windows `8668` is the local runtime entry (verified listening; HTTP probe returns 307 to the login/redirect path).
- No second long-term main development stack is maintained.

### B. Isolated validation area — `D:\Project\AITutors\.workspaces`

- Used only for task-scoped isolated development, validation, build checkouts and evidence.
- **Not** a second main development source.
- Completed workspaces are archived by value; not deleted casually.
- Valid unmerged code must be preserved and separately assessed (see §7).

### C. NAS C-02 candidate runtime stack — `/volume1/AITutor/c02/`

- The **only active candidate deployment stack**.
- Compose project `aitutor-c02`; compose file `/volume1/AITutor/c02/compose/docker-compose.yml` (sha256 `2c47c6507fa78b9dfbe55517d1c2e6f461ef077045afb2c981b0617c08048a49`, identical to local mirror `c02-compose.yml`).
- 9 running containers, all healthy (**DSH-reported**, read-only NAS inspection 2026-12-27; MIMO did not independently execute `docker ps` — see `MIMO_UNIFIED_ARCHITECTURE_FINAL_CLOSEOUT_REVIEW.md` §3.3): C02-gateway, C02-core, C02-deeptutor, C02-runner-admin, C02-runner-jojo, C02-postgres, C02-minio, C02-redis, C02-preprocessing.
- Real chain verified: Preprocessing → QCore Admission → Review/Publication → Student API → DeepTutor Practice.
- **Current status: `ACCEPTED WITH DOCUMENTED LIMITATIONS`; NOT Production Ready; NOT Production Deployed.**

### D. Historical production stack — `/volume1/AITutor/production/`

- Historical `aitutor-production` environment; **8 containers, all healthy** (**DSH-reported**, read-only NAS inspection 2026-12-27; not independently verified by MIMO — see `MIMO_UNIFIED_ARCHITECTURE_FINAL_CLOSEOUT_REVIEW.md` §3.3): Aitutor-gateway, Aitutor-core, Aitutor-deeptutor, Aitutor-runner-admin, Aitutor-runner-jojo, Aitutor-postgres, Aitutor-minio, Aitutor-redis.
- Historical data, databases, object storage, backups and restore capability are retained.
- **Retirement status: `RETIREMENT NOT AUTHORIZED`** (independent direction A; see §9).
- Must not be stopped or deleted before an independent backup-restore drill, external dependency check and Owner Go/No-Go.

---

## 3. C-02 deployment baseline mapping (images ↔ compose ↔ three-repo baseline)

| Component | Image | Provenance / baseline |
|---|---|---|
| core | `aitutor-core:c02-950ae04-tscocr` | built on `aitutor-core:c02-950ae04` (Root `950ae046…` clean build) with TSC `config.py` override from `a0489cdb…` (`TSC_OCR_PROXY=direct`); C-02 env sets `TSC_OCR_PROXY=direct` |
| deeptutor | `aitutor-deeptutor:c02-950ae04` | built from clean build checkout at Root `950ae046…` (DeepTutor gitlink `8b74e70f…`) |
| runner | `aitutor-runner:c02-950ae04` | built from same clean build checkout (DeepTutor `8b74e70f…`) |
| preprocessing | `aitutor-preprocessing:c02-950ae04` | built from Preprocessing main `a6646412…` (`Dockerfile.c02`, `c02_service.py` incl. M1 image-assets packaging); build log `build-preprocessing-c02.log` |
| infra | `nginx:1.27-alpine`, `postgres:16.15`, `quay.io/minio/minio:RELEASE.2025-09-07T16-13-09Z`, `redis:8.10.1-alpine` | pinned in compose |

- Compose `AITUTOR_VERSION`-parameterized tags resolved by running containers to `c02-950ae04` (`c02.env` not readable by the deploy account — permission denied, not escalated).
- NAS holds no Git checkout of the three repos; it runs images built from the Windows clean build checkout; `/volume1/AITutor/c02/build-provenance/` is the provenance area.
- Observation: `build-provenance.json` there still describes the earlier `c02-eedfcb5a` build; `c02-950ae04` provenance is recorded in the local build log and governance docs. Not a blocking defect, recorded for transparency.

---

## 4. Accepted outcomes (as previously accepted; not reopened)

| Outcome | Accepted status |
|---|---|
| Phase A | ACCEPTED WITH DOCUMENTED LIMITATIONS |
| Phase B | ACCEPTED WITH DOCUMENTED LIMITATIONS |
| Phase C Candidate Baseline | ACCEPTED WITH DOCUMENTED LIMITATIONS |
| C-01 | ACCEPTED WITH DOCUMENTED LIMITATIONS |
| C-09 | ACCEPTED WITH DOCUMENTED LIMITATIONS |
| OI-029 | ACCEPTED, closed |
| OI-029 C-02 Mapping / Practice / LML | ACCEPTED WITH DOCUMENTED LIMITATIONS |
| C-02 Preprocessing Runtime | ACCEPTED WITH DOCUMENTED LIMITATIONS |
| C-02 Git solidification | COMPLETE / MIMO PASS |

OI-029, M1 and D7 are closed/accepted and are **not** to be reopened as pending work.

---

## 5. C-02 Runtime acceptance and open items

- **Owner decision:** Option A — `ACCEPTED WITH DOCUMENTED LIMITATIONS`.
- **MIMO overall final review:** `PASS WITH DOCUMENTED LIMITATIONS` (`MIMO_C02_RUNTIME_OVERALL_FINAL_REVIEW.md`, 2026-12-27).
  - M1 figure-image `image_assets`: CLOSED.
  - D7 regression: PASS WITH DOCUMENTED LIMITATIONS.
  - Formal Review/Publication + Student API + DeepTutor Practice/Attempt/Evidence: PASS.
  - Failure matrix: PASS WITH DOCUMENTED LIMITATIONS, 2 cells explicitly OPEN.
- **Two OPEN items retained:**
  1. Admission failure + transaction rollback isolation test — NOT FULLY EXERCISED.
  2. True worker timeout boundary test — NOT FULLY EXERCISED.
- **Known retained failures:** large DOCX `be39587fdbef49848107bf6cfcd401c1` (LLM `max_tokens=16000` truncation, failed); 75KB DOCX `8c8f7601dd6f40e18b92943e8f8b095f` (failed, attempts=3); old image task `ca85ef5e6e50441caeed7dc6d7c6cef9` pre-M1 `map_failed=3` (superseded by M1 fix).
- New AI candidates default to `pending_review / unpublished`; only the designated test question went through the formal Review/Publication path.
- **Production Ready = NO; Production Deployed = NO.**

### Git solidification evidence (2026-12-27)

- Root: `git push origin main` → `950ae0464..a0489cdb7  main -> main`; re-verified `ls-remote origin refs/heads/main` = `a0489cdb764b7ac25bbb34f6230a63325bbf5951`; local `HEAD` = `origin/main`; worktree dirty files untouched.
- Preprocessing: `ls-remote origin refs/heads/main` = `a664641270158851c713b166a07de502e594219e` (pushed before; re-verified).
- DeepTutor: fork branch `aitutor/deeptutor-integration` = `8b74e70f745ea6835a1dff758f9ec2dc02f1e98a`; unchanged.
- Network note: local `.git/config` still pins `http.proxy=http://127.0.0.1:58182` (port not listening); git network operations need `-c http.proxy= -c https.proxy=` override; TUN fake-ip route makes GitHub connections intermittently reset. No remote URL was altered; no history rewritten.
- Details: `C02_GIT_SOLIDIFICATION_TASK_REPORT.md`.

---

## 6. Final governance documents and their Git status

- The final governance baseline documents under `.workspaces/oi029-integration/architecture-consolidation-01/` are **solidified in Root main** by task `AITUTORS-UNIFIED-ARCHITECTURE-GOVERNANCE-DOCUMENTS-SOLIDIFICATION-01` in one scoped commit (commit SHA / remote verification recorded in `GIT_COMMIT_AND_PUSH_EVIDENCE.md`; see `FINAL_GOVERNANCE_DOCUMENT_STATUS.md` for the itemized list).
- During the closeout round they were untracked; the Owner's separate Git-solidification authorization was required and is fulfilled by the above task. **Code push completion alone was not treated as governance-document inclusion.**
- Only the enumerated governance Markdown files were committed. Historical stage snapshots, MIMO review evidence, JSON artifacts, build logs, image tarballs and all other `.workspaces` worktree/build content remain untracked and are not part of the commit.

---

## 7. Preserved unmerged code — Knowledge Canonical overlay

- Path: `.workspaces/oi029-runtime-evolution/worktrees/root` (HEAD `d83e98631661c21817bb39fe88f50a32b427bd13`, **not** an ancestor of current main).
- Six unique unmerged files, **preserved and not merged/deleted/overwritten** (verified 2026-12-27; hashes in `UNIFIED_ARCHITECTURE_FINAL_CLOSEOUT_REPORT.md`):
  - `Knowledge Intelligence/Knowledge Canonical/knowledge_canonical/__init__.py`
  - `Knowledge Intelligence/Knowledge Canonical/knowledge_canonical/api.py`
  - `Knowledge Intelligence/Knowledge Canonical/knowledge_canonical/evolution.py`
  - `Knowledge Intelligence/Knowledge Canonical/tests/test_knowledge_evolution.py`
  - `Knowledge Intelligence/Knowledge Canonical/tests/test_knowledge_evolution_api.py`
  - `Question Core/tests/test_mimo_mapping_pipeline.py`
- Other dirty/untracked **code** files in that worktree were verified against main where applicable; they match main content exactly (already-merged source), so the six above are the only unmerged code delta.
- **Two worktree-only evidence Markdown documents are not present in main (not in the Root main commit; they exist only as untracked files) and remain preserved as separate historical evidence:**
  - `docs/architecture/AITUTORS-OI029-KNOWLEDGE-FOUNDATION-RUNTIME-INTEGRATION-AND-CONTINUOUS-EVOLUTION-01-REPORT.md`
  - `docs/architecture/AITUTORS-QCORE-KNOWLEDGE-MAPPING-RUNTIME-INTEGRATION-AND-MASTERY-LOOP-01-COMPLETION.md`
- **The six identified effective unmerged code files remain preserved and unchanged. No merge, deletion, overwrite or integration was performed.**
- Status: `PENDING INDEPENDENT INTEGRATION ASSESSMENT` — technical input for Knowledge Intelligence / Knowledge Foundation evolution, **not** part of C-02 Preprocessing Runtime scope.

---

## 8. Protected assets (read-only confirmed 2026-12-27; not modified)

- Historical `aitutor-production`: running, 8/8 containers healthy (DSH-reported; not independently verified by MIMO); data roots `/volume1/AITutor/production/data/{postgres,minio,deep-tutor,qcore-assets,redis,retrieval-index,tsc}`; backups directory retained.
- Historical QCore counts (known inventory, not rescanned this round): Questions **229,004**; Revisions **246,662**; Instances **229,004**.
- T8 498 candidate ledger: `.workspaces/pre-c02-residual-remediation/T8_498_PROTECTED_LIST.csv` = 498 data rows (499 lines incl. header); preserved.
- Local `.acceptance` (230,302 files), `.backups` (317 files), `.build` (3,077 files): present, not cleaned.
- NAS C-02 OI-029 artifacts preserved: `oi029-final-completion/` (incl. `11_FINAL_COMPLETION_REPORT.md`, `12_REAL_QUESTION_IMPORT_ADDENDUM.md`, `13_REAL_LML_ADDENDUM.md`, `14_FINAL_CONSOLIDATED_REPORT.md`, `evidence/preprocessing/` — 7 items incl. the 5 required evidence files).
- Windows `8668`: listening on `0.0.0.0:8668` / `127.0.0.1:8668`; HTTP probe returned 307 (not modified).
- 228k historical question backfill: **not executed** (independent work).

---

## 9. Follow-up independent directions (scope only; not started)

| Direction | Goal | Prerequisites / rules | Current status |
|---|---|---|---|
| A. Historical production stack retirement evaluation | Assess whether the historical stack can be stopped once data is recoverable, external dependencies confirmed and C-02 takeover proven | Full backup-restore drill; external dependency check; data/file integrity verification; C-02 capability takeover check; independent Go/No-Go report; Owner authorization | `NOT STARTED / NOT AUTHORIZED` |
| B. Knowledge Canonical Evolution integration | Properly integrate the 6 files and establish a formal basis for continuous Knowledge Canonical evolution | Continuous evolution; stable identity; source traceability; reviewable/revertible changes; Candidate never auto becomes Confirmed; no second knowledge system | `PENDING INDEPENDENT INTEGRATION ASSESSMENT` |
| C. Historical QCore data governance | Independently plan identity/version/instance and data-integrity governance for historical questions | Keep QCore formal fact boundary; no Embedding auto-merge; no backfill changing accepted data; verification and rollback plan first | `NOT STARTED` |
| D. Production Readiness / Cutover | Only after system capability, data safety, recovery, monitoring and acceptance conditions are met and Owner authorizes | Same as A plus cutover plan and rollback | `NOT AUTHORIZED` |

All four are excluded from this closeout's execution scope and are not auto-started.

---

## 10. Remaining limitations / observations

- 2 OPEN failure-matrix cells (rollback isolation; worker timeout boundary).
- C-02 Runtime accepted with limitations; not Production Ready / not Production Deployed.
- Governance baseline documents are solidified and pushed by task `AITUTORS-UNIFIED-ARCHITECTURE-GOVERNANCE-DOCUMENTS-SOLIDIFICATION-01` (see `FINAL_GOVERNANCE_DOCUMENT_STATUS.md`); evidence materials remain untracked.
- `c02.env` not readable by deploy account for env verification (permission denied; not escalated) — `AITUTOR_VERSION=c02-950ae04` inferred from running containers.
- NAS `build-provenance.json` has not been refreshed for the `c02-950ae04` images (provenance is in local build log/these docs).
- Local git proxy config points to dead `127.0.0.1:58182`; needs override or repair.
- Historical production retirement remains blocked/unauthorized.

---

## 11. Review and closure status

- C-02 MIMO final review: **PASS WITH DOCUMENTED LIMITATIONS** (received).
- Closeout MIMO review: **PASS WITH DOCUMENTED LIMITATIONS** (`MIMO_UNIFIED_ARCHITECTURE_FINAL_CLOSEOUT_REVIEW.md`, independently authored by MIMO; DSH does not author or self-sign it). The two documentation accuracy defects it identified (§3.1 dirty/untracked attribution; §3.2 early-review label) are corrected in this governance baseline; the §3.3 verification-coverage gap (live container health is DSH-reported, not MIMO-verified) is stated explicitly above.
- Governance-document solidification: performed by task `AITUTORS-UNIFIED-ARCHITECTURE-GOVERNANCE-DOCUMENTS-SOLIDIFICATION-01` (single scoped commit, pushed; evidence in `GIT_COMMIT_AND_PUSH_EVIDENCE.md`).
- Owner final documentation acceptance: **PENDING** — Owner decides after MIMO independent review of the solidification task.
- DSH suggests: `UNIFIED DEVELOPMENT AND NAS ARCHITECTURE — ACCEPTED WITH DOCUMENTED LIMITATIONS`; `PRODUCTION READY = NO`; `PRODUCTION DEPLOYED = NO`.

---

## 12. Historical production

`aitutor-production` remains running and untouched. No historical data volume/backup deleted. Retirement requires separate backup/restore and Owner approval.
