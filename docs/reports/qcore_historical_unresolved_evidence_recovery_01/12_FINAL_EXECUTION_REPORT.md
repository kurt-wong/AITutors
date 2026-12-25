# Final Execution Report

- Task: `AITUTORS-QCORE-HISTORICAL-UNRESOLVED-EVIDENCE-RECOVERY-AND-LINEAGE-RECONCILIATION-01`
- Mode: continuous read-only audit and local evidence recovery
- Production QCore: `qcore_six_subject_accept_01`
- Production writes: **0**
- Git commits/pushes: **0**
- MIMO final review: **PENDING**

## 1. Baseline

Live verified:

```text
Questions          228,506
Revisions          246,164
Instances          228,506
Published          228,492
Unpublished             14
```

No production row was changed during this task.

## 2. Scope recovered

First round reported:

```text
UNRESOLVED groups        982
MIXED group                1
UNRESOLVED pairs         933
Missing PDF records    1,746
Missing manifest records 1,522
```

Evidence records overlap; the actual missing-evidence Question scope was:

```text
Missing-evidence Question records  1,772
Unique source documents              385
```

These 1,772 records are the complete union of missing PDF and missing manifest records. `1,746` and `1,522` are record counts, not independent file counts.

## 3. Original-file recovery

```text
ORIGINAL_AND_MANIFEST_FOUND   1,772
Original types:
  PDF                          1,527
  DOCX                           180
  DOC                              65
Unique source documents          385
Unique original files found      385
```

The 245 records that were missing PDF were recovered as DOCX/DOC originals. This validates that PDF is not the only accepted source format.

Hash status:

```text
MATCH         245 (DOCX/DOC manifest source sha256)
UNVERIFIED  1,527 (PDF original present; manifest has no expected PDF hash)
MISMATCH        0
```

No source hash mismatch was found.

## 4. Manifest lineage

```text
MANIFEST_FOUND              1,772
MANIFEST_VALID              1,772
MANIFEST_NOT_FOUND              0
MANIFEST_INVALID                0
AUDIT_INDEX_ERROR           1,772
```

All 1,772 manifests were present in the source packages. The first-round evidence index did not resolve them because it relied on stored candidate references and did not search the package directories.

The correction is evidence-based, not a change of standard:

- `first_round_manifest_ref` is recorded;
- `actual_manifest_path` is recorded;
- the per-row diff is in `03_MANIFEST_LINEAGE_AUDIT.csv`;
- no manifest was generated, replaced or rewritten.

## 5. MinIO / backup checks

MinIO was reachable read-only.

```text
aitutors-papers: 2 small original PDF objects, neither a candidate source
aitutors-learning-materials: not a candidate-question source
candidate source recovered from MinIO: 0
```

No candidate source document required MinIO or a historical database backup because all 385 source packages and originals were found locally.

Search roots included:

```text
Question Core/runs
Preprocessing/runs
Preprocessing/original
Preprocessing/maintainess
DeepTutor/runs
ARCHIVE
```

No credentials were written to outputs.

## 6. Reclassification

All 933 first-round UNRESOLVED pairs were re-evaluated after source recovery.

```text
SAME_QUESTION       933
SIMILAR_QUESTION      0
UNRELATED             0
UNRESOLVED            0
```

Revised groups:

```text
First-round SAME groups       3,036
Recovered/revised SAME groups   983
Final SAME groups             4,019
Remaining UNRESOLVED groups        0
```

Every reclassified pair has an explicit previous state, new state, recovered-source flag and evidence summary in `06_RECLASSIFIED_PAIRWISE_RESULTS.csv`. Every revised group is in `07_REVISED_GROUP_CLASSIFICATION.csv`.

This does **not** merge any Question. It only corrects the evidence classification.

## 7. First-round SAME fingerprint rule validation

Production rule:

```text
question_core/contracts/v1/question_identity.py
canonical_question_fingerprint()
```

It includes question bodies, options, materials, structural parent/child fields and image asset content hashes; it excludes source ids, segment ids, line numbers, printed numbers, answers and explanations.

Sample validation:

```text
First-round SAME groups       3,036
Deterministic sample groups     372
Sample Questions checked        778
Fingerprint mismatches             0
```

Sample content signals:

```text
image blocks       109
table blocks        62
asset-bearing      111
option-bearing     147
math blocks           0
chemical blocks        0
```

No sampled group had a differing fingerprint. This is a rule/sample validation, not a full visual check of all 4,019 groups. No systematic defect was found.

## 8. Canonical proposals

First round: 3,036 canonical proposals.
Recovered groups: 983 additional canonical proposals in `07_REVISED_GROUP_CLASSIFICATION.csv`.

All remain:

```text
OWNER_REVIEW_ONLY
DO_NOT_MERGE_IN_AUDIT
```

No Question, Instance, Revision, Answer, Explanation, publication state or source relation was changed.

## 9. Test results

Independent task tests:

```text
docs/reports/qcore_historical_unresolved_evidence_recovery_01/tests/test_evidence_recovery_audit.py
6 passed
```

Assertions include:

- all 1,772 missing records recovered;
- 385 unique source documents;
- all manifests found and valid;
- audit-index-error evidence recorded;
- no source hash mismatch;
- all 933 pairs upgraded explicitly;
- all 983 groups revised to SAME;
- no unresolved row without reason;
- 778-question fingerprint sample has zero mismatches.

## 10. Architecture and data safety

- Production QCore connection was opened read-only.
- All production SQL was SELECT-only.
- No QCore INSERT/UPDATE/DELETE/TRUNCATE/ALTER/DROP.
- No migration, service restart, fingerprint backfill or historical merge.
- No question-relation table or Student API change.
- No original PDF/DOC/DOCX/IMG/Manifest/OCR file was modified.
- No C-drive cleanup or project deletion.
- No Git commit, push, reset, clean or stash.
- New outputs and tests are under `docs/reports/qcore_historical_unresolved_evidence_recovery_01/`.

## 11. Final status

```text
SOURCE PDF / ORIGINAL RECOVERY   = PASS (1,772/1,772; 385 docs)
MANIFEST LINEAGE                 = PASS (1,772 found and valid; audit index error documented)
SOURCE HASH MISMATCH             = 0
MINIO ACCESS                     = ACCESSIBLE / NO CANDIDATE SOURCE
RECLASSIFIED PAIRS               = 933 all SAME_QUESTION
REVISED GROUPS                   = 983 all SAME_QUESTION
REMAINING UNRESOLVED             = 0
FINGERPRINT SAMPLE               = 372 groups / 778 questions / 0 mismatch
PRODUCTION DATA CHANGES          = 0
GIT CHANGES                      = 0
TESTS                            = 6 PASSED
MIMO FINAL REVIEW                = PENDING
```

## 12. MIMO review focus

1. Verify 1,772 recovered records and 385 unique source documents.
2. Verify 245 non-PDF originals are DOCX/DOC.
3. Verify all 1,772 manifests found; `AUDIT_INDEX_ERROR` has first-round-vs-actual diff.
4. Verify no manifest was reconstructed or replaced.
5. Verify 933 pair upgrades are explicit and all 983 groups revised.
6. Verify 08 fingerprint sample size and rule logic.
7. Verify no production write, no Git change and no original-file modification.

## 13. Remaining limitations

1. 1,527 PDF originals have no expected PDF hash in the manifest, so hash status is UNVERIFIED rather than MATCH.
2. The fingerprint validation is a 372-group sample, not a full visual comparison of all 4,019 groups.
3. Similarity relations remain the first-round 8 OPTION_VARIANT pairs; this task only reclassified identity evidence.
4. No historical merge was performed; all canonical proposals remain Owner-review-only.
