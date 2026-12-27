"""AITutors knowledge-canonical layer.

The V0.1-usable baseline stays immutable and version-locked. The canonical
query layer is read-only; controlled candidate evolution is an append-only
overlay (see ``evolution.py``) that never silently promotes candidate
knowledge to confirmed.
"""

from .builder import LAYER_VERSION, build, check  # noqa: F401
from .query import CanonicalStore, CanonicalLayerError  # noqa: F401
from .evolution import KnowledgeEvolutionStore, KnowledgeEvolutionError  # noqa: F401
from .sources import TeachingMaterialSource, MaterialSourceError  # noqa: F401
from .accumulation import (  # noqa: F401
    KnowledgeAccumulationService,
    AccumulationAuthorizationError,
)

__all__ = [
    "LAYER_VERSION",
    "build",
    "check",
    "CanonicalStore",
    "CanonicalLayerError",
    "KnowledgeEvolutionStore",
    "KnowledgeEvolutionError",
    "TeachingMaterialSource",
    "MaterialSourceError",
    "KnowledgeAccumulationService",
    "AccumulationAuthorizationError",
]
