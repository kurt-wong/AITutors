# Accepted Workspace Change Map — 2026-12-22

## Historical capabilities already in branch HEAD (no new change)
- escaped-dot `785f651`: ancestor of Preprocessing HEAD (verified `merge-base --is-ancestor` true) — **ALREADY IN HEAD, NO CHANGE REQUIRED**.
- Composite options transport `873a343`: ancestor of Preprocessing HEAD (verified true) — **ALREADY IN HEAD, NO CHANGE REQUIRED**.
- Preprocessing existing dirty changes not owned by this integration remain excluded (e.g. `scripts/answer_binding.py`, `scripts/reslice_qc.py`, etc.).
- T7-39, p020/p032 dedup and semantic classification artifacts are manifest/audit data (under `.workspaces`), not formal code; excluded from Git.

## Accepted code integrated
| Workspace source | Formal repo/file | Purpose | Evidence | Included |
|---|---|---|---|---|
| `qcore-overlay/strict_adapter/ingest.py` | AITutors `Question Core/strict_adapter/ingest.py` | history-aware Revision idempotency | DB9 rerun 0 committed/0 revision/6,274 skipped | YES (b744c6b) |
| `qcore-overlay/strict_adapter/mapper.py` | AITutors `Question Core/strict_adapter/mapper.py` | atomic composite/bare-label preservation | local p018 16/16; QCore tests 62 passed | YES (b744c6b) |
| `qcore-overlay/strict_adapter/extract.py` | AITutors `Question Core/strict_adapter/extract.py` | narrow parenthesized option markers | p122 Q4 fixed, 0 revision regression | YES (b744c6b) |
| `preprocessing-overlay/exam_import/pairing.py` | Preprocessing `exam_import/pairing.py` | file-level SHA duplicate detection/filter helper | duplicate regression cases; p020/p032 audit | YES (8c77e6c) |

## Dirty inventory / exclusions (pre-existing, not mixed)
- Formal trees at integration time: AITutors 95 dirty, Preprocessing 86 dirty, DeepTutor 83 dirty, including unrelated pre-existing changes. Only the four accepted files above were `git add`ed. All other changes remain excluded/pre-existing in their working trees.
- `Preprocessing/scripts/reslice_pipeline.py` has pre-existing unrelated dirty changes; workspace Rule-A fix was not committed to avoid mixing.
- No DB files, manifests, LLM logs, temporary scripts, or `.workspaces` artifacts were committed.

## Diff scan
- No `D:\` absolute paths or `.workspaces` references in committed QCore/pairing code (scanned).
- `mapper.py` contains one historical comment mentioning a mounted work-copy patch; no executable work-copy switch or absolute path was introduced. Formal runtime uses workspace overlay only for validation; production code path has no work-copy switch.
- Baseline document placed at `docs/operations/AITUTORS-UNIFIED-CODELINE-BASELINE.md`, alongside existing `docs/operations/` runbook convention.

## Candidate config differences to preserve (not code)
For NAS P3 Candidate deployment, retain these validated config-only differences separately from code SHAs:
1. `private_login_hosts`
2. `Asset allowlist root` path
3. `TSC_OCR_PROXY` = empty
No secrets are recorded; config values must use the existing secure NAS env mechanism.

## NAS safety finding
Authorized `/volume1/AITutor/` was inspected. Port 18687 maps to stack `aitutor-production` with label `aitutor.environment: production` and mounts under `/volume1/AITutor/production`; P2 staging is `/volume1/AITutor/p2-staging`. Because the target identifies as production and not a clearly separate P3 Candidate, no container/data/config modification was performed. No P2/Candidate/production data was changed. Deployment waits for Owner/MIMO clarification of the isolated P3 Candidate stack.
