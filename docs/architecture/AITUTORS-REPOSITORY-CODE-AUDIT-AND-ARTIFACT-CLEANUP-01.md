# AITUTORS-REPOSITORY-CODE-AUDIT-AND-ARTIFACT-CLEANUP-01

- Date: 2026-12-12
- Mode: audit + authorized cleanup/archive
- Git commit: none
- Git push: none

## 1. Baseline

```text
Root             abe9fbc2f  main
Question Core    abe9fbc2f  main
Preprocessing    5c3f4d3    main
DeepTutor        7dab9a07a  aitutor/deeptutor-integration
```

Protected existing changes were preserved:

```text
Preprocessing 7 tracked dirty files
DeepTutor 3 modified source files + existing runtime/data
Root existing dirty files
```

No tracked file was deleted. No production database, QCore business table,
LML data, or DeepTutor learning data was changed.

## 2. Audit conclusions

### 2.1 Confirmed removable

- pytest caches and empty pytest roots
- `__pycache__` / `.pyc` in active modules
- `__wtest.txt`, `data_e2e.err`, `data_e2e.log`
- 20 stale zero-byte `deeptutor-environment-*.lock` files (2 still held by a live process)
- stale `data-gym-cache`

### 2.2 Confirmed archives

- 13 `Question Core/g3b2_mig_*` test directories
- `pytest-of-Kurtw`, `pytest-of-SYSTEM`
- `Question Core/runs/tmp_pytest`, `tmp_junit`

Archived under:

```text
ARCHIVE/repository-hygiene-20261212/
```

### 2.3 Confirmed historical/current

- `Question Core/runs/grade10_exam_import_01`: historical experiment trees plus canonical `prod_packages_v2`
- `Knowledge Intelligence/Retrieval/.index`: current index + recovery backups
- `ARCHIVE`: old projects and historical versions
- `docs/reports`: large historical identity outputs
- `Preprocessing/scripts`: 83 tracked scripts, including active runtime dependencies
- `Teaching Script Compiler/semantic` and `semantic/v11`

## 3. Grade10 run cleanup

Before:

```text
54.68 GB
```

After:

```text
21.54 GB
```

Released:

```text
33.14 GB
```

Actions:

```text
15,286 duplicate source.pdf files     19.32 GB
213,335 generated OCR image files     13.81 GB
12,650 empty generated directories
```

Deletion rule for PDFs:

- canonical package exists at `prod_packages_v2/<exam_id>/source.pdf`
- source file size equal
- SHA-256 byte-identical

Retained:

- all 9,597 canonical `prod_packages_v2` packages
- 1,253 unique historical source PDFs
- historical manifests, Markdown and JSON evidence
- original PDF corpus at `Preprocessing/original/高一` (13,158 PDFs)

PDF accounting:

```text
arch_* source.pdf files             16,539
  duplicate canonical              15,286
  unique / non-canonical            1,253
canonical prod_packages_v2           9,597
original corpus                    13,158
```

The 3,381 difference between `16,539` and `13,158` is overlapping copies across
the three historical trees, not 3,381 lost originals. Non-canonical PDFs were
retained in place; no original corpus file was removed.

Why this is safe:

- QCore still reports `228,506 Questions / 228,506 Instances`.
- The canonical package tree remains complete for 9,597 exams.
- Original input PDFs remain in `Preprocessing/original/高一`.
- Only duplicate PDFs and generated OCR images were removed.

## 4. RAG backup cleanup

Before:

```text
rag.sqlite3                         742.1 MB
5 × rag.sqlite3.bak-20261209-*     691.7 MB each
rag.tmp                             0 MB
Total                               ~4.1 GB
```

After:

```text
rag.sqlite3                         742.1 MB
rag.sqlite3.bak-20261209-114850     691.7 MB
rag.sqlite3.bak-20261209-115235     691.7 MB
Total                               ~2.08 GB
```

Removed three byte-identical duplicates:

```text
rag.sqlite3.bak-20261209-114930
rag.sqlite3.bak-20261209-115023
rag.sqlite3.bak-20261209-115212
```

Integrity:

```text
active rag.sqlite3                 PRAGMA integrity_check = ok
retained backup 114850              ok
retained backup 115235              ok
```

Backup evidence:

```text
114850 / 114930 / 115023 / 115212   A903321D...875CEDF6 (four byte-identical copies)
115235                              D0D2DD33...56FD3779 (distinct later snapshot)
```

Three identical copies of the A snapshot were removed. The A snapshot and the
distinct D snapshot were retained; both passed integrity check. Exact deletion
and retained hashes are recorded in
`ARCHIVE/repository-hygiene-20261212/DELETE_MANIFEST.json`.

Retention policy: one current index + two distinct recovery snapshots
(pre-update and latest distinct), rather than five copies.

## 5. Caches and locks

Removed:

```text
.pytest_cache
Question Core/.pytest_cache
Question Core/.pytest_tmp_review
Question Core/_dsh
DeepTutor/data-gym-cache
DeepTutor/__wtest.txt
DeepTutor/data_e2e.err
DeepTutor/data_e2e.log
Question Core/runs/__wtest.txt
active-tree __pycache__
20 stale deeptutor-environment-*.lock
```

Two DeepTutor lock files remain because a live process holds them:

```text
deeptutor-environment-c87019b87a69dc7c19e71001.lock
deeptutor-environment-fb0b5ea18401441491004641.lock
```

## 6. Code dependency audit

### Preprocessing

83 tracked scripts. The README lists 9 core scripts, but runtime imports show
additional active dependencies:

```text
reslice_pipeline.py
  imports llm_provider
  imports answer_binding
  imports json_evidence_map
  imports json_struct_verify
  imports ocr_layout
```

Retained without deletion:

```text
reslice_pipeline.py
reslice_qc.py
render_lint.py
render_preview.py
corpus_scan.py
fix_bare_latex.py
recover_images.py
pdf_fidelity.py
llm_provider.py
answer_binding.py
json_evidence_map.py
json_struct_verify.py
ocr_layout.py
```

One-off round-specific scripts (`r48`–`r67`, `p2_*`, `pac_*`, `phase2/3`) were
classified as historical candidates but **not moved**, because they are tracked
and several may still document a repair path. No evidence supported deleting
them in this task.

### Teaching Script Compiler

`semantic/` is the V1 implementation. `semantic/v11/` is explicitly documented
as an isolated candidate path. No evidence supports merging or deleting either.
Both retained.

### README

`Knowledge Intelligence/README.md` was corrected:

```text
Retrieval: PLANNED -> IMPLEMENTED
Teaching Materials: PLANNED -> IMPLEMENTED
Learning Analytics: retained as PLANNED
```

Implementation evidence:

```text
Knowledge Intelligence/Retrieval/material_ingest.py
Knowledge Intelligence/Retrieval/material_library.py
Knowledge Intelligence/Retrieval/indexer.py
Knowledge Intelligence/Retrieval/subject_coverage_quality_01/
```

`Retrieval` is therefore not a placeholder directory.

## 7. Retained large historical material

Not deleted:

```text
ARCHIVE                                 ~13.23 GB
docs/reports large identity CSVs/JSONL    referenced historical evidence
Question Core results_*.xml               tracked test evidence
Question Core *REPORT.md                  tracked audit reports
Question Core requirements*.txt           dependency records
alembic.ini / pytest.ini                  active configuration
```

`docs/reports` files were not moved because internal reports reference those
paths and they can be unique audit evidence. Their disposition is a separate
evidence-retention decision.

## 8. Verification

Business data:

```text
Questions       228,506
Revisions       246,164
Instances       228,506
Identity groups 10,128
Members         21,462
```

LML counts unchanged:

```text
化学 12 / 历史 2 / 地理 2 / 政治 2 / 数学 3
物理 25 / 生物 13 / 英语 17 / 语文 83
```

LML baseline note: these counts match the pre-cleanup counts recorded after the
教辅书 import task; this cleanup performed only read queries against LML, no
insert/update/delete. QCore counts below are also compared across the cleanup
boundary.

Services:

```text
DeepTutor 18010/auth/status       200
QCore Student API 8811            200
Retrieval 8810/health             200
Frontend 8668/login              200
```

Tests:

```text
Question Core API/identity     18 passed
Exact identity reconciliation  5 passed
DeepTutor auth/capability      24 passed
```

## 9. Git final state

No commit, no push.

Heads:

```text
Root             abe9fbc2f
Question Core    abe9fbc2f
Preprocessing    5c3f4d3
DeepTutor        7dab9a07a
```

No tracked deletion was introduced by cleanup.

Existing tracked modifications retained:

```text
Knowledge Intelligence/README.md
DeepTutor auth/capabilities/model_access code
Preprocessing 7 dirty files
```

Suggested future commit set (not committed, awaiting owner order):

```text
DeepTutor learner-facing auth/capability fixes
Knowledge Intelligence README correction
Repository hygiene report + cleanup scripts
```

## 10. Final result

```text
Total released: ~35.16 GB
  grade10 binaries : ~33.14 GB
  RAG duplicates   : ~2.03 GB
  caches/locks     : ~0.005 GB

Archive retained: ~2.55 MB
Tracked deletions: 0
Database changes: 0
Git commits: 0
```

Remaining cleanup candidates are documented but intentionally retained:
`ARCHIVE` old project trees, large historical docs evidence, tracked test XML/
reports, and tracked one-off Preprocessing scripts.

## 11. Audit trail and limitations

Deletion/archive manifest:

```text
ARCHIVE/repository-hygiene-20261212/DELETE_MANIFEST.json
ARCHIVE/repository-hygiene-20261212/README.md
ARCHIVE/repository-hygiene-20261212/cleanup_log.txt
```

Known limitations:

- Per-file pre-delete hashes for all 15,286 duplicate PDFs and 213,335 images
  were not stored. The deletion rule, aggregate counts and canonical-package
  comparison are recorded in the manifest.
- OCR images are regenerable from source PDFs; no single-sample regeneration
  was run during this cleanup.
- Two DeepTutor lock files remain because a live process holds them.
- Tracked one-off Preprocessing scripts were not moved because dependency
  audit did not prove them dead.
- No Git commit/push was performed by instruction; the cleanup therefore is
  not independently restorable from VCS.
