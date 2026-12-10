# Future Question Identity Integration

This task does not change Admission's automatic Question reuse path.

## Minimum planned integration

1. New Question gets its canonical content fingerprint through the existing Admission/identity code.
2. Query existing identity groups by exact canonical fingerprint.
3. If one exact group exists, record a SAME candidate/evidence for review.
4. Do not automatically attach a new Question to a group without the formal confirmation step.
5. SIMILAR candidates may be recorded only with dimensions and evidence.
6. If no exact group exists, create the Question as an independent record.
7. LLM output may be evidence only; it may not create or mutate formal SAME relations.

## Current implementation boundary

The relation schema and read-only identity query are implemented. Automatic new-Question grouping is deferred because it must not silently mutate formal identity. Existing Admission / Identity behavior remains unchanged.

## Safety

- no hidden REUSE on first fingerprint match;
- no deletion;
- no automatic publication;
- no LLM relation writes;
- all relation evidence remains reviewable.
