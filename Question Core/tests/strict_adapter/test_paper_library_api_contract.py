"""Phase A minimal contract test: Paper Library router registration and token boundary.

This test does not open a database or call MinIO. It verifies the QCore-owned
router and the current internal-token dependency contract only.
"""
from __future__ import annotations

import pytest
from fastapi import HTTPException

from strict_adapter import paper_library_api as api


def test_router_registers_paper_library_paths() -> None:
    specs = {(route.path, tuple(sorted(route.methods or ()))) for route in api.router.routes}
    paths = {path for path, _ in specs}
    assert "/internal/paper-library" in paths
    assert "/internal/paper-library/by-sha/{sha256}" in paths
    assert "/internal/paper-library/{paper_id}" in paths
    assert "/internal/paper-library/{paper_id}/question-links" in paths


def test_internal_token_dependency_rejects_mismatch(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("AITUTORS_INTERNAL_TOKEN", "phase-a-test-token")
    with pytest.raises(HTTPException) as exc:
        api._require_internal_token("wrong")
    assert exc.value.status_code == 403

    # The matching value is accepted; the helper returns None when authorized.
    assert api._require_internal_token("phase-a-test-token") is None
