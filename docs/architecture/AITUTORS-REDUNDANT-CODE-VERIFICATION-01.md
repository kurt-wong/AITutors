# AITutors Redundant / Stale Artifact Verification

- Task: verify the Codex redundancy audit
- Mode: read-only; no files deleted, moved, or modified
- Scope: root, DeepTutor, Question Core, Preprocessing, Knowledge Intelligence, Teaching Script Compiler, ARCHIVE, docs

## Verdict summary

The audit is broadly right that the repository contains large amounts of historical caches, test output and one-off artifacts. Several specific claims are inaccurate or unsafe to act on as stated.

```text
TRUE / MOSTLY TRUE   caches, locks, g3b2 temp dirs, test reports/XML,
                     docs large files, RAG backups, ARCHIVE, script sprawl
FALSE / INACCURATE   ACL denial on g3b2 dirs; docs/quality as the 99MB location;
                     exact lock count; "persist/S07/S11/full_dryrun/arch_/prod_"
                     run names; blanket classification of every listed script as dead
UNCONFIRMED          TSC semantic V1 vs V11 redundancy; requirements txt usage
```

## 1. Caches and lock files

Confirmed:

```text
D:\Project\AITutors\.pytest_cache
D:\Project\AITutors\DeepTutor\data_e2e.err
D:\Project\AITutors\DeepTutor\data_e2e.log
D:\Project\AITutors\DeepTutor\__wtest.txt
D:\Project\AITutors\Question Core\runs\__wtest.txt
D:\Project\AITutors\Question Core\.pytest_cache
D:\Project\AITutors\Question Core\.pytest_tmp_review     (empty)
D:\Project\AITutors\Question Core\pytest-of-Kurtw
D:\Project\AITutors\Question Core\pytest-of-SYSTEM
```

DeepTutor lock files:

```text
claimed: 19
actual:  22
size:    0 bytes each
dates:   2026-11-07 through 2026-12-02
```

They are stale-looking lock files, but they are not tracked by Git. No deletion was performed.

Not found at audit time:

```text
tmp5ha061zd
vl-layout-3cp9g4dz
```

These may have been cleaned already, or the Codex listing was stale.

## 2. Question Core root

Confirmed:

```text
13 × g3b2_mig_* directories
5 × QCORE report MD files
10 × results_*.xml
2 × requirements*.txt
alembic.ini
pytest.ini
empty _dsh directory
```

Corrections:

- `g3b2_mig_*` directories are currently readable, not ACL-denied. One directory was empty; the others contained manifest JSON files. They still look like disposable test copies.
- `alembic.ini` and `pytest.ini` are not redundant: they are the active migration/test configuration. The scripts do not need them deleted.
- The 5 report MD and 10 XML files are tracked historical test evidence, not dead application code. They may be archived, but this is an evidence-retention decision, not a cache cleanup.
- `tmp_pytest` and `tmp_junit` do exist under `Question Core\runs`; they contain `g3b2_mig_*` temp subdirectories. This part of the audit is correct.

## 3. Runs and exam PDFs

Actual:

```text
root runs/                    1 directory, ~0.08 GB
Question Core/runs/          26 directories, ~54.77 GB
largest: grade10_exam_import_01  ~54.68 GB
```

The specific claimed run names:

```text
persist_*
S07/S11
full_dryrun
arch_*
prod_*
```

were not found. The real issue is not those names; it is the one very large `grade10_exam_import_01` run plus many small historical audit runs.

2022/2023 teacher-version PDFs do exist under:

```text
runs\qcore_six_subject_accept_01\input\
```

12 PDFs, roughly 0.4–1.7 MB each. They are source inputs, not code. Whether they may remain depends on the source-material policy; they should be moved or archived rather than silently deleted.

## 4. ARCHIVE

```text
ARCHIVE total: ~13.23 GB
AITutors-v1:   ~6.31 GB
root-cleanup-2026-12-05: ~4.98 GB
AITutor-X:     ~0.37 GB
AITutors-v2:   ~0.38 GB
AITutors-v3:   ~0.24 GB
```

The archive does contain old frontends, old DeepTutor trees and duplicated history. It is by definition excluded from the active tree, but it still consumes disk. This is storage policy, not code redundancy.

## 5. docs and Knowledge Intelligence data

The audit's location is wrong:

```text
claimed: docs/quality/99MB CSV
actual:  docs/reports/qcore_question_identity_full_coverage_audit_01/
         QCORE-QUESTION-IDENTITY-UNRESOLVED-INVENTORY.csv  ~95 MB
```

Other large generated files are under `docs/reports`, including:

```text
identity_search_coverage.jsonl                     ~157 MB
final_identity_inventory.csv                        ~86 MB
identity_evidence_index.jsonl                       ~67 MB
identity_candidate_relations.jsonl                  ~65 MB
no_exact_match_inventory.csv                         ~49 MB
QUESTION-IDENTITY-INVENTORY.csv                      ~41 MB
identity_approx_text_candidates.jsonl                ~27 MB
```

`docs/quality` itself contains small documentation/JSON files, not the claimed 99 MB artifact.

Stray script:

```text
docs/security-audit-2026-11-30/reconcile_func01_stats.py
```

Confirmed, but it is a security-audit helper, not necessarily invalid.

RAG index:

```text
Knowledge Intelligence\Retrieval\.index\rag.sqlite3              ~742 MB
rag.sqlite3.bak-20261209-114850                                 ~692 MB
rag.sqlite3.bak-20261209-114930                                 ~692 MB
rag.sqlite3.bak-20261209-115023                                 ~692 MB
rag.sqlite3.bak-20261209-115212                                 ~692 MB
rag.sqlite3.bak-20261209-115235                                 ~692 MB
rag.tmp                                                          0 MB
```

Total index directory: about 4.1 GB. The five backups are strongly redundant-looking snapshots and should be reviewed before deletion.

The README mismatch is confirmed:

```text
Knowledge Intelligence/README.md → Retrieval/ # PLANNED
actual → Retrieval/ has substantial implemented code
```

## 6. Preprocessing scripts

```text
scripts/*.py count: 83
README active pipeline list: 9
```

Many round-specific scripts are indeed one-off audit/probe code. However, the blanket "all non-README scripts are dead" is false:

```text
reslice_pipeline.py
  imports llm_provider
  imports answer_binding
  imports json_struct_verify
  imports ocr_layout
```

`json_struct_verify.py` (83 KB) is an active generation gate, not disposable code. `answer_binding.py`, `ocr_layout.py` and `llm_provider.py` are also runtime dependencies.

Most `r48/r50/.../r67`, `p2_*`, `pac_*`, `phase2/phase3` scripts are historical probes; they are candidates for ARCHIVE after owner approval, not immediate deletion.

## 7. Teaching Script Compiler

`tsc_compiler/semantic/` contains the V1 semantic implementation.  
`tsc_compiler/semantic/v11/` is documented as an **isolated candidate path** that shares only the V1 decision engine.

No older `semantic` directory was found. The claim that an older semantic version is sitting beside V11 and is definitely superseded is **not proven**. V11 may be intentionally retained as a candidate evaluation path.

## 8. Recommended disposition

Safe, low-risk cleanup after owner approval:

```text
.pytest_cache
.pytest_tmp_review
empty _dsh
__pycache__ / pyc
__wtest.txt
data_e2e.err/log
stale deeptutor-environment-*.lock files
```

Review before deleting:

```text
Question Core/g3b2_mig_*        (test manifests; likely disposable)
Question Core/tmp_pytest
Question Core/tmp_junit
Question Core/results_*.xml
Question Core/*REPORT.md
docs/reports large generated CSVs/JSONL
RAG .bak-20261209-* snapshots
ARCHIVE old trees
```

Do not delete as "dead code" without separate review:

```text
alembic.ini
pytest.ini
requirements*.txt
Preprocessing/scripts/json_struct_verify.py
Preprocessing/scripts/answer_binding.py
Preprocessing/scripts/ocr_layout.py
Preprocessing/scripts/llm_provider.py
tsc_compiler/semantic/ and semantic/v11
```

## Final status

```text
AUDIT VERDICT: MIXED
Large stale artifacts: YES
Exact Codex list: partially inaccurate
ACL-denied temp dirs: no longer true
Code deletion performed: NO
Git changes performed: NO
```
