# QCore Cross-Source Merge Candidates

- Source database: `qcore_six_subject_accept_01` (read-only)
- Candidate basis: identical revision `content_hash` across more than one `source_document_id`

## Summary

- Groups: 4019
- Questions: 8301
- Revisions: 8324
- Potential merge difference (questions - groups): 4282
- Equivalence: {'CROSS_SOURCE_EQUIVALENCE_CANDIDATE': 4019}
- Risk: {'low': 4019}

## Safety

- No Question, Revision, Instance, Candidate or Publication was changed.
- `CROSS_SOURCE_EQUIVALENCE_CANDIDATE` is still only an Owner-review candidate.
- Any historical merge must separately validate foreign keys, candidate/material references, state history and rollback.

## Files

- `cross_source_question_merge_candidates.csv`
- `cross_source_question_merge_evidence.jsonl`

