"""Minimal read-only runtime interface for the canonical/evolution layer.

Writes are deliberately service-layer methods (ingestion jobs / reviewed
operations); this API exposes only read access and never exposes internal DBs.
"""
from __future__ import annotations

from pathlib import Path

from fastapi import FastAPI, HTTPException

from .evolution import KnowledgeEvolutionStore
from .query import CanonicalStore


def create_app(
    canonical: CanonicalStore | None = None,
    evolution: KnowledgeEvolutionStore | None = None,
    evolution_root: Path | str | None = None,
) -> FastAPI:
    canonical = canonical or CanonicalStore()
    evolution = evolution or KnowledgeEvolutionStore(
        canonical=canonical, root=evolution_root
    )
    app = FastAPI(title="aitutors-knowledge-canonical", version="0.1.0")

    @app.get("/health")
    def health() -> dict:
        return {"status": "ok", "baseline_nodes": len(canonical.nodes)}

    @app.get("/knowledge/v1/evolution/stats")
    def stats() -> dict:
        return evolution.stats()

    @app.get("/knowledge/v1/evolution/events")
    def events(after_seq: int = 0) -> dict:
        return {"events": evolution.list_events(after_seq=after_seq)}

    @app.get("/knowledge/v1/nodes/{node_id}")
    def node(node_id: str) -> dict:
        found = evolution.get_node(node_id)
        if found is None:
            raise HTTPException(status_code=404, detail="knowledge node not found")
        return found

    @app.get("/knowledge/v1/nodes/{node_id}/contents")
    def contents(node_id: str, tier: str | None = None) -> dict:
        if evolution.get_node(node_id) is None:
            raise HTTPException(status_code=404, detail="knowledge node not found")
        return {
            "node_id": node_id,
            "contents": evolution.contents(node_id, tier=tier),
        }

    @app.get("/knowledge/v1/question-mappings/{question_id}/{revision_id}")
    def question_mappings(question_id: str, revision_id: str) -> dict:
        return {
            "question_id": question_id,
            "revision_id": revision_id,
            "candidates": evolution.question_mapping_candidates(
                question_id, revision_id
            ),
        }

    return app
