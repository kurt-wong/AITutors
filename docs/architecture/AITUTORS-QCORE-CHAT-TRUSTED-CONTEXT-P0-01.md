# AITUTORS-QCORE-CHAT-TRUSTED-CONTEXT-P0-01

- Executor: DSH
- Status: implementation and self-check complete
- Architecture decision: `KEEP_DT`
- MIMO independent review: pending
- Preprocessing worktree: preserved unchanged

## 1. Executive summary

Implemented the P0 trusted teaching loop:

```text
image / regions
  → OCR / TSC / QCore candidates
  → auto-confirm only unique clear candidate
  → otherwise user must choose or skip
  → confirmed QCore reference travels with the Chat turn
  → backend re-reads the official QCore detail from Student API
  → labelled formal context enters the LLM/user context
  → LLM teaches from formal facts, without rewriting them
```

No Chat, session, WebSocket, message persistence, OCR, TSC, QCore or learning
runtime was rewritten. No QCore formal question/answer data was modified.

## 2. Baseline

At task start:

```text
Root          61b66f9aa
DeepTutor     244fc20a7
Preprocessing 3a5e822 (pre-existing dirty worktree)
```

Actual final implementation commit is recorded after the commit step in the
delivery message. Root gitlink is updated to the DeepTutor commit.

## 3. P0-A: multi-candidate confirmation

`deeptutor/api/routers/practice.py` now has `_region_match_decision`:

| Situation | Behaviour |
|---|---|
| no candidates | `unmatched` |
| only low confidence | `low_confidence`, no auto adoption |
| one strong candidate | `auto_confirmed` |
| multiple strong candidates within 0.05 score | `awaiting_user_confirmation` |
| multiple strong candidates with clear leader | auto-confirm the leader, keeping evidence |

The score is used as a ranking signal, not called a probability. The response
now carries:

```text
match_status
requires_confirmation
candidates (including title / printed number / type / source identifier)
matched
```

The frontend `ChatComposer` displays the candidates and requires a choice. It
also provides:

```text
跳过确认，按未知题讲解
```

which clears candidate adoption and sends no formal reference. The send button
is blocked while matching or while an unresolved candidate list exists.

Verified with a route-level test: the second synthetic candidate was selected
and persisted as the chosen QCore reference, not the top-ranked one.

## 4. P0-B: QCore formal fact injection

### Client → backend

The browser sends only a `qcore_references` list:

```json
{
  "question_id": "...",
  "revision_id": "...",
  "region_id": "...",
  "match_status": "user_confirmed"
}
```

It never sends answer or explanation text.

### Backend

`deeptutor/services/qcore_context.py`:

1. reads `QCORE_STUDENT_API_BASE`;
2. fetches `/student/questions/{question_id}` from the QCore Student API;
3. rejects revision mismatches;
4. ignores references whose `match_status` is not `auto_confirmed` or
   `user_confirmed`;
5. formats labelled `QCORE_FORMAL_FACT` content including question id,
   revision id, question content, options, official answer, official
   explanation, region id and confirmation status.

The turn executor prepends that block to the effective user message before the
LLM call. The system-facing wrapper explicitly says the facts are authoritative
and must not be replaced or silently corrected.

The request snapshot persists `qcoreReferences` for retry/regeneration and
audit. The user message content remains the learner's own text.

### Verified

- actual `build_qcore_context` against QCore returned the official answer `C`
  and official explanation for question `49153070-...`;
- a real browser turn persisted:
  - `qcoreReferences = [{question_id, revision_id, region_id, match_status}]`
  - original image + `region_1_question.png`;
- assistant answered with the QCore formal answer `C`.

## 5. P0-C: region, revision and lifecycle

- Regions carry stable `region_id`, normalized bbox and intent.
- A selected region maps to one QCore reference; regions are not collapsed into
  one anonymous prompt string.
- QCore context validates `revision_id` and rejects a changed revision.
- Changing a selection replaces the previous reference list.
- Skipping candidates clears references.
- Removing an image attachment clears references.
- Sending a turn clears the pending references after the turn is captured.
- The backend ignores non-confirmed references, so an unconfirmed candidate
  cannot inject answer text.
- The region endpoint always returns `created_learning_record: false`; no
  Attempt/ErrorRecord is created by question selection.
- Unknown Session remains separate; no Candidate/Admission conversion was added.

## 6. P0-D: tests

Combined backend run:

```text
30 passed
```

Coverage includes:

- QCore candidate policy: close candidates require confirmation; clear leader
  auto-confirms; low score does not auto-confirm;
- QCore context: official detail is included; revision mismatch is rejected;
- image region expansion: original retained, crops generated, invalid bbox
  ignored;
- worksheet rendering;
- worksheet API;
- paper grading API;
- practice submission proxy.

Frontend:

```text
node ./scripts/typecheck.mjs   exit 0
```

Browser integration:

- `/student/chat` loads;
- region picker creates/saves a region;
- auto-confirmed QCore path brings formal answer C;
- synthetic multi-candidate path shows the panel, accepts the second candidate,
  and persists that second question/revision in `qcoreReferences`;
- no `Couldn't reach the server`, no `unable to open database file`;
- no learning record created by the question-photo path.

A transient Next/Tailwind content-cache 500 was fixed by rotating the generated
`.next_run` build; no source deletion.

## 7. DT RAG read-only audit

Report: `docs/architecture/DT-RAG-CAPABILITY-AUDIT.md`.

Recommendation: `ADAPT_DT_RAG`.

Observed in current fork:

- real LlamaIndex hybrid BM25 + vector retriever;
- BM25 package importable;
- optional `sentence_transformers.CrossEncoder` reranker;
- source/page/source_document metadata in retrieval results;
- `rag` Chat tool and knowledge-base attachment path.

Current runtime limits:

- no active knowledge base under `data_e2e`;
- no embedding profile configured;
- `sentence_transformers` and `torch` missing;
- `reranker_model` empty;
- no material ingestion/chapter-aware index.

No RAG code, dependency, index, config or Chat call path was modified.

## 8. Explicit non-goals preserved

- No Learning Material Library extension.
- No textbook ingestion.
- No Embedding/Reranker deployment.
- No new vector store or knowledge graph.
- No QCore schema/data change.
- No Unknown Session → Candidate automation.
- No Chat/WebSocket/session rewrite.
- No new RBAC/tenant system.
- No deletion of user/project data.

## 9. Remaining risks

1. QCore candidate scores are ranking signals, not calibrated probabilities.
2. The formal context is a labelled text block, not a separate typed UI
   provenance card; the answer source is visible in the context, but UI
   provenance rendering can be strengthened later.
3. Paper→Chat references and Learning Material retrieval remain deferred.
4. The current RAG code has no configured embedding/knowledge base and cannot be
   used until that is set up.
5. The existing `paper` table is still the only material root; no migration was
   attempted in this task.
6. The region picker is a Chat composer feature; complex multi-region question
   grouping beyond the current order/region-id model is not expanded here.

## 10. Decision

```text
KEEP_DT
```

Evidence:

- multi-candidate confirmation is now a real backend policy and a frontend
  gate;
- the backend selects the user's chosen reference, not implicit top 1;
- QCore formal detail is fetched through Student API and injected into the LLM
  context;
- no core Chat/WebSocket/session rewrite was needed;
- QCore data was not modified;
- regression and browser results pass.

MIMO review is the next independent step. The two known functional gaps
(provenance card polish and Paper→Chat) are non-blocking for this P0 closure but
must remain on the roadmap.
