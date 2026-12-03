# AITutors P4 Unified Retrieval

Derived retrieval layer over three independent sources:

- QCore published questions — read through the Student API (`/student/questions/{id}` with `X-QCore-Teaching-Content: true`);
- Teaching Materials `TM-0.1` — file-based units, PDF page/unit evidence;
- KFC / V0.1-usable — read-only knowledge nodes and contents.

The index is a **rebuildable derivative** under `.index/`; it is not a fact
store. No source database is written by the indexer or API.

## Build and run

```powershell
# Student API first (read-only production QCore)
python "Question Core\strict_adapter\student_api_server.py"

# Build the derived index
python -c "import sys; sys.path.insert(0,'Knowledge Intelligence'); from Retrieval.indexer import build_index; print(build_index(force=True))"

# Retrieval API (port 8810)
python "Knowledge Intelligence\Retrieval\server.py"

# DeepTutor teaching bridge
cd DeepTutor
python -m deeptutor.services.unified_retrieval --query "什么是氧化还原反应" --subject 化学
```

## Contract

`RetrievalRequest(query, subject, intent, source_types, top_k, allow_auxiliary)`
returns `chunks[]` with source type, source id/revision, evidence refs,
relevance/trust, `eligible_for_generation` and exclusion reason, plus
diagnostics.

Status gates:

- QCore: published only (169 rows in the current production baseline);
- Teaching: `accepted` eligible; `needs_review` only returned when
  `allow_auxiliary=true` and is marked ineligible;
- KFC/V0.1: `candidate` eligible; uncertain/unresolved excluded.

## Evaluation

```powershell
python "Knowledge Intelligence\Retrieval\evaluate.py" --generation
```

`eval_report.json` contains 33 real retrieval cases (23 positive, 10 negative)
and per-source metrics. `generation_report.json` contains the 10 local-model
teaching answers with their source labels. `integration_scenarios.json` records
the knowledge / example / question / comprehensive / source-lookup chain.

## Boundaries

- No QCore writes; no KFC/V0.1 writes; no DeepTutor learning-data writes.
- No copy of QCore facts into DeepTutor storage; the bridge calls the retrieval
  API and the Student API boundary remains authoritative.
- `allow_auxiliary=true` is review/auxiliary only and never marks a
  `needs_review` hit as eligible for formal generation.
- Embedding/pgvector is not used in this baseline; FTS5/trigram + metadata
  filters are the measured baseline.
