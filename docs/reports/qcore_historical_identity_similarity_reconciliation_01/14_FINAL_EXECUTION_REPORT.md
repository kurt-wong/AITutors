# Final Execution Report

- Task: `AITUTORS-QCORE-HISTORICAL-QUESTION-IDENTITY-AND-SIMILARITY-RECONCILIATION-01`
- Mode: continuous read-only audit
- Production: QCore `qcore_six_subject_accept_01`
- Production data changes: **0**
- Git changes: **none**
- MIMO review: **PENDING**

## 1. Baseline

Verified live, not copied from the task brief:

```text
Questions          228,506
Revisions          246,164
Instances          228,506
Published          228,492
Unpublished             14
```

Historical fingerprints:

```text
Question content_fingerprint non-null       0
Instance occurrence_fingerprint non-null    0
```

## 2. Candidate scope

```text
Candidate groups                 4,019
Candidate member rows            8,301
Unique candidate Questions       8,175
Shared across groups               126
Group sizes: 2=3,792, 3=192, 4=34, 5=1
Raw within-group pairs           4,582
Deduplicated undirected pairs    4,519
```

`8,301` is member appearances, not 8,301 independent Questions. `4,019` is groups, not confirmed same-question count. The 126 repeated appearances are explicitly recorded in `03_CANDIDATE_GROUP_AUDIT.csv`.

## 3. Classification result

### SAME_QUESTION

```text
Groups                     3,036
Pairwise rows              3,586
Unique Questions           6,325
Instances                  6,329
Revisions                  6,360
```

Minimum evidence applied:

- exact canonical question fingerprint equality;
- source manifest, source Markdown and source PDF present;
- no answer, explanation or publication-state conflict detected;
- source/instance differences are recorded, not removed.

`SAME_QUESTION` is a proposal only. No Question was merged and no Instance or Revision was changed.

### SIMILAR_QUESTION

```text
Pairs                        8
Dimensions                   OPTION_VARIANT (8)
Identity effect              none
```

These 8 pairs share an identical normalized stem but differ in options. They are not merged. Canonical proposals do not apply to them.

No additional METHOD_SIMILAR/KNOWLEDGE_SIMILAR pairs were emitted from shared KnowledgeNode tags or chapter membership. KnowledgeNode mapping was not treated as evidence.

### UNRELATED

```text
Candidate pair count         0
```

No candidate pair passed the threshold for positive unrelated evidence. The absence of unrelated records is not a conversion of unresolved records.

### UNRESOLVED

```text
Groups                       982
Pairwise rows                933
Primary reason               original source artifacts missing or conflicting group evidence
```

These are fail-closed results. The audit does not convert them to SAME or UNRELATED. One candidate group had mixed pair outcomes and was retained as MIXED/unresolved for review.

## 4. Canonical proposals

`05_SAME_QUESTION_CANONICAL_PROPOSALS.csv` contains 3,036 review-only proposals.

Selection was not based solely on oldest/newest/most revisions/published status. It combined:

- published-state availability;
- revision richness/completeness;
- stable Question ID as deterministic tie-break;
- explicit content equality evidence.

For all 3,036 proposals:

```text
answer_conflict          NO
explanation_conflict     NO
published_state_conflict NO
merge_risk               MEDIUM
proposed_action          DO_NOT_MERGE_IN_AUDIT
```

The proposals retain every member Instance and Revision. They are not an authorization to merge.

## 5. Revision / Instance impact

`08_REVISION_AND_INSTANCE_IMPACT.csv` records every group's Questions, Instances, Revisions and source documents. The dry-run preserves all Instances and Revisions; it does not delete or reassign them.

No orphan Instance or orphan Revision is introduced because no write occurred. Production integrity:

```text
orphan Instances   0
orphan Revisions   0
Questions without Instance 0
```

## 6. Source evidence

`13_EVIDENCE_INDEX.csv` traces each candidate Question to:

- Question ID;
- Instance ID;
- Revision ID;
- source document ID;
- source PDF path;
- source PDF SHA256 when available;
- Manifest path;
- source Markdown path and SHA256;
- asset IDs/content hashes;
- file-existence flags.

Evidence gaps:

```text
PDF missing       1,746
Manifest missing  1,522
```

These gaps are why 982 groups remain UNRESOLVED.

## 7. Existing architecture

- QCore has Question, Occurrence/Instance and Revision storage.
- No question-relation table exists.
- Student API exposes list, detail and published bundle; no similarity endpoint.
- Knowledge mapping is a teaching bridge, not an identity or similarity proof.
- DeepTutor consumes Student API; no new direct QCore PostgreSQL path was introduced.
- A minimal future table design is documented in `12_MINIMAL_ARCHITECTURE_EXTENSION_PROPOSAL.md`.
- No schema, migration, API or production code was changed.

## 8. Candidate algorithm audit

The candidate CSV was generated from identical revision `content_hash` across more than one `source_document_id`. The original generator script was not preserved, so exact algorithm replay is impossible; the output and evidence were audited directly.

Findings:

- candidate groups are not disjoint (126 shared Question appearances);
- groups are exact-hash only, so near variants are out of scope;
- exact hash alone was not accepted as SAME evidence;
- source artifacts were not considered by the original candidate generator;
- candidate status was not treated as merge approval.

## 9. Dry-run

`09_DRY_RUN_SUMMARY.md` records that dry-run is local CSV/Markdown only. No SQL simulation wrote to production or isolated databases.

No Question, Instance, Revision, Answer, Explanation, Source, publication state or Candidate was modified.

## 10. File and Git safety

- Root HEAD at audit start: `b03382b51`.
- No commit, push, merge, reset, clean, checkout or stash was performed.
- No project file was deleted or overwritten.
- No existing test assertion or golden digest was changed.
- New outputs are confined to the task directory.
- Preprocessing and unrelated dirty files remain untouched.

## 11. Test status

```text
tests/test_historical_reconciliation.py   8 passed
```

Existing baseline failures remain documented, not converted to PASS:

```text
D9 reimport: 4 passed / 5 failed
Invariants: 2 failed
```

## 12. Final status

```text
CANDIDATE COVERAGE       = COMPLETE (4,019 groups)
PAIRWISE CLASSIFICATION  = COMPLETE (4,519 unique pairs; 4,582 raw)
SAME_QUESTION            = COMPLETE (3,036 groups / 3,586 pairs)
SIMILAR_QUESTION         = COMPLETE (8 pairs)
UNRELATED                = 0 candidate pairs
UNRESOLVED               = FAIL-CLOSED (982 groups / 933 pairs)
CANONICAL PROPOSALS      = 3,036 review-only
DRY-RUN                  = LOCAL FILES ONLY
PRODUCTION DATA CHANGES  = 0
GIT CHANGES              = 0
TESTS                    = 10 AUDIT TESTS + 6 SAFETY TESTS PASSED
MIMO FINAL REVIEW        = PENDING
```

## 13. MIMO review focus

1. Check that 4,019 groups are covered and 126 cross-group repeats are not treated as independent Questions.
2. Check that 8,301 member rows are not reported as 8,301 unique Questions.
3. Check SAME only where fingerprint and source package conditions hold.
4. Check 1,522 missing manifests / 1,746 missing PDFs are represented as UNRESOLVED.
5. Check `UNRELATED=0` is not used to absorb unresolved rows.
6. Check 8 SIMILAR pairs are option variants, symmetric and not merged.
7. Check canonical proposals are not treated as approved merges.
8. Check no production write, no migration and no Git change occurred.
