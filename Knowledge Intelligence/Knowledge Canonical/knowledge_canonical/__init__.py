"""AITutors knowledge-canonical layer.

Read-only, versioned overlay over the accepted ``V0.1-usable`` knowledge
baseline. It does not replace the baseline and never promotes candidate
knowledge to confirmed.
"""

from .builder import LAYER_VERSION, build, check  # noqa: F401
from .query import CanonicalStore, CanonicalLayerError  # noqa: F401

__all__ = ["LAYER_VERSION", "build", "check", "CanonicalStore", "CanonicalLayerError"]
