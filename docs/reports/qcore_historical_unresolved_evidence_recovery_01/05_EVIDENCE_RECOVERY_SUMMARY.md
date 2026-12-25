# Evidence Recovery Summary

- missing_question_records: 1772
- unique_source_documents: 385
- unique_original_files_found: 385
- unique_manifests_found: 385
- recovery_status: {'ORIGINAL_AND_MANIFEST_FOUND': 1772}
- original_type: {'PDF': 1527, 'DOCX': 180, 'DOC': 65}
- source_hash_status: {'UNVERIFIED': 1527, 'MATCH': 245}
- source_hash_mismatch: 0
- priority: {'P2_PUBLISHED_RECOVERED': 1772}
- manifest_classification: {'MANIFEST_FOUND': 1772}
- manifest_audit_index_error: {'AUDIT_INDEX_ERROR': 1772}
- manifest_valid: {True: 1772}
- first_round_same_groups: 3036
- revised_same_groups: 983
- final_same_groups: 4019
- remaining_unresolved_groups: 0
- reclassified_pairs: {'SAME_QUESTION': 933}
- reclassification_change: {'UPGRADED_TO_SAME': 933}
- revised_groups: {'SAME_QUESTION': 983}
- unresolved_reason_rows: 0

All production queries were SELECT-only; recovery writes are local CSV/Markdown only.

## MinIO / backup / search scope

- MinIO was reachable read-only via the running `Aitutor-minio` service.
- Bucket `aitutors-papers`: 2 objects (two small `original.pdf` files), neither a candidate source document.
- Bucket `aitutors-learning-materials`: not used for candidate question sources.
- No candidate source document was recovered from MinIO; local source packages and original-material roots were sufficient.
- No MinIO credential value is recorded.
- Historical DB backup search was not needed because every missing manifest/original was recovered from the local source roots.
- Read-only search roots: `Question Core/runs`, `Preprocessing/runs`, `DeepTutor/runs`, `Preprocessing/original`, `Preprocessing/maintainess`, `ARCHIVE`.

## Hash and evidence status

- 1,527 recovered originals are PDFs with no expected manifest `source.sha256`; hash status is `UNVERIFIED`, not `FOUND`-by-hash.
- 180 DOCX and 65 DOC originals have manifest source SHA and match: 245 `MATCH`.
- 0 `SOURCE_HASH_MISMATCH`.
- All 1,772 manifests parse as valid JSON and have a recognized manifest structure.
- All 1,772 manifest records are `MANIFEST_FOUND`; the first-round evidence index failed to locate them from the stored reference, hence `AUDIT_INDEX_ERROR`.

