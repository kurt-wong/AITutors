# Engineering Workflow

- Status: **ACTIVE — OWNER-APPROVED**
- Authority class: **OPERATIONAL** (engineering execution standard; not an Owner decision document)
- Date: 2026-12-23
- Owner authorization: **AITUTORS-AUTHORITY-DOCUMENT-STRUCTURE-AND-GIT-BASELINE-01** (2026-12-23)
- Code/data baseline: **NOT FINAL — P0 snapshot only; P2 six-dimensional baseline NOT AUTHORIZED/pending**
- Scope: generic engineering execution rules for DSH, MIMO and other Agents: responsibilities, Git/version control, testing/acceptance, data/database operations, build/deployment, cleanup/asset disposition, reports, security, project memory and root hygiene.
- This is not an Owner decision file. It does not create architecture/domain rules, does not authorize P2–P8, and does not confirm code/data/production baselines.

## 1. Relationship to authority documents

- Read `AGENTS.md`, `docs/authority/OWNER_CHARTER.md`, `docs/authority/OWNER_DECISION_REGISTER.md`, `docs/authority/DOCUMENT_AUTHORITY_AND_CHANGE_POLICY.md` and the relevant authority documents before engineering work.
- This workflow is an engineering execution standard. Where it conflicts with an Owner-approved authority document, the **authority document prevails**; record both sources and submit the conflict to Owner. Do not change architecture, domain semantics, data authority or admission/review/publication rules on your own.
- Authority documents are changed only under their change policy with Owner approval. This file cannot be used to silently modify `AGENTS.md` hard rules or the authority baseline.
- Documentation/engineering baseline work does not establish a unified code baseline, does not authorize P2 (six-dimensional baseline), P3–P8 or production switch, and does not change data/runtime state.
- If an external dependency requires action outside the granted scope, record it as OPEN in the report/Open Issues; do not expand authorization.

## 2. Agent responsibilities, independent review and authorization

### 2.1 DSH — executor

- Investigate the actual current state; read the task instruction and relevant authority documents; record repository/branch/HEAD/working-tree state and protected assets before changing anything.
- Before design or implementation in AITutor, read `.agents/memory/ENGINEERING-MEMORY-INDEX.md` and run the engineering-memory `context` command; validate the generated `ENGINEERING-CONTEXT-MANIFEST.md` with `python scripts/engineering-memory/memory_tool.py gate --manifest ...`. A missing index, failed tool, failed gate or missing manifest is a stop-and-report condition; do not replace the formal context with a self-written history summary. Only the tool's explicit `NO RELEVANT HISTORICAL ISSUE` result may be used to skip the history entry for an unrelated task.
- Reuse existing implementations and decisions when they satisfy the task; do not re-investigate known conclusions or re-develop existing capabilities. If proposing new work, state why the existing solution is insufficient. Never describe an isolated workspace, uncommitted patch or design record as mainline-integrated, and never turn UNKNOWN/unverified work into completed fact.
- Execute only the authorized scope; make the minimal necessary changes; preserve evidence, history, original assets and rollback paths.
- Test and self-check the changed behavior with concrete, reproducible evidence. Do not report intermediate/incomplete work as final completion.
- Produce the unified final report (see §8) with scope, changes, evidence, limitations, Git result (when applicable), MIMO conclusion and final status.
- Do not self-approve business rules or acceptance, and do not start later phases automatically.

### 2.2 MIMO — independent read-only reviewer

- Review the final working tree and, where applicable, the staged content before commit; do not rely only on DSH's report.
- Independently read `AGENTS.md` and `.agents/memory/ENGINEERING-MEMORY-INDEX.md`; run or independently verify the relevant `memory_tool.py context` and `verify` checks. Do not rely solely on DSH's Context Manifest or historical recovery report. Check whether DSH inherited relevant historical decisions, missed reusable implementations, repeated known investigations/features, broke existing interface/data boundaries, conflated mainline/isolated/uncommitted/design states, or failed to update the engineering memory. Missing DSH history retrieval is a process defect and must block PASS if it affects correctness; missing historical memory must be reported with original evidence.
- Independently verify facts, counts, boundaries, references and changes relevant to the task; check whether DSH respected authorization and protected assets.
- Use the task-required verdict vocabulary. For this governance task the allowed verdicts are `PASS`, `PASS WITH DOCUMENTED LIMITATIONS`, `FAIL`; other tasks may use the verdict vocabulary set by their Owner instructions.
- MIMO is read-only: do not modify files, stage/commit/push, execute production changes, or replace Owner's decision.
- If MIMO finds a substantive issue, DSH fixes and resubmits; DSH self-check is not a substitute for MIMO review.
- MIMO's verdict is independent review evidence, not an Owner decision.

### 2.3 Owner — final authority

- Owner defines task scope, authorizes high-risk actions and phases, resolves conflicts, and makes final acceptance/closure decisions.
- Stage authorization is not blanket authorization. Phase orders and gates must be respected; authorized low-risk read-only work may run in parallel, but may not bypass gates.

### 2.4 Technical suggestions and decision provenance

- DSH suggestions, MIMO recommendations, ChatGPT analyses and historical reports are not Owner decisions.
- A material rule/decision must be recorded in the Owner Decision Register with provenance, scope and status. Do not invent new Owner decisions or convert an agent proposal into a decision.

### 2.5 Stop and report

- Stop the affected operation and report to Owner if: formal data and backup disagree; historical Owner decisions materially conflict; a change would alter question semantics or Admission; irreversible schema/migration is needed; a protected asset may be deleted; NAS scope would be exceeded; system-level security/service changes are needed; Windows production entry would change; formal cross-environment data copy/merge is needed; paid LLM/OCR budget is not approved.
- Diagnose read-only unless the Owner task authorizes repair/changes. Do not continue an out-of-scope action while waiting for clarification.

## 3. Git and version control

- Before work: record repository path, branch, HEAD, upstream/remote, `git status`, tracked modifications and untracked files. Preserve the pre-state evidence.
- Protect all existing tracked modifications and untracked files. Do not discard them to get a clean tree. Do not run `git reset --hard`, `git clean`, `git checkout -- .`, `git restore .`, `git rebase`, `git merge`, force push or other history-rewriting operations without explicit Owner authorization.
- Stage only the explicit, authorized paths. Prohibited: `git add .`, `git add -A`, `git commit -am`, wildcard staging that could include unrelated work, or mixing other repositories/submodules.
- Before commit, inspect and record:
  - current branch and HEAD;
  - full working-tree status;
  - staged path list and staged diff (`git diff --cached --name-status`, `--stat`, full diff and `--check`);
  - SHA-256 of each staged file;
  - confirmation that staging contains only the authorized files and no non-document artifacts/workspace files/submodule modifications.
- Commit with a clear message that states the actual change. Do not fake history or claim a baseline not supported by evidence.
- Push only when authorized. Verify remote target and branch, push normally (no force), then verify remote HEAD and remote file content match the local commit and expected SHA-256.
- If the remote has conflicting history or non-fast-forward updates, stop and report; do not force-push/rebase to make it pass.
- A documentation commit must not be reported as code baseline unification. Current Windows/NAS/GitHub code baselines must be described from their actual evidence.

## 4. Testing and acceptance

- Distinguish test scope explicitly:
  - `MOCK`;
  - `RECORDED REPLAY`;
  - `REAL API`;
  - `REAL LLM`;
  - `REAL OCR`;
  - real business end-to-end test.
- Never report a mock/replay/only-health test as real business acceptance. Record commands, environment, dataset/account, inputs, expected/actual results and evidence paths.
- Unexecuted, unsupported or insufficiently covered items must be marked `NOT VERIFIED` (or the task's documented status); do not describe them as PASS.
- Final acceptance requires real business paths where applicable: for example student question query, learning interaction, answer/evidence flow and data processing. Container healthy, HTTP 200 and unit tests are only partial evidence.
- Test accounts, test questions, test materials and test data must be isolated from formal data; Candidate/test Admission/results must not automatically write to formal QCore, and NAS Candidate acceptance is not a production switch.
- Paid LLM/OCR calls require explicit budget/authorization; mock and real LLM/OCR tests must be recorded separately.
- Rollback acceptance requires actually executing restoration/recovery and verifying the old version can read/use the restored data; a backup or rollback script existing is not sufficient.

## 5. Data and database operations

- Original source material is protected and is never overwritten by derived outputs.
- Any write, migration, overwrite, deletion, schema change or publication-state change on formal data requires explicit Owner authorization and the relevant task instruction.
- A migration must include a verified backup, before/after data checks, compatibility and rollback basis/plan. Do not assume schema migration is authorized by a general task.
- Do not manually patch QCore data to hide upstream OCR/Manifest/Adapter/defect issues; fix the responsible layer and re-import the affected unit.
- Formal QCore entry/Admission must be respected; no parallel ingestion path or bypass of QCore formal data entry. DeepTutor accesses QCore via API, not a direct QCore DB connection.
- Test data/test accounts and formal data must stay separate. Do not confuse test Admission with production Admission.
- Preserve data authority and environment boundaries in `docs/domain/DATA_AUTHORITY_AND_PROTECTION.md`; current data is not to be deleted, migrated or overwritten because a target architecture exists.

## 6. Build and deployment

- Record the relationship between source code SHA, branch/commit, build context, Dockerfile, dependency versions, build parameters, image ID, OCI labels and running configuration.
- Do not report a build from a dirty working tree/uncommitted files as a reproducible fixed-SHA build. Formal builds should use an approved clean source baseline; do not use `latest` as the only version evidence.
- Before deployment, verify data volumes, environment variables/config presence (without printing secrets), ports, service dependencies, backup availability and rollback assets.
- Production replacement and deployment require separate explicit Owner authorization. NAS Candidate rebuild/deployment is separate from production and does not authorize P3 promotion.
- Rollback must use confirmed rollback assets and steps and be actually verified where required.
- Do not equate `docker ps`/container healthy, HTTP 200 or port listening with business acceptance. Keep health, service-level, network and real business tests distinct.
- Do not modify Windows 8668 production startup, NAS Compose/images/containers/runtime config, or Docker data without explicit authorization.

## 7. Cleanup and asset disposal

- Deleting, moving, overwriting or renaming formal assets requires explicit Owner authorization. Record target path, purpose, dependency evidence, risk and rollback/retention plan before any approved action.
- Do not infer an asset is garbage because it is large, old, untracked, in `.workspaces`, `.build`, `.acceptance`, `.backups` or `ARCHIVE`, or because a new document exists.
- Preserve historical acceptance evidence, original material, rollback assets, backups, user data, MinIO objects, `.minio.sys` and database evidence until an Owner-approved disposition.
- Prohibited without authorization: `docker compose down -v`, volume deletion, MinIO object deletion, image/container cleanup, database cleanup, broad workspace cleanup or removing old reports.
- Root hygiene is in §11; cleanup is not a default part of documentation/governance tasks.

## 8. Task reports

Every final report must at least include:

1. task goal and actual authorized scope;
2. what was executed and not executed;
3. files changed (path list) and what changed;
4. tests/verification evidence and exact results;
5. unfinished items, limitations and blocked/open matters;
6. MIMO review conclusion (if applicable, not authored by DSH);
7. Git commit SHA/push/remote verification (if authorized and performed);
8. final status using the task's allowed status vocabulary;
9. confirmation of protected assets not touched and any boundary condition.

- DSH must not report an intermediate state as final completion or self-sign Owner acceptance.
- If a task requires MIMO review before commit/push, DSH reports after its own review-ready state and waits for/records the independent review; commit/push follows only if authorized after review.

## 9. Project memory protocol

- At start, read `.agents/memory/MEMORY.md` and relevant checkpoints where useful; do not treat memory as a fact source.
- For AITutor engineering work, also read `.agents/memory/ENGINEERING-MEMORY-INDEX.md`; run `python scripts/engineering-memory/memory_tool.py context ...`, and gate the resulting manifest before design/implementation. The index, task context, historical-deliverables table and regression entry are mandatory continuity inputs, not optional background.
- During work, append only evidence-backed candidate observations to `.agents/memory/notes.md` with evidence paths.
- At task close, follow `.agents/memory/README.md`: notes → checkpoint → only stable entries promoted to `MEMORY.md`, then clear notes as required.
- Update `.agents/memory/ENGINEERING-MEMORY-INDEX.md` at close for new engineering decisions/results, affected `EM-###` states, tests/evidence, commit/workspace, MIMO conclusion, integration state and constraints. A historical PASS is not current `VERIFIED` evidence; state is decided by current code + executed tests/evidence.
- Memory is an index/experience layer; `AGENTS.md` and Owner-approved authority documents take precedence. Do not delete memory/checkpoints as cleanup without authorization.

## 10. Security and secret handling

- Never write tokens/passwords/keys into repository files, logs, reports, evidence snapshots, chat or images.
- `OCR_API_TOKEN` is in the Windows User environment; inject it only into the required process (`$env:OCR_API_TOKEN = [Environment]::GetEnvironmentVariable('OCR_API_TOKEN','User')`). Do not use the old `ARCHIVE/Aitutors-preprocessing/data/.ocr_config` token; if the API returns 401, first check the process vs User environment difference, and do not switch to Windows OCR or local Paddle fallback.
- Do not include `.env`, secrets, keys or credentials in commits, snapshots, build contexts or reports. Record only hashes/config names where needed.
- Do not read/print secret values in troubleshooting; verify presence/configuration without exposing values.

## 11. Root directory cleanliness

- Root `D:\Project\AITutors` keeps only approved core modules and project-level configuration:
  - core module directories: `Question Core`, `Preprocessing`, `DeepTutor`, `Knowledge Intelligence`, `Infrastructure`, `Interactive Lesson`, `Teaching Script Compiler`;
  - project-level directories: `docs`, `scripts`, `ARCHIVE`, `.agents`, `.git` (and approved task working/evidence areas such as `.workspaces` where a task explicitly uses them);
  - project-level files: `AGENTS.md`, `README.md`, `.gitignore`, `.gitmodules`.
- Do not create temporary files, test output, logs, screenshots, pip/pytest caches, one-off scripts or reports at root.
- Temporary/test/diagnostic artifacts go to `ARCHIVE/root-cleanup-YYYY-MM-DD/<category>/` (suggested categories: `pip-temp`, `pytest-temp`, `dsh-temp`, `e2e-artifacts`, `legacy-runs`, `data-temp`, `recovery`) or an approved task workspace.
- New reports should go under the appropriate `docs/` subdirectory or an approved workspace, not root.
- Unclassified root files are the current task's responsibility to archive/clean under authorization; do not delete protected data or historical evidence.

## 12. Compliance

- Follow the authority hierarchy: Owner Direct Instructions > Owner-approved Charter/Decision Register > AGENTS.md > approved domain/architecture/data/preprocessing/operations docs > module docs/runbooks > historical evidence.
- When this workflow conflicts with an authority document, the authority document prevails and the conflict is recorded for Owner.
- Documented exceptions require explicit Owner approval. No phase or high-risk action is authorized merely by this workflow.
