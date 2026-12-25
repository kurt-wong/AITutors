# Dry-run summary

- Dry-run outputs are local CSV/Markdown only; no SQL writes and no writes to the isolated DB.
- No Question, Instance, Revision, Candidate or Publication was changed.
- Canonical proposals are review-only; no merge executed.
- Every Instance and Revision is preserved in impact rows.
- SAME_QUESTION groups with canonical proposals: 3036.
- Future merge requires separate Owner authorization, backup and rollback.
