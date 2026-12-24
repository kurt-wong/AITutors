# Phase C Deployment Readiness Remediation — Formal Record

- Task: `AITUTORS-PHASE-C-DEPLOYMENT-READINESS-REMEDIATION-01`
- Owner status: **`PHASE C DEPLOYMENT READINESS REMEDIATION — ACCEPTED WITH DOCUMENTED LIMITATIONS`**
- MIMO status: **WP-1 / WP-2 / WP-3 `PASS WITH DOCUMENTED LIMITATIONS`**
- Date: 2026-12-24

## Scope

This task group covered deployment-preparation remediation only:

- WP-1: B-01 Schema Provisioning removal from normal API requests, explicit Alembic provisioning, and input-contract follow-up.
- WP-2: Windows 8668 sole-entry network hardening for the DeepTutor 18010/3782 listeners.
- WP-3: isolated B-04 container runtime lifecycle, persistence and recovery validation, plus Redis host-port drift investigation.

## DSH results

- WP-1 implemented explicit Alembic provisioning, read-only API schema checks, schema-version errors and `year` validation. Isolated PostgreSQL S01–S14 evidence was produced; normal GET/POST DDL counts were zero. Existing B-01 security tests remained compatible.
- WP-2 applied AITutor-specific rules on all profiles: 18010 and 3782 Block, 8668 Allow. 8668 remained HTTP 200; an independent NAS LAN client could reach 8668 but not 18010/3782. No service bind or PID was changed.
- WP-3 built and ran an isolated six-service NAS B04 candidate stack (`aitutor-b04-candidate`) using existing images. PostgreSQL/Redis/MinIO/DeepTutor persistence, container recreate, dependency delay, network reconnect and backup/restore checks were recorded. Redis 56379 was concluded to be legacy/unused for the current Windows deployment and was not restored.
- No production database migration, production image build/replacement, C-02, production cutover, Git write or production data change was performed by the remediation task itself.

## Tests and evidence

Detailed evidence remains in the uncommitted workspace tree:
`.workspaces/phase-c/deployment-readiness/`.

Key results:
- WP-1: 16 unit/security/contract tests passed; S01–S14 isolated PostgreSQL audit completed; S11 DeepTutor HTTP-client integration passed.
- WP-2: NAS LAN tests 8668 HTTP 200, 3782/18010 blocked; local 8668 health 200; Domain live client unavailable.
- WP-3: R02–R09 and R12–R14 verified; R01 container-level auto-restart, R10 Docker Engine restart and R11 DSM restart remain limitations.
- MIMO review and WP-2 re-review addendum are indexed in the workspace.

## Candidate baseline

The accepted Phase B and Phase C code/docs are frozen on the candidate branch `candidate/deployment-readiness-2026-12` (see the separate candidate-baseline task report for exact SHAs). The candidate baseline is not production deployment.

## Mandatory limitations (L-01 through L-10)

| ID | Limitation |
|---|---|
| L-01 | Fixed images do not contain this candidate code; no build/replacement occurred. |
| L-02 | Production database has not executed the WP-1 migration; only isolated DB validation was done. |
| L-03 | WP-1 production dependency installation (including Alembic) still requires verification; test environment used an archive site-packages dependency read-only. |
| L-04 | Domain network environment has not been validated with a real client; rules are Profile=Any. |
| L-05 | B04 lifecycle scenarios R01 container-level, R10 Docker Engine restart and R11 DSM restart remain unverified. |
| L-06 | Runner and Preprocessing were not included in the B04 lifecycle harness. |
| L-07 | Windows Redis host port 56379 remains not restored; current conclusion is legacy/unused mapping. |
| L-08 | OCR and LLM full production chains were not validated in this task. |
| L-09 | NAS production environment has not been switched; C-02 not executed. |
| L-10 | Production cutover has not been executed and requires separate Owner authorization. |

The B04 NAS isolated environment remains preserved and must not be stopped or deleted without separate authorization. WP-2 firewall changes are host runtime state, not something a Git push deploys. WP-3 B04 validation does not mean NAS production containers were rebuilt or replaced.
