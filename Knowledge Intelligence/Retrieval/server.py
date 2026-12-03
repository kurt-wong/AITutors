"""Start the unified retrieval service (derived index, read-only sources)."""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "Knowledge Intelligence"))

from Retrieval.service import app  # noqa: E402

if __name__ == "__main__":
    import uvicorn

    uvicorn.run(app(), host="127.0.0.1", port=8810)
