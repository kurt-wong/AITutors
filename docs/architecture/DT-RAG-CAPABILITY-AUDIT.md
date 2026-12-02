# DeepTutor RAG Capability Audit

- Task: `AITUTORS-DT-RAG-CAPABILITY-AUDIT-01`
- Mode: read-only code/runtime inspection; no RAG code, dependency, index or configuration was changed
- Scope: current DeepTutor fork at the working tree, not upstream documentation claims

## 1. Conclusion

**Recommendation: `ADAPT_DT_RAG`.**

DeepTutor already contains a real LlamaIndex retrieval implementation with hybrid
BM25 + vector retrieval, an optional cross-encoder reranker, source/page metadata,
and a Chat `rag` tool. The code is not a documentation-only claim.

However, the current runtime cannot serve a real knowledge-base query yet:

- no knowledge base is registered in the active `data_e2e` home;
- no embedding profile is active in the model catalog;
- `sentence-transformers` and `torch` are not installed, so the reranker path is unavailable;
- the `llamaindex.json` settings enable `hybrid`, but there is no index to search.

The right next step is to adapt/reuse this pipeline with a configured embedding
provider and a real material index, not to build a parallel retrieval platform.

## 2. Code evidence (`observed_in_code`)

### 2.1 Hybrid retrieval exists

`deeptutor/services/rag/pipelines/llamaindex/retrievers.py`:

- imports `QueryFusionRetriever` from LlamaIndex;
- implements `bm25_available()` and `effective_retrieval_profile()`;
- builds the official `llama_index.retrievers.bm25.BM25Retriever`;
- composes BM25 and vector retrievers for the `hybrid` profile;
- persists a BM25 sidecar and clamps `top_k` to corpus size;
- degrades to vector-only if BM25 is unavailable.

### 2.2 Reranker exists but is optional

`deeptutor/services/rag/pipelines/llamaindex/rerank.py`:

- lazy-loads `sentence_transformers.CrossEncoder`;
- returns first-stage order if the dependency/model is unavailable;
- converts logits to a source score via sigmoid;
- is controlled by `reranker_model` in `llamaindex.json`; currently `""`.

### 2.3 Source/page evidence exists

`deeptutor/services/rag/pipelines/llamaindex/pipeline.py` emits source records with:

```text
source / file_path
page / page_label
page_index
source_document_id
source_locator
source_digest / source_hash
```

This is sufficient for page-level citations, subject to the actual
document loader preserving page metadata.

### 2.4 Chat integration exists

`deeptutor/tools/builtin/__init__.py` defines `RAGTool` (`name="rag"`), which
queries an attached knowledge base and supports source path/page/region
inspection. Chat attaches knowledge bases through `UnifiedContext.knowledge_bases`.

### 2.5 Configuration state

Active LLM/embedding catalog has no embedding profiles. `data_e2e` has no
registered knowledge-base directory. Current settings:

```json
{
  "retrieval_profile": "hybrid",
  "top_k": 5,
  "reranker_model": "",
  "vector_index_type": "flat"
}
```

### 2.6 Dependency state

Verified in `DeepTutor/.venv`:

```text
llama_index                       importable
llama_index.retrievers.bm25       importable
sentence_transformers             missing
torch                             missing
```

Therefore BM25/vector hybrid code is available in principle, but no embedding
model is configured and the reranker path is unavailable.

## 3. Current limitations

1. **No active knowledge base**: nothing to query in the current runtime.
2. **No embedding profile**: vector retrieval cannot be built.
3. **No reranker dependency**: `reranker_model` would be ignored until
   `sentence-transformers` is installed and a model is configured.
4. **No material ingestion**: the existing knowledge-base ingestion is for
   attached documents, not a chapter-aware Learning Material pipeline.
5. **No chapter structure guarantee**: source/page metadata exists, but
   textbook chapter/unit semantics are not modeled yet.
6. **Upstream vs local**: this audit is based on the current fork's files, not
   upstream docs.

## 4. Recommended reuse path

### Phase 1: minimum retrieval baseline

- Reuse `llamaindex` pipeline and `RAGTool`.
- Configure one embedding model compatible with the deployed environment.
- Create a small test knowledge base from 1–2 documents.
- Start with `vector` or `hybrid` and a small `top_k`.
- Verify returned `source`, `page`, and text snippets.
- Do not install a reranker until the baseline is measured.

### Phase 2: reranker

- Install `sentence-transformers` + a lightweight cross-encoder only if the
  baseline has enough candidate ambiguity to justify it.
- Set `reranker_model` and `rerank_top_k` in `llamaindex.json`.
- Measure Recall@k / MRR / source-page accuracy before/after.
- Keep reranker failure non-fatal, as current code does.

### Phase 3: material-specific adaptation

- Feed chapter-aware material chunks into the same LlamaIndex pipeline.
- Ensure every chunk carries source document, version, chapter and page.
- Add a material-level adapter only if existing `RAGTool` cannot express the
  source reference; do not duplicate the retrieval engine.

## 5. Explicit non-changes

This audit did not:

- modify RAG code;
- configure an embedding model;
- install a reranker or torch;
- create a vector index or knowledge base;
- import upstream Knowledge Center;
- change Chat/WebSocket;
- create database tables;
- start Learning Material Library P1.

## 6. Decision

`ADAPT_DT_RAG`

Reason: the real code already provides hybrid retrieval, optional reranking,
source/page references, and Chat tool access. The missing pieces are runtime
configuration and a real material ingestion/indexing path, not a new retrieval
platform.
