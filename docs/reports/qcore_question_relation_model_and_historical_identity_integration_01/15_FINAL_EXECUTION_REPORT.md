# Final Execution Report

- Task: `AITUTORS-QCORE-QUESTION-RELATION-MODEL-AND-HISTORICAL-IDENTITY-INTEGRATION-01`
- Production: QCore `qcore_six_subject_accept_01`
- Migration: `9f4a1c2d3e5b`
- Git commit: `4ad3d5b27` (no push)
- MIMO final review: **PENDING**

## A. Historical identity normalization

```text
Candidate groups                 4,019
Candidate member rows            8,301
Unique candidate Questions       8,175
Cross-group shared Questions       126
SAME edges                       4,519
Final identity groups            3,956
Final members                    8,175
SIMILAR relations                    8
Remaining UNRESOLVED groups          0
```

### Overlap resolution

The 126 cross-group Questions are resolved through SAME connected components. The 4,019 candidate groups collapse to 3,956 identity groups because overlapping candidate groups share Questions. This is not a physical Question reduction: all 8,175 Questions remain.

`03_CROSS_GROUP_OVERLAP_RECONCILIATION.csv` lists every one of the 126 Questions with:

- original candidate groups;
- final identity group;
- resolution;
- fingerprint consistency;
- SIMILAR conflict flag.

### Closure rule

A component was accepted only when all member canonical fingerprints were equal and no SIMILAR edge joined two members. Validation result:

```text
fingerprint-conflicting groups       0
SIMILAR-inside-SAME conflicts        0
```

### SIMILAR separation

```text
SIMILAR relations      8
relation dimension     OPTION_VARIANT
SAME conflicts         0
```

The 8 relations are stored independently; no SIMILAR pair was merged into a SAME group.

## B. Formal relation model

Migration:

```text
9f4a1c2d3e5b_question_identity_relations.py
down_revision 8d3e5f6a7b21
```

Tables:

```text
qcore_question_identity_groups
qcore_question_identity_group_members
qcore_question_identity_same_evidence
qcore_question_relations
```

Constraints include:

- unique group key;
- one member per `(normalization_version, question_id)`;
- unique group/question membership;
- canonical ordered Question pair for SAME evidence;
- canonical ordered pair + type + version for SIMILAR relations;
- FKs to `qcore_questions` and identity groups.

No existing Question/Revision/Instance column or row was rewritten.

## C. Production import

Preview and actual:

```text
identity groups       3,956
group members         8,175
SAME evidence         4,519
SIMILAR relations         8
```

Input SHA256 is recorded in `09_HISTORICAL_IMPORT_REPORT.md`. The importer is idempotent: a second isolated import produced the same counts.

Production data:

```text
Questions          228,506 (unchanged)
Revisions          246,164 (unchanged)
Instances          228,506 (unchanged)
Alembic            9f4a1c2d3e5b
```

## D. Product capability

Internal query:

```text
strict_adapter/question_identity_query.py
identity_view(session, question_id)
```

Student API:

```text
GET /student/questions/{question_id}/identity
```

Production check:

```text
GET list                                   200
GET identity                               200
DeepTutor QCore proxy                      200
```

Real returned group example:

```text
identity_group_id  0e312df5-83e7-5544-98f7-8e3eb76e5c48
question_count     2
occurrence_count   2
paper_count        2
members            2
instances          2
```

`paper_count` counts distinct source documents; `occurrence_count` counts Instances. This distinction prevents same-paper duplicate Instances from inflating paper frequency. Year/exam-type breakdown returns values only when metadata is present; missing metadata is not guessed.

## E. Safety and Git

**Backup before migration:**

```text
D:\QCoreBackups\2026-12-11\qcore_before_9f4a1c2d3e5b.dump
size 561,939,771
sha256 7513DACDEC708307D7F293857AFC3B3968ABAEA7E28CF199EA0BF4C8A0E1B4DF
```

Restore drill:

```text
qcore_relation_restore_check_20261211
restore exit 0
questions 228,506
revisions 246,164
instances 228,506
alembic 8d3e5f6a7b21
```

Production migration and import were executed after isolated rehearsal. QCore API was restarted to load the identity query; other services were not restarted for this task.

Git:

```text
Root commit 4ad3d5b27
push        NOT PERFORMED
DeepTutor   unchanged
Preprocessing dirty preserved
```

## F. Tests

```text
test_identity_route.py       2 passed
test_student_api.py         16 passed
isolated migration          PASS
isolated import             PASS, idempotent
identity view query         PASS
fingerprint group validator 0 conflicts
```

No existing assertion or golden baseline was weakened.

## G. Final status

```text
HISTORICAL IDENTITY NORMALIZATION   = COMPLETE
CROSS-GROUP OVERLAP RESOLUTION      = COMPLETE (126/126)
RELATION SCHEMA MIGRATION           = PASS
HISTORICAL RELATION IMPORT          = PASS
SAME / SIMILAR SEPARATION           = PASS
IDENTITY QUERY                      = PASS
OCCURRENCE STATISTICS                = ACTIVE
ORIGINAL Q/I/R PRESERVATION          = PASS
PRODUCTION BACKUP / RESTORE DRILL    = PASS
GIT PUSH                             = NOT PERFORMED
MIMO FINAL REVIEW                    = PENDING
```

## H. Remaining limitations

1. Year and exam-type statistics are available only when source metadata contains them; 1,547 distinct papers are present, but not all names encode year/exam type.
2. The identity query is intentionally minimal; a full aggregate reporting API is follow-up.
3. Relation rows are `ACTIVE_REVIEW`; no physical merge or canonical rewrite was applied.
4. MIMO independent review has not yet occurred.
5. No Git push was performed.
