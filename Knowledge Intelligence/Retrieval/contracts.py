"""Unified retrieval contract for AITutors P4.

Source types stay distinct.  A hit is a *derived* retrieval record; it is never
a replacement for QCore, Teaching Materials or KFC/V0.1 storage.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Literal

SourceType = Literal["qcore_question", "teaching_material", "knowledge_node"]
Intent = Literal[
    "knowledge_explanation",
    "example_learning",
    "question_search",
    "answer_explanation",
    "summary",
    "comprehensive",
    "source_lookup",
]


@dataclass(frozen=True)
class RetrievalRequest:
    query: str
    subject: str | None = None
    intent: Intent | None = None
    source_types: tuple[SourceType, ...] | None = None
    top_k: int = 8
    allow_auxiliary: bool = False


@dataclass
class RetrievalHit:
    content: str
    source_type: SourceType
    source_id: str
    source_revision: str | None
    content_type: str
    subject: str | None
    chapter: str | None
    evidence_refs: list[dict[str, Any]]
    relevance_score: float
    trust_level: str
    eligible_for_generation: bool
    exclusion_reason: str | None = None
    metadata: dict[str, Any] = field(default_factory=dict)


@dataclass
class RetrievalResponse:
    query: str
    intent: Intent
    hits: list[RetrievalHit]
    diagnostics: dict[str, Any]
