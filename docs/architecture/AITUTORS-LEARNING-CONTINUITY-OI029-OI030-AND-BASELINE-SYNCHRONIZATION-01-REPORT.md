# AITUTORS — Learning Continuity, OI-029/OI-030 and Baseline Synchronization (C-09)

- Task: `AITUTORS-LEARNING-CONTINUITY-OI029-OI030-AND-BASELINE-SYNCHRONIZATION-01`
- Date: 2026-12-25
- Branch: `candidate/deployment-readiness-2026-12`
- Owner decision (2026-12-25): **C-09 ACCEPTED WITH DOCUMENTED LIMITATIONS** (OD-28); OI-029 and OI-030 remain OPEN; not closed on this evidence.
- MIMO code re-review: **PASS WITH DOCUMENTED LIMITATIONS** (H1/H2 and M2/M4 closed; M3/M6 and residuals documented)
- Production Cutover: **NOT AUTHORIZED**

## 1. Executive Summary

C-09 stabilized the historical learning-continuity record in Git, committed the JPG/JPEG/PNG inventory fix, added a bounded OI-029 Mastery↔QCore bridge, hardened the OI-030 deterministic admin-prefix boundary, and prepared C-02 candidate synchronization from the final candidate SHAs.

Completed and verified:

- Phase-1 historical reports, MIMO review, project memory, checkpoint, environment baseline, history index and Open Issues committed and pushed (Root `9b77144`/`78a5f5b`, Preprocessing `fd26663`).
- Inventory `fd26663` verified: JPG/JPEG/PNG recognition, synthetic inventory→batch image consumer→parse/Manifest; 2 unit tests plus synthetic evidence.
- OI-029 mechanism implemented in DeepTutor (`7b550074e`) and QCore-owned API in Root (`12a90132b`): explicit `KnowledgePoint.qcore_node_ids` links, QCore node→questions endpoint, DeepTutor bridge/API, optional target-Mastery evidence. Bounded real-data E2E passed; 0 production links/backfill.
- OI-030 hardened in Preprocessing (`b443efc`→`f86edaf`→`a87f38e`): 27 passed, 1 skipped; 2023 target 19/19/0; new boundary cases.
- MIMO first review FAILed on H1/H2; both fixed in DeepTutor `7b550074`, and M2/M4 fixed as well. MIMO re-review: PASS WITH DOCUMENTED LIMITATIONS.
- Windows 8668, NAS historical production, production QCore/LML/LearningStore data and volumes were not modified. No production migration/backfill/Admission/Publication.

Not closed:

- **OI-029 remains OPEN/PARTIALLY_VERIFIED**: only an explicit bounded bridge; 228,506 current QCore questions are not mapped, current production Mastery KPs have 0 links, and no production backfill was performed. M3/M6 limitations remain.
- **OI-030 remains OPEN**: deterministic fallback is bounded and tested, not a universal Standard A/B proof; final MIMO/Owner closure pending.
- C-02 candidate rebuild/sync is recorded in the post-build delivery evidence; exact image digest is intentionally not embedded in this self-referential commit (see §9/§10 and final delivery message).

## 2. Phase-1 historical consolidation

- Root docs commit `9b77144596bf26631d1a204d206a6f5810013dc3`, cleanup `78a5f5b13b1851b8b81f2f0419f7650f277f4a66`.
- Preprocessing inventory `fd26663f4467867730e512e8a8d42568426ea038`; Root Gitlink updated in `9b77144`.
- Committed: 2026-12-25 real-learning report + MIMO review/session confirmation, project memory/checkpoint, env baseline, runtime overview, Open Issues addendum, history index, and relevant historical Jojo/qcore **Markdown** reports.
- Not committed: large binary/raw historical evidence and test caches; these remain preserved in `.workspaces`/docs working areas. This is a documented recoverability limitation, not deletion.
- Stray `.pytest_cache/README.md` was removed in `78a5f5b`; no test cache is intended in the candidate.

## 3. Repo commits and pushes

| Repo | Commits (C-09) | Purpose |
|---|---|---|
| Root | `9b77144`, `78a5f5b`, `12a9013`, C-09 final docs/QCore/Gitlink commit | Phase-1 docs, cache cleanup, QCore endpoint + Gitlinks, final reports/state |
| DeepTutor | `a9e3854`, `7b550074e` | OI-029 bridge/practice link; MIMO H1/H2/M2/M4 hardening |
| Preprocessing | `fd26663`, `b443efc`, `f86edaf`, `a87f38e` | inventory fix; OI-030 boundary fixes |
| Remote | `candidate/deployment-readiness-2026-12` | pushed for all three repos before final docs/C-02; final Root SHA/push verified in final sync evidence |

No force-push, no history rewrite, no unrelated dirty files committed. The Root final commit's Gitlinks are DeepTutor `7b550074ec6d2035588ed222ed0d358a1b058b68` and Preprocessing `a87f38e57199334ea9b6b9141f1c26d7126e76a5`.

## 4. OI-029 design, implementation and verification

Full design/verification: `docs/architecture/AITUTORS-OI029-KNOWLEDGE-IDENTITY-AND-MASTERY-QCORE-BRIDGE-01.md`.

- Identity contract: Mastery local KP ID (`topic_..._kpX`) is preserved; QCore node (`kfch...`/`kfch2...`) is a separate linked identity. One KP may link multiple nodes; many KPs may share a node; unmapped is allowed. No second knowledge graph/table; no ID replacement.
- QCore Student API: `GET /student/knowledge/{node_id}/questions` (bounded) using the existing 169-question derived map, read-only reverse index; no QCore DB access by DeepTutor.
- DeepTutor: `qcore_node_ids` field, `knowledge_bridge.py`, explicit-link API, `GET /api/question-notebook/practice/qcore/mastery/{path_id}/questions`, optional paired `mastery_path_id`/`mastery_knowledge_point_id` on QCore practice submit. Attempts/evidence use Mastery KP; QCore node preserved in visual context. Graded-only mastery computation; ungraded remains ungraded.
- Tests: bridge **9 passed**; combined OI-029/LML/practice **34 passed, 1 skipped**; QCore knowledge endpoint **2 passed**, QCore Student API **16 passed**, knowledge-map/identity **9 passed**.
- Bounded real-data E2E (`evidence/oi029-real-e2e.txt`): one real LML topic path (6 modules/21 KPs, real LML TopicSource), one real KP linked to `kfch2:化学:3a74542918c0b4d8`, 3 real QCore questions fetched through the running QCore Student API, synthetic-student answer recorded in a temp copy of the Mastery path; evidence carries the Mastery KP, QCore node preserved, mastery changed to 0.5. No production LearningStore/QCore write.
- MIMO found H1 (route returned FastAPI `Response` not dict → 500), H2 (ungraded + graded mastery `TypeError`), M2 (no node/KP membership validation), M4 (ungraded evidence missing QCore node context); all fixed in `7b550074` with tests. MIMO re-review closed H1/H2 and M2/M4 for reported cases.

### 4.1 Remaining OI-029 limitations

- M3: linked QCore attempts live in the target Mastery book; existing QCore-practice reader endpoints still read only `qcore-practice`; they do not show in QCore summary/SRS/recommendation readers.
- M6: `request_id` idempotency is per book; replay to another book can create a second attempt.
- QCore endpoint `total` counts mapped IDs before publication filtering.
- No production links/backfill; current 228,506-question coverage remains 169 historical map entries; 96 KPs dry-run is 0 exact / 44 substring / 52 no-name.
- API-only; no frontend link-management/practice UI. Live Windows 8811 was not restarted; new endpoint is unit/candidate verified.

## 5. Migration dry-run and protection

- Windows production LearningStore and QCore were read-only; target Mastery path remains 0 attempts/0 evidence/0 mastery/0 links; `student-papers` remains 1,821 attempts/1,870 evidence/187 errors.
- 0 production links, 0 backfill, 0 deletions, 0 schema migration.
- Full mapping/backfill needs Owner policy and remains separate authorization. No "OI-029 closed" claim.

## 6. OI-030 fix and regression

Full report: `docs/architecture/AITUTORS-OI030-ADMIN-ANCHOR-BOUNDARY-FIX-01.md`.

- Fix: leading-block-only admin stripping; strong/weak admin terms separated; leading lines may be strong anchor, weak admin term, generic instruction, or full-sentence `本试卷/考生须` preamble. Passage sentence containing `准考证`/`注意事项` is not stripped; later anchors after substantial prose do not trigger a global cut.
- LLM path unchanged: full line-plane context, semantic A/B judgment. Program handles structural validation; deterministic fallback remains heuristic.
- Evidence: `oi030-final-pytest.txt` **27 passed, 1 skipped**; `oi030-final-real-sample.txt` **19 questions / 19 units / 19 standalone / 0 composites**; new boundary tests first-line `准考证`, weak-only prelude, full-sentence prelude, `考试时间安排表` passage.
- First MIMO review found two boundary cases (fixed `f86edaf`); re-review found a full-sentence prelude residual (fixed `a87f38e` with test). OI-030 remains OPEN pending final MIMO/Owner; no universal guarantee claim.

## 7. Inventory final verification

- `fd26663` adds `.jpg/.jpeg/.png` to inventory, JPEG/PNG signature sniffing and extension-mismatch handling.
- Unit: 2 passed (`inventory-image-pytest.txt`).
- Synthetic: inventory found 3 image rows; `batch._list_images` consumed 3; synthetic image+OCR sidecar `parse_one` created Manifest (`inventory-e2e.txt`, `inventory-parse-e2e.txt`). No OCR success fabricated; provider failures remain errors.
- TIFF/BMP remain out of scope. Full same-sample OCR→LLM→Manifest→Adapter→Admission chain remains PARTIAL.

## 8. Document, memory and governance updates

- `docs/operations/ENVIRONMENT_BASELINE.md` — C-09 SHAs/status addendum; C-08/P0 preserved.
- `docs/operations/RUNTIME_AND_DEPLOYMENT_OVERVIEW.md` — C-09 candidate update; production still not authorized.
- `docs/history/OPEN_ISSUES_REGISTER.md` — C-09 addendum; OI-029/OI-030 remain OPEN; no historical rows removed.
- `docs/history/HISTORICAL_RECORD_INDEX.md` — C-09 milestone.
- `.agents/memory/MEMORY.md` + `.agents/memory/checkpoints/2026-12-25-c09-continuity-oi029-oi030-sync.md`.
- OI-029/OI-030 reports and this report.
- MIMO reports: first review FAIL and re-review PASS WITH DOCUMENTED LIMITATIONS are retained in the session/evidence record; no DSH substitution for MIMO.

## 9. Windows / `.workspaces` / NAS C-02 / remote

- Git remote: final Root C-09 commit; DeepTutor `7b550074e`; Preprocessing `a87f38e5`; branch `candidate/deployment-readiness-2026-12`.
- Windows 8668: historical production, health 200, unchanged; not the candidate. Windows local candidate C-09 worktrees point at final SHAs; original dirty main worktree is preserved; final docs are copied for local candidate visibility without overwriting 8668.
- `.workspaces`: C-09 worktrees `c09/worktrees/root`, `preprocessing-oi030`, `deeptutor` at final SHAs; C-08 and other historical worktrees preserved.
- NAS C-02: candidate only under `/volume1/AITutor/c02/`; build/load/update/restart/health/read-only validation from final Root SHA; image tag contains final Root short SHA; exact tag/digest/Compose SHA recorded in post-build delivery evidence. Historical `aitutor-production` untouched.
- Windows 8668 and NAS production counts remain protected: Windows QCore 228,506/246,164, LML 159/12,973/19,225; NAS historical 229,004/246,662, 193/13,817/20,440; T8 498 unchanged.

### C-02 image / final synchronization matrix

| Item | Windows candidate | `.workspaces` candidate | NAS C-02 | Git remote |
|---|---|---|---|---|
| Root SHA | final C-09 Root | final C-09 Root | final C-09 Root source | final C-09 Root |
| DeepTutor SHA | `7b550074e` | `7b550074e` | `7b550074e` source | `7b550074e` |
| Preprocessing SHA | `a87f38e5` | `a87f38e5` | `a87f38e5` source | `a87f38e5` |
| Root Gitlinks | exact | exact | validated | exact |
| C-02 image tag / digest | N/A | N/A | `c02-<final-root-short>` / post-build evidence | N/A |
| Compose/config | N/A | N/A | preserved config; Compose SHA in post-build evidence | N/A |
| Production | Windows 8668 historical | N/A | NAS `aitutor-production` historical | N/A |

Exact C-02 tag, image digest, Compose SHA, container health and validation output are produced after the final Root commit and saved under `.workspaces/c09/evidence/`; the final delivery message reports them. This avoids embedding a digest in the same commit that determines the image tag.

## 10. Protection confirmation

- No Windows 8668 service/config/production data changes; no production restart; health HTTP 200.
- No NAS `aitutor-production` change; no volume deletion; no global prune; only `/volume1/AITutor/c02/`.
- No production QCore/LML/DeepTutor LearningStore migration/backfill; no Admission/Publication; no T8 498 changes.
- No commit of secrets; no force-push; no history rewrite; no unrelated dirty files committed; no cleanup of protected evidence.

## 11. MIMO

- First C-09 review: **FAIL** due H1/H2 (OI-029 central route/mastery crash); also M1-M6/Low.
- Fixed: H1/H2/M2/M4; OI-030 M1 cases plus full-sentence residual; H1 route test, H2 ungraded→graded test, membership test, boundary tests.
- Re-review: **PASS WITH DOCUMENTED LIMITATIONS**; High closed; remaining M3/M6/QCore total/router index and OI-030 bounded heuristic are documented. Final sync review remains a separate MIMO step; DSH does not self-sign.

## 12. Unresolved / next authorization

1. OI-029: Owner mapping policy for 228,506 current questions, production link/backfill, M3 cross-book readers, M6 global request_id, live 8811 endpoint and frontend.
2. OI-030: final MIMO/Owner acceptance; broader deterministic corpus regression; keep fallback bounded.
3. C-02 candidate tag/digest/Compose and OI-029/OI-030 live candidate validation; production cutover NOT AUTHORIZED.
4. T8 498 owner sign-off/RW items; C-04 same-sample chain; TIFF/BMP out of scope; R01; C-06 cleanup inventory.
5. Large raw historical artifacts remain outside Git; Markdown reports and indexes are committed.

## 13. Final status

**C-09 ACCEPTED WITH DOCUMENTED LIMITATIONS (Owner, 2026-12-25; OD-28).** Historical consolidation, inventory fix, bounded OI-029 bridge and hardened OI-030 are committed and locally verified; MIMO code re-review passed with limitations; C-02 candidate sync from Root `d83e9863` is complete. **OI-029 and OI-030 remain OPEN; Production Cutover NOT AUTHORIZED.**
