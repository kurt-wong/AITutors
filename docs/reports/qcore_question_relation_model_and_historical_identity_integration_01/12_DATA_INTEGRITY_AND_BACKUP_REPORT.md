# Data Integrity and Backup Report

## Production migration

```text
before: 8d3e5f6a7b21
after:  9f4a1c2d3e5b
```

New tables:

```text
qcore_question_identity_groups
qcore_question_identity_group_members
qcore_question_identity_same_evidence
qcore_question_relations
```

## Production records

```text
Questions          228,506   unchanged
Revisions          246,164   unchanged
Instances          228,506   unchanged
Published          228,492   unchanged
Unpublished             14   unchanged
```

New relation rows:

```text
identity groups       3,956
group members         8,175
SAME evidence         4,519
SIMILAR relations         8
```

## Backup

```text
D:\QCoreBackups\2026-12-11\qcore_before_9f4a1c2d3e5b.dump
size   561,939,771 bytes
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

## Safety

- No physical Question merge, ID change, Revision rewrite, Instance reassignment, answer/explanation change or publication change.
- QCore Student API was restarted to load the new relation query code; other services were not restarted for this task.
- No original evidence file was modified.
- No Git push was performed.
