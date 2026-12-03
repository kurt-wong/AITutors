"""AITutors unified retrieval (derived index; read-only sources)."""

from .contracts import RetrievalHit, RetrievalRequest, RetrievalResponse
from .service import classify_intent, retrieve

__all__ = ["RetrievalHit", "RetrievalRequest", "RetrievalResponse", "classify_intent", "retrieve"]
