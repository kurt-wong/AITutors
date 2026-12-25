# QCore Ingestion Question Reuse Readiness

## Current code path

Actual path:

```text
strict_adapter/admission.py
  admit() -> canonical fingerprint + occurrence fingerprint
strict_adapter/ingest.py
  persist_mapping()
    find_question_id_by_content_fingerprint()
    find_question_id_by_content_hash()
    resolve_identity()/find_instance_by_slot()
    find_instance_by_occurrence_fingerprint()
    repo.ensure_instance_id()
```

## Current capabilities

- computes canonical question fingerprint;
- looks up an existing Question by exact content fingerprint;
- has a legacy exact-content-hash fallback;
- resolves source/occurrence identity;
- creates new Question/Instance through the existing formal path;
- returns `ensure_instance_id()` for occurrence persistence.

## Current gaps

1. `persist_mapping()` does **not** query `qcore_question_identity_groups`, `qcore_question_identity_group_members`, or `qcore_question_identity_same_evidence`.
2. The 3,956 formal groups are readable, but Admission does not use them to select a canonical or group member.
3. There is no new-Question candidate audit record tied to an existing identity group.
4. `ACTIVE_REVIEW` groups do not have an approved canonical Question for automatic reuse.
5. Exact fingerprint lookup covers future Questions whose fingerprints are populated; historical Questions have NULL `content_fingerprint`, so historical reuse still relies on content-hash/source fallback when applicable.
6. The current code can safely create an independent Question when no exact match is found; it does not need to force a merge.

## Minimum future work

- Add a read-only candidate query: exact group membership by fingerprint, then SAME evidence lookup.
- Record an audit candidate for the new Question; do not automatically add it to the group.
- Require a formal approval/decision before group membership becomes active.
- Add an explicit canonical selection record before any automatic reuse.
- Preserve new Question and new Instance if the candidate is uncertain.
- No LLM may directly write a formal SAME relation.

## Conclusion

QCore **does not yet have automatic historical Question reuse**, but it has the necessary formal group/query data and a safe independent-create path. Automatic reuse should be a separate implementation task after canonical/review policy is approved.

No ingestion code was changed in this audit.
