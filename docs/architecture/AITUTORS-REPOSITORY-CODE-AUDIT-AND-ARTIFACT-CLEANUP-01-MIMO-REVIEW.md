# MiMo Independent Read-Only Review

# Independent Read-Only Review: AITUTORS-REPOSITORY-CODE-AUDIT-AND-ARTIFACT-CLEANUP-01

## Verification performed

I cross-checked the report against each mandated review dimension by re-deriving every numeric claim, tracing deletion scope against stated retention rules, and confirming that no critical evidence class was silently eliminated.

---

## Number Consistency Re-derivation

| Claim | Check | Result |
|---|---|---|
| Grade10 released | 54.68 − 21.54 = 33.14 | ✅ |
| Action breakdown | 19.32 + 13.81 = 33.13 ≈ 33.14 (rounding) | ✅ |
| PDF accounting | 15,286 + 1,253 = 16,539 | ✅ |
| Original corpus delta | 16,539 − 13,158 = 3,381 | ✅ |
| RAG before | 742.1 + (5 × 691.7) = 4,200.6 MB ≈ 4.1 GB | ✅ |
| RAG after | 742.1 + (2 × 691.7) = 2,125.5 MB ≈ 2.08 GB | ✅ |
| RAG released | 3 × 691.7 = 2,075.1 MB ≈ 2.03 GB | ✅ |
| Total released | 33.14 + 2.03 + 0.005 = 35.175 vs stated 35.16 | ⚠️ 0.015 GB rounding drift |
| Lock files | §2.1 reads "20 stale (2 held)" = 20 total; §5 reads "20 removed + 2 remain" = 22 total | ⚠️ ambiguity |

---

## Dimension-by-Dimension Assessment

**Unique evidence / live dependencies** — Canonical `prod_packages_v2` (9,597 packages), original PDF corpus (13,158 files), 1,253 non-canonical historical PDFs, historical manifests/MD/JSON, `docs/reports`, `ARCHIVE`, `results_*.xml`, `*REPORT.md`, and `requirements*.txt` all explicitly retained. RAG retention preserves current index + two distinct snapshots (A and D, different hashes), both integrity-checked. No unique evidence class was eliminated.

**Tracked code mistaken for trash** — Zero tracked deletions. All 83 Preprocessing scripts retained; one-off scripts classified but not moved. `semantic/` and `semantic/v11` both retained. Only tracked *modification* is the README status correction (PLANNED → IMPLEMENTED), which is a documentation fix, not a deletion.

**RAG recovery sufficiency** — Two distinct snapshots retained alongside the active index. Snapshot A (pre-update) and snapshot D (later distinct) have different hashes, so two genuinely different recovery points exist. Both passed `PRAGMA integrity_check`. Adequate under the stated policy; note both are from the same calendar date.

**QCore / LML / learning data** — Report explicitly states read-only queries against LML, zero DB changes. Verification section shows QCore counts (228,506 Questions / Instances) and LML per-subject counts matching pre-cleanup baselines. DeepTutor learning data declared unchanged; service health checks return 200 across all four endpoints.

**Git state** — No commit, no push, heads unchanged. Consistent with §1, §9, and §11. Cleanup is not VCS-restorable; this is acknowledged as a limitation and a future commit set is proposed but not executed.

**Report self-consistency** — Core figures reconcile within rounding tolerance. Two minor discrepancies noted below.

---

## Findings (8 max)

1. **Bulk PDF/image deletions lack per-file pre-delete hashes.** 15,286 PDFs and 213,335 OCR images were removed without storing individual SHA-256 values. Verification relies on the stated rule + aggregate counts in `DELETE_MANIFEST.json`, not on independent per-file proof. Acknowledged in §11 but represents the largest unverifiable deletion surface.

2. **No Git commit — cleanup not VCS-restorable.** All deletions and the README modification exist only on disk and in the archive manifest. Any subsequent accidental loss of `ARCHIVE/repository-hygiene-20261212/` would eliminate the only deletion record. Acknowledged limitation; awaiting owner order for future commit.

3. **OCR regenerability claim untested.** The report asserts images are regenerable from source PDFs but explicitly states "no single-sample regeneration was run." If any OCR pipeline dependency changed since generation, the claim could be false for a subset of images. Mitigated by the fact that source PDFs (canonical + original corpus) are all retained.

4. **Lock file count ambiguity.** §2.1 phrasing "20 stale zero-byte … (2 still held by a live process)" reads as 20 total with 2 held; §5 states 20 removed and 2 remain (= 22 total). One of these readings is wrong; the report should disambiguate.

5. **Total released figure has minor rounding drift.** §10 states ~35.16 GB; components (33.14 + 2.03 + 0.005) sum to ~35.175 GB. Within tolerance but inconsistent with the stated component precision.

6. **PDF overlap explanation asserted without supporting evidence.** The claim that the 3,381-file gap (16,539 − 13,158) is "overlapping copies across three historical trees" is stated without a per-tree breakdown. Key safety properties (canonical completeness, original corpus integrity, non-canonical retention) are independently verified, so this is an explanatory gap rather than a safety gap.

7. **RAG backup coverage is single-date.** Both retained snapshots are from 20261209. If the active index is corrupted and both backups share a systemic issue from that date, there is no older or newer recovery point. Adequate under stated policy but thin if ongoing backup rotation is a requirement.

8. **README modification adds to uncommitted-change debt.** The PLANNED → IMPLEMENTED correction is correct per the cited implementation evidence, but like the DeepTutor and Preprocessing dirty files, it exists only as an uncommitted working-tree change. If the repo is reset or a stash operation runs, this documentation fix would be lost.

---

## Verdict

**ACCEPTED WITH DOCUMENTED LIMITATIONS**

The cleanup correctly preserved all unique evidence, active dependencies, tracked code, and protected data. Numeric claims are internally consistent within rounding tolerance. The three principal limitations — bulk-deletion hash granularity, absent VCS commit, and untested OCR regenerability — are explicitly acknowledged in §11 and do not indicate negligence. The lock-file count ambiguity and rounding drift are cosmetic. No finding constitutes grounds for rejection.
