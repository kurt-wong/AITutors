# Student Experience Validation — Phase 0 REA

- Task: `AITUTORS-STUDENT-EXPERIENCE-VALIDATION-01`
- Scope: current integrated DeepTutor at the working-tree baseline, not full upstream reverse engineering
- Rule: `observed_in_code` means a file/symbol/call chain was inspected; `assumed_risk` means plausible but not proven

## 1. Student routes and shell

Observed:

- Existing chat route: `web/app/(workspace)/chat/page.tsx` and `chat/[sessionId]/page.tsx` render `ChatWorkspace`.
- Workspace shell: `web/app/(workspace)/layout.tsx` provides `CapabilityAccessProvider`, `PageCustomizationProvider`, `WorkspaceRuntimeBoundary`, `ChatRuntimeProvider`, `ReadingProvider`, `AppShell`, `CapabilityGate`.
- New student shell: `web/app/(student)/layout.tsx` reuses those providers plus `StudentNav`.
- Student entries:
  - `/student/chat`
  - `/student/chat/[sessionId]`
  - `/student/papers`
  - `/student/settings`
- `ChatWorkspace` hardcoded `/chat` in two session navigation paths; both now select a base path from the current pathname (`/student/chat` vs `/chat`). This is a small shell adaptation, not a new chat runtime.

Assumed risk:

- The student shell duplicates a subset of the workspace layout. If upstream changes provider requirements, both layouts must be updated. This is acceptable for a thin shell but must be checked on DeepTutor upgrades.

## 2. Chat state and image attachments

Observed:

- Composer state: `web/features/chat/components/ChatWorkspace.tsx` holds `attachments: PendingAttachment[]`.
- Composer rendering: `web/components/chat/home/ChatComposer.tsx`.
- Attachment model: `web/features/chat/controllers/pending-attachments.ts`.
- Outgoing turn payload: `web/features/chat/controllers/buildStartTurnInput.ts`.
- State adapter: `web/features/chat/ChatStateAdapter.tsx`; its local `OutgoingAttachment` mapping previously dropped unknown fields, which is why an attachment field must be explicitly carried through.
- Backend protocol: `deeptutor/core/turn_request.py` (`OutgoingAttachment`) and `deeptutor/core/context.py` (`Attachment`).
- Turn attachment processing: `deeptutor/services/session/turns/executor.py`.

Implemented:

- `ImageRegion` / normalized bbox model in `web/features/chat/model/image-regions.ts`.
- `regions` is carried on `PendingAttachment` → `toOutgoingAttachment` → `ChatStateAdapter` → WebSocket payload → backend record → persisted message attachments.
- Backend `_expand_region_crops` creates ordinary PNG attachment records from normalized regions; existing OCR/multimodal paths therefore need no new OCR engine.
- Original image is retained; crop records carry `region_parent_id` / `region_intent`.

Assumed risk:

- Region crops are currently generated server-side from base64; a future attachment-store-only flow would need a URL download path. Current frontend uploads base64, so this slice works.

## 3. Image region picker

Observed/implemented:

- `web/features/chat/components/ImageRegionPicker.tsx`
- Canvas overlay is an image-sized absolute layer; coordinates are normalized to the original rendered image.
- Supports multiple rectangles, move, four-corner resize, delete, order, and three intents: `question`, `answer`, `question_and_answer`.
- `ChatComposer` adds a “框选题目区域” button when image attachments exist and an `onUpdateAttachmentRegions` callback from `ChatWorkspace`.

Boundary:

- The region picker is a Chat composer state, not a new route or image asset platform.
- `question` selection does not create an Attempt; only an explicit answer/grade path should.

## 4. QCore match and Unknown Session

Observed:

- Existing single-photo path: `POST /api/question-notebook/practice/qcore/photo/question` in `deeptutor/api/routers/practice.py`.
- It runs `_tsc_ocr` → `_tsc_search_text` → `_confirm_match` → QCore Student API; unmatched photos create an Unknown Session JSON and no learning record.
- New multi-region path: `POST /api/question-notebook/practice/qcore/photo/regions`, same primitives per region.
- Blocking TSC/QCore calls are moved to `asyncio.to_thread` so a slow match does not starve the chat WebSocket.
- Frontend after saving regions calls the region endpoint and shows a compact status; chat then sends the original + region crops to the existing turn runtime.

Assumed risk:

- The frontend still sends original + crops to the general LLM. QCore match facts are displayed in the composer status, not injected as a formal structured answer. A later slice should pass the matched QCore context into the response policy; this is not claimed as complete formal answer substitution.

## 5. Paper Library insertion

Observed/implemented:

- New service: `deeptutor/services/paper_library.py`.
- New router: `deeptutor/api/routers/papers.py`, mounted at `/api/papers` in `deeptutor/api/main.py`.
- PDF bytes: MinIO bucket `aitutors-papers`, object key `papers/{paper_id}/original.pdf`.
- Metadata: separate PostgreSQL schema `aitutors_library` in the existing QCore PostgreSQL instance:
  - `paper`
  - `paper_question_link`
- QCore question/revision tables are not modified.
- Existing `QCORE_DATABASE_URL` is used for the connection; MinIO config is read from environment (`MINIO_ENDPOINT`, `MINIO_ACCESS_KEY`, `MINIO_SECRET_KEY`, `MINIO_PAPER_BUCKET`).
- `web/app/(student)/student/papers/page.tsx` provides list, filters, PDF upload, preview iframe, and download/open.

Assumed risk:

- Paper metadata lives in a schema inside the existing QCore PostgreSQL database, not a separate database. It is schema-isolated and does not write QCore tables, but a future deployment should decide whether a separate database is preferred.
- `paper_question_link` API exists but the first UI slice does not yet expose a full “link QCore question to paper” editor.
- PDF page count is not extracted in this slice; the field remains nullable.

## 6. What was not changed

- No rewrite of Chat, session, WebSocket, message persistence, attachment store, OCR, TSC, or QCore Student API.
- No new ImageRegion microservice, region version graph, RBAC, tenant system, or generic multi-backend storage abstraction.
- No change to existing QCore question/revision/answer tables.
- No automatic Unknown Session → Candidate conversion.

## 7. Phase 0 conclusion

The selected vertical slices fit existing insertion points:

- Chat attachments already carry base64 and persist through the turn executor; adding `regions` and server-side crops is a localized extension.
- Chat state adapter needed explicit field propagation; this is exactly the kind of hidden coupling the slice was meant to find.
- QCore matching can reuse the existing photo pipeline per region.
- Paper Library can be an independent route plus independent backend module using existing MinIO/PostgreSQL.

The remaining risk is not “can the UI show a box”; it is whether formal QCore match context should become the authoritative teaching answer rather than a status beside the generic LLM response. That needs the next slice, not a frontend rewrite.
