# Data Integrity Report

Production database: `qcore_six_subject_accept_01` (read-only)

## Production counts

```text
Questions          228,506
Revisions          246,164
Instances          228,506
Published          228,492
Unpublished             14
```

## Recovery scope

```text
Missing-evidence Question records  1,772
Unique source documents              385
Recovered original files              385
Recovered manifests                   385
Reclassified pairs                     933
Revised groups                         983 (all SAME_QUESTION)
Remaining unresolved groups              0
```

## Source integrity

```text
Original PDFs     1,527
Original DOCX       180
Original DOC          65
Manifest valid    1,772
Hash MATCH          245
Hash UNVERIFIED   1,527
Hash MISMATCH         0
```

No original PDF, DOC, DOCX, IMG, manifest, OCR artifact or report was modified.

## Manifest reconciliation

All 1,772 first-round missing manifest records were found in source packages.

```text
MANIFEST_FOUND          1,772
MANIFEST_NOT_FOUND          0
MANIFEST_INVALID            0
AUDIT_INDEX_ERROR       1,772
```

The error was in the first-round evidence index: it used candidate source refs and did not search the package/original roots.

## Database safety

```text
INSERT   = 0
UPDATE   = 0
DELETE   = 0
TRUNCATE = 0
ALTER    = 0
DROP     = 0
Migration = none
```

The connection was opened with `readonly=True`; all outputs were local CSV/Markdown.

## File safety

- No C-drive cleanup or recursive deletion.
- No project/source/original file deleted, overwritten or moved.
- No Git commit, push, reset, clean or stash.
- New audit artifacts are confined to the task report directory.
