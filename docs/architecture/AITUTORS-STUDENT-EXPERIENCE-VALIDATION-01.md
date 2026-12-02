# AITUTORS-STUDENT-EXPERIENCE-VALIDATION-01 — Final Report

- Executor: DSH
- Status: implementation complete in the authorized scope; MIMO review pending
- Implementation commit: `b12e1b1a9` (DeepTutor)
- Architecture decision: **KEEP_DT** with one next-slice condition

## 1. Executive summary

Implemented and verified the first student-experience vertical slices on the
existing DeepTutor runtime:

- Chat image region selection with normalized coordinates, multiple regions,
  move/resize/delete, and three intents.
- Region metadata persisted through Chat attachments; the backend generates
  crop attachments so the existing OCR/multimodal path consumes them.
- A multi-region QCore match endpoint reusing the existing OCR → TSC → QCore /
  Unknown Session flow.
- Thin Student Mode entries: `/student/chat`, `/student/papers`,
  `/student/settings`.
- Paper Library MVP with PDF objects in the existing MinIO and metadata in an
  isolated PostgreSQL schema.
- No Chat, session, WebSocket, message persistence, attachment store, OCR, TSC,
  QCore or learning-data rewrite.
- No QCore question/revision/answer table changes; no Unknown→Candidate auto
  conversion; no new ImageRegion service, RBAC, tenant system or generic
  StorageService.

## 2. Baseline and actual changes

Start-of-task baseline:

```text
Root          61b66f9aa
DeepTutor     244fc20a7
Preprocessing 3a5e822 (pre-existing dirty worktree preserved)
```

Actual changed areas:

| Area | Files |
|---|---|
| Region protocol | `core/context.py`, `core/turn_request.py`, generated/schema turn protocol |
| Region execution | `services/session/turns/executor.py` (`_expand_region_crops`) |
| Region UI | `ImageRegionPicker.tsx`, `image-regions.ts`, `ChatComposer.tsx`, `ChatWorkspace.tsx`, `pending-attachments.ts`, `ChatStateAdapter.tsx` |
| QCore region match | `api/routers/practice.py` |
| Paper backend | `services/paper_library.py`, `api/routers/papers.py`, `api/main.py` |
| Student shell | `app/(student)/layout.tsx`, `StudentNav.tsx`, `student/chat`, `student/papers`, `student/settings` |
| Tests | `tests/test_image_regions.py`, `tests/test_paper_library.py` |
| Ignore hygiene | new `.next_run` / legacy build patterns in `.gitignore` |

No files were deleted; no QCore formal data was modified.

## 3. REA result

Full details: `docs/architecture/STUDENT-EXPERIENCE-VALIDATION-REA.md`.

Key `observed_in_code` findings:

1. Chat attachments travel as base64 through `PendingAttachment` → generated
   `OutgoingAttachment` → `ChatStateAdapter` → turn payload.
2. `ChatStateAdapter` had a local attachment mapping that dropped unknown
   fields; region support required explicit propagation at both the optimistic
   and replay snapshots.
3. The turn executor already materializes base64 images through the attachment
   store and feeds them to OCR/multimodal; adding crops is localized.
4. The existing single-photo QCore path already implements
   OCR → TSC match → QCore detail / Unknown Session; it can be reused per crop.
5. The existing workspace layout provides all Chat providers; a thin student
   layout can reuse them with a whitelist nav.
6. Paper Library has no existing dedicated table; PostgreSQL/MinIO insertion
   was independent of QCore.

`assumed_risk` remains:

- The formal QCore matched answer is currently shown as a composer status, not
  injected as a formal structured answer into the assistant response. The next
  slice should make QCore facts the authoritative teaching context when a
  region matches, instead of leaving the general LLM in full control.
- The student shell duplicates a subset of workspace providers and must be
  rechecked on upstream layout changes.

## 4. Image region implementation

- UI supports drawing, moving, four-corner resizing, deleting, ordering and
  intent selection.
- Coordinates are normalized to the original image; browser zoom does not
  change the rectangle.
- `question`, `answer`, `question_and_answer` are supported.
- Original image is retained. Server creates `region_1_question.png` etc.;
  crops are ordinary image attachments with `region_parent_id` and
  `region_intent`.
- Existing scoring boundary remains: only selecting a question does not create
  an Attempt; no answer identification means no fabricated score.
- Verified persisted user message contains both original image and crop record.

## 5. QCore match / Unknown Session

New route:

```text
POST /api/question-notebook/practice/qcore/photo/regions
```

Behavior:

- accepts original image + JSON regions;
- crops each region with Pillow and runs existing OCR, TSC match, QCore detail;
- returns `matched`, candidates, QCore question, or an Unknown Session id;
- always returns `created_learning_record: false`;
- blocking HTTP/OCR calls run via `asyncio.to_thread`, so a slow match does not
  starve Chat WebSocket.

Verified against the sample question: matched QCore question
`49153070-45cf-46f6-8bf7-ced51a1581a4`, high confidence, score evidence
returned.

## 6. Student Mode

Routes:

```text
/student/chat
/student/chat/[sessionId]
/student/papers
/student/settings
```

- Navigation whitelist: Chat / 题库 / 设置.
- Existing Chat workspace is reused; no RBAC, roles, login service or tenant
  model.
- Chat route base is preserved under `/student/chat` on new session creation.
- Settings page exposes only display preferences (theme/font/line-height/width)
  stored locally; system configuration remains off the student surface.

## 7. Paper Library

Backend:

```text
POST /api/papers                  upload PDF
GET  /api/papers                  filter by subject/exam_type/year/region
GET  /api/papers/{id}             metadata
GET  /api/papers/{id}/file        PDF preview/download
POST /api/papers/{id}/question-links
```

Storage:

```text
MinIO       aitutors-papers / papers/{paper_id}/original.pdf
PostgreSQL  aitutors_library.paper
            aitutors_library.paper_question_link
```

Verified:

- two PDFs uploaded through API/UI;
- SHA-256 recorded and object keys stable;
- MinIO bucket contains both objects;
- PDF endpoints return `%PDF-` content;
- PostgreSQL rows match object keys and hashes;
- question-source link endpoint works.

Limitations:

- metadata is in an isolated schema inside the existing QCore PostgreSQL
  instance, not a separate database;
- `page_count` is nullable and not extracted in this slice;
- Paper→Chat references and a full link editor are not exposed yet.

## 8. Tests and verification

Backend:

```text
tests/test_image_regions.py                 2 passed
tests/test_paper_library.py                 1 passed
tests/test_worksheet_rendering.py           3 passed
tests/test_worksheet_api.py
tests/test_paper_grading_api.py
tests/test_practice_submission_proxy.py
combined                                    24 passed
tests/test_paper_library.py                 1 passed (separate run)
```

Frontend:

```text
node ./scripts/typecheck.mjs                exit 0
```

Browser/integration:

- `/student/chat`, `/student/papers`, `/student/settings` render without
  console errors.
- Region picker opens, draws/saves one region; composer shows “已选 1”.
- Chat with region completes and persists original + `region_1_question.png`.
- QCore region API returns a high-confidence match.
- Paper UI uploads a PDF, lists it, previews it in an iframe.
- Paper API file returns 200 and starts with `%PDF-`.
- MinIO and PostgreSQL data independently verified.

## 9. DeepTutor extension cost

| Change | Scope |
|---|---|
| Image region field propagation | localized, but had to touch the state adapter's duplicate mapping |
| Region picker | new component, local composer state |
| Server-side crops | one helper in turn executor, existing attachment store |
| QCore region match | new route reusing existing photo/TSC/QCore helpers |
| Student shell | new layout + pages, reused providers and ChatWorkspace |
| Paper Library | independent service/router/page |
| Core state machine | **not rewritten** |
| WebSocket semantics | **not changed** |
| Message persistence format | additive field only |
| Existing attachment lifecycle | reused; crops are normal attachments |
| Upstream merge impact | moderate in ChatWorkspace/ChatStateAdapter/composer; isolated elsewhere |

This is a localized extension, not a Chat runtime replacement.

## 10. Unfinished / risks

1. **QCore formal answer authority is not complete.** Region matching is shown
   as a status; the assistant still uses the general LLM with crop attachments.
   Next slice: inject matched QCore facts as the authoritative answer/context,
   with source and confidence labels.
2. **Paper→Chat reference is not complete.** Paper Library has preview/download
   and question-source links, but Chat does not yet consume a paper reference
   object.
3. **Student settings are local-only**, not yet wired into
   `PageCustomization` theme/typography globally.
4. **Paper metadata shares the QCore PostgreSQL instance** in a separate schema;
   no QCore tables are touched, but a separate database may be preferable
   operationally.
5. MinIO credentials are in gitignored `DeepTutor/.env.paper`; the local
   launcher loads them. This is local deployment configuration, not a secret
   committed to source.
6. QCore matching scores are not calibrated probabilities; the UI/report must
   not label them as probabilities.
7. No full Paper page-count extraction or PDF full-text index; not required for
   this slice.

## 11. Decision

**KEEP_DT.**

Evidence:

- Region selection was implemented through composer state, attachment metadata
  and server-side crops without changing Chat/session/WebSocket semantics.
- QCore matching reused existing OCR/TSC/QCore/Unknown primitives.
- Student shell reused existing providers and ChatWorkspace.
- Paper Library was independently added without touching QCore facts.
- No structural blocker was found.

Condition:

The next slice must close the QCore-authority gap and Paper→Chat reference gap
before claiming the student experience complete. These are functional gaps, not
reasons to rewrite the Chat runtime.

## 12. Review status

DSH self-check complete. MIMO independent review is **pending**; this report
does not claim MIMO PASS or Owner acceptance.
