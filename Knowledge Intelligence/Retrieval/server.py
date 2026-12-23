"""Start the unified retrieval service (derived index, read-only sources)."""
from __future__ import annotations

import sys
import os
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "Knowledge Intelligence"))

from Retrieval.service import app  # noqa: E402

if __name__ == "__main__":
    import uvicorn

    host = os.environ.get("AITUTORS_RETRIEVAL_HOST", "127.0.0.1")
    port = int(os.environ.get("AITUTORS_RETRIEVAL_PORT", "8810"))
    uvicorn.run(app(), host=host, port=port)
