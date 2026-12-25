# Runtime and Deployment Overview

- Status: **ACTIVE — OWNER-APPROVED**
- Date: 2026-12-23
- Owner confirmation: 2026-12-23 — AITUTORS-P1-FINAL-AUTHORITY-CONFIRMATION-AND-CLOSEOUT-01 (OD-24)
- Authority class: AUTHORITATIVE
- Revision: 2026-12-23 — P1 final authority confirmation (v3); see `P1_FINAL_CLOSEOUT_REPORT.md` and `P1_FINAL_DIFF.patch`
- Revision history: v1 initial draft (2026-12-23) → v2 Owner P1 review revision (2026-12-23) → v3 final Owner confirmation (2026-12-23)
- Code/data baseline: NOT FINAL — P0 snapshot only; P2 six-dimensional baseline NOT AUTHORIZED/pending
- Document nature: current-state descriptor; not final runtime baseline
- Authority: describes current implementation and deployment rules; it is not a final runtime baseline. `docs/operations/ENVIRONMENT_BASELINE.md` and the P2 deliverable `PROJECT_BASELINE_REPORT.md` (location to be fixed with Owner) will carry the six-dimensional baseline.
- Source: P0 freeze evidence; Owner decisions OD-11, OD-12, OD-20, OD-21, OD-23, OD-24; existing runtime/isolation docs.
- Scope: current Windows/NAS runtime roles, service topology, build/deployment rules, current gaps and deployment acceptance gates.

## 1. Environment roles

| Environment | Current role | Authoritative entry | Status |
|---|---|---|---|
| **Windows** (`D:\Project\AITutors`) | Only authoritative production | `http://<host>:8668` (nginx); `8668` sole formal entry | Production; protected. |
| **NAS** (`/volume1/AITutor` only) | Independent candidate and future deployment environment | Candidate gateway `18687` (`aitutor-production`) | **P3 BLOCKED**; no production switch. |
| Windows automated test (`data_e2e`) | Isolated test home, auth off, same 18010/3782 ports (current implementation; OD-12 confirmed 2026-12-23) | None as production | Must never run simultaneously with daily LAN stack. |

## 2. Current service topology

### Windows production (P0 snapshot)

- Docker `aitutor-infra`: nginx `0.0.0.0:8668`, PostgreSQL loopback 55432, MinIO loopback 59000/59001, Redis internal.
- Host services: QCore Student API 8811, Retrieval 8810, TSC 8820, Assets 8812, DeepTutor backend 18010, frontend 3782. P0 observed 8811/8810/8820/8812 on loopback; 3782/18010 actual bindings are `0.0.0.0` (OPEN exposure check; `OI-004`).
- Startup: Startup-folder `AITutors-LAN.cmd` → `Infrastructure\scripts\start-aitutors-lan.ps1`; no scheduled task at P0. P0 observed process wrappers started around 10:18 CST; parent chains only partly observable. `start-aitutors-runtime.ps1 -Stop` omits Retrieval 8810 and kills by shared port (OPEN; `OI-003`).
- The current host stack does not yet meet the requirement that production lifetime be independent of DSH/agent sessions (Owner task 2026-12-23 §8.1; `OI-003`/`OI-015`; P4 fix required). The 2026-12-23 502 root cause remains PROBABLE/UNPROVEN. Low-risk read-only investigation of this reliability issue may proceed in parallel with P0/P1, but any implementation change requires separate explicit authorization. No lifecycle change has been executed.
- **Two separate propositions:** (a) `8668` is the sole authorized production entry (OD-11), an Owner rule; (b) whether other listening ports are unreachable from non-local paths is a technical fact that must be tested via firewall/routing/reverse-proxy evidence. (b) is not established by (a); P0 found 3782/18010 bindings on `0.0.0.0` and incomplete reachability evidence (`OI-004`).

### NAS candidate

- `aitutor-production`: 8 containers healthy on `18687`; candidate images `baseline-e502` (core `fdb5ae642449`, deeptutor `0d084c3d18b2`, runner `c9cd40cf6737`) with revision/deploy-assets labels recorded in P0.
- Independent DB (`qcore_six_subject_accept_01` 229,004 questions), LML (`193/13,817/20,440`), MinIO (196 S3 objects at P0), DeepTutor data and rollback assets. P2 staging containers are exited and preserved.
- **Blocking defects:** Retrieval `core:8810` not reachable from DeepTutor; Paper Library fixed-SHA uses direct QCore DB while worktree uses QCore internal API; fixed core lacks the API. P3 is not promotable until fixed and re-accepted.

## 3. Build and deployment rules (Owner direction; P6 execution requires authorization)

1. Formal source = three GitHub repositories; production images must be built from explicit, clean, reviewed repository SHAs and recorded build context. No building from uncommitted/dirty working trees or `.workspaces`; no ambiguous `latest` as the only version.
2. Each image records source repository/SHA, Dockerfile, build context, dependency versions, build parameters, image ID, OCI revision/deploy-assets labels, tag, build log and test result (OD-20/OD-21).
3. Unify code and contracts; keep environment-specific configuration, credentials, DB, object storage and user data independent (OD-21).
4. Before production deployment: verified backup, readable restore, rollback path, compatibility/migration four-state analysis, isolated upgrade test, and no uncontrolled impact on formal data. Production replacement requires separate Owner authorization.
5. P3 Candidate must use the same formal GitHub code baseline as Windows while keeping its own data/config/test users. No automatic production switch; no copying Windows formal DB as NAS production data.
6. Prohibited: `docker compose down -v`, deleting volumes/objects/backups, privileged/host-network/Docker-socket bypass, paths outside `/volume1/AITutor`, unapproved system-level changes.

## 4. Current baseline gaps

- **Formal build baseline is not reproducible yet:** Windows runs dirty root/DeepTutor/Preprocessing worktrees; P1 image came from a dirty snapshot; fixed `b744c6b`/`8c77e6c`/`7dab9a07` are historical references, not the final baseline (OD-20/21; OD-O-01/02).
- Windows startup scripts are uncommitted; `-Stop` omits 8810; daily/test role splits share ports and are not mechanically ownership-guarded.
- Windows 8668 incident root cause (2026-12-23) remains PROBABLE/UNPROVEN; DSH session/Job lifecycle was not proven. System audit policy changes require separate Owner authorization.
- NAS candidate image build and deployment assets need a new reviewed baseline after Retrieval/Paper Library fixes; live compose hash currently differs from the repo copy (`OI-014`).
- Startup/restart behavior after logoff/reboot, partial failure, duplicate start and service crash recovery must be tested in P4.

## 5. Deployment acceptance gates (P6/P7)

- Formal SHA/build provenance verified.
- Windows production health + real student flow + unchanged formal data baseline + rollback verified.
- NAS candidate uses identical formal code SHA but independent data; Retrieval and Paper Library real cross-container calls pass; 189-package/DB9 parity and new multi-format acceptance pass; rollback verified.
- Cross-environment data isolation proved; no Windows formal DB copied to NAS as production.
- MIMO independent review; Owner final decision. P3 stays BLOCKED until explicitly promoted.

## 6. Related

- `docs/operations/ENVIRONMENT_BASELINE.md`
- `docs/history/OPEN_ISSUES_REGISTER.md`
- `.workspaces/project-authoritative-baseline-unification/P0-FREEZE-REPORT.md`
- `docs/operations/NAS-P3-CANDIDATE-DEPLOYMENT-AND-ACCEPTANCE-REPORT.md`

## 7. 2026-12-25 C-08 candidate update (current candidate state; production switch not authorized)

- `aitutor-c02` is the only updated candidate Stack; it now runs image version `c02-ee1c2cc3` (core `sha256:c39d491c...`, unchanged DeepTutor/Runner digests reused with new tags). Eight containers healthy; candidate data persisted.
- Candidate baseline: Root `ee1c2cc3...`, DeepTutor `0f40be39...`, Preprocessing `dca741f8...`; branch `candidate/deployment-readiness-2026-12`.
- C-03 False Composite remediation and C-04 TSC direct-OCR fix are committed and included in the candidate core image; C-08 final review: `PASS WITH DOCUMENTED LIMITATIONS`; C-07 candidate readiness: `READY WITH DOCUMENTED LIMITATIONS`.
- Windows 8668 remains the sole production entry and was not changed; historical `aitutor-production` remains protected on `baseline-e502` and is not a production target.
- Production cutover, production data migration, C-02 promotion to production and cleanup remain unauthorized. C-08 evidence is under `.workspaces/c08-remediation/evidence/`.
- `docs/operations/WINDOWS-8668-502-INCIDENT-RECOVERY-REPORT-2026-12-23.md`

## 8. 2026-12-25 C-09 candidate update (production switch not authorized)

- C-09 code baseline: DeepTutor `7b550074...`, Preprocessing `a87f38e5...`, Root C-09 docs/QCore commit; branch `candidate/deployment-readiness-2026-12`.
- C-02 candidate is rebuilt/updated from the final C-09 Root SHA after MIMO review; image tag contains the Root short SHA. Exact tag/digest/Compose hash are in the C-09 final report and `.workspaces/c09/evidence/`.
- Windows 8668 remains historical production and was not changed. NAS historical `aitutor-production` remains protected and was not switched. Production Cutover NOT AUTHORIZED.
- OI-029 remains OPEN/PARTIALLY_VERIFIED (mapping/backfill policy pending); OI-030 remains OPEN pending final MIMO/Owner closure. Candidate validation uses synthetic/candidate data only.
