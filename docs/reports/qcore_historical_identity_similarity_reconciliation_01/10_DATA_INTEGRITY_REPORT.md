# Data Integrity Report

Database: `qcore_six_subject_accept_01` (read-only)

## Core counts

```text
Questions          228,506
Revisions          246,164
Instances          228,506
orphan Instances   0
orphan Revisions   0
Questions without Instance 0
```

## Publication state (latest state history per Question)

```text
published     228,492
unpublished        14
```

## Identity fields

```text
Question content_fingerprint non-null          0
Instance occurrence_fingerprint non-null       0
```

Historical rows remain NULL. No fingerprint backfill or historical rewrite was performed.

## Candidate coverage

```text
Candidate groups                       4,019
Candidate member rows                  8,301
Unique candidate Questions             8,175
Questions shared across groups         126
Pairwise comparisons                   4,582
```

`4,019` is groups, not confirmed pairs. `8,301` is member appearances, not 8,301 independent Questions.

## Source evidence gaps

Evidence index contains source package locators for candidate Questions. Some historical source packages are not reachable at their recorded locators:

- Questions with source PDF present: 6,429
- Questions with source PDF missing: 1,746
- Questions with manifest present: 6,653
- Questions with manifest missing: 1,522

SAME_QUESTION was not assigned where original source artifacts were missing; those pairs are `UNRESOLVED`. This is the fail-closed rule required by the task.

## Integrity conclusion

No production rows were inserted, updated, deleted, truncated, altered or merged by this audit. The audit only issued SELECT queries and wrote local CSV/Markdown files.
