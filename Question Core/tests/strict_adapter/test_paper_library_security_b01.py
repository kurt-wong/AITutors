"""B-01 security and production-contract tests for the Paper Library API.

These tests do not open a database or object store. They lock the fail-closed
token behavior, validation boundaries, and the no-side-effect behavior of
rejected requests.
"""
from __future__ import annotations

import pytest
from fastapi import FastAPI, HTTPException
from fastapi.testclient import TestClient

from strict_adapter import paper_library_api as api


VALID_ID = "11111111-1111-4111-8111-111111111111"
VALID_SHA = "a" * 64


def _client(monkeypatch: pytest.MonkeyPatch) -> TestClient:
    monkeypatch.setenv("AITUTORS_INTERNAL_TOKEN", "phase-b-test-token")
    app = FastAPI()
    app.include_router(api.router)
    return TestClient(app)


def test_token_dependency_fails_closed_when_not_configured(monkeypatch):
    monkeypatch.delenv("AITUTORS_INTERNAL_TOKEN", raising=False)
    with pytest.raises(HTTPException) as exc:
        api._require_internal_token(None)
    assert exc.value.status_code == 503


@pytest.mark.parametrize("provided", [None, "", "wrong-token"])
def test_token_dependency_rejects_missing_or_wrong_token(monkeypatch, provided):
    monkeypatch.setenv("AITUTORS_INTERNAL_TOKEN", "configured-token")
    with pytest.raises(HTTPException) as exc:
        api._require_internal_token(provided)
    assert exc.value.status_code == 403


def test_token_dependency_accepts_exact_token(monkeypatch):
    monkeypatch.setenv("AITUTORS_INTERNAL_TOKEN", "configured-token")
    assert api._require_internal_token("configured-token") is None


def test_unauthenticated_and_unauthorized_calls_have_no_db_side_effect(monkeypatch):
    monkeypatch.setattr(api, "_ensure_schema", lambda: (_ for _ in ()).throw(AssertionError("DDL reached")))
    monkeypatch.setattr(api, "_connect", lambda: (_ for _ in ()).throw(AssertionError("DB reached")))
    client = _client(monkeypatch)

    assert client.get("/internal/paper-library").status_code == 403
    assert client.post(
        "/internal/paper-library",
        json={"id": VALID_ID, "title": "x", "sha256": VALID_SHA, "object_key": "papers/x.pdf"},
    ).status_code == 403
    assert client.post(
        "/internal/paper-library",
        json={"id": VALID_ID, "title": "x", "sha256": VALID_SHA, "object_key": "papers/x.pdf"},
        headers={"X-Aitutors-Internal-Token": "wrong"},
    ).status_code == 403


def test_malformed_payload_and_path_are_rejected_before_storage(monkeypatch):
    monkeypatch.setattr(api, "_ensure_schema", lambda: (_ for _ in ()).throw(AssertionError("DDL reached")))
    monkeypatch.setattr(api, "_connect", lambda: (_ for _ in ()).throw(AssertionError("DB reached")))
    client = _client(monkeypatch)
    h = {"X-Aitutors-Internal-Token": "phase-b-test-token"}

    assert client.post(
        "/internal/paper-library",
        json={"id": "not-a-uuid", "title": "x", "sha256": VALID_SHA, "object_key": "papers/x.pdf"},
        headers=h,
    ).status_code == 422
    assert client.post(
        "/internal/paper-library",
        json={"id": VALID_ID, "title": "x", "sha256": "not-a-sha", "object_key": "papers/x.pdf"},
        headers=h,
    ).status_code == 422
    assert client.post(
        "/internal/paper-library",
        json={"id": VALID_ID, "title": "x", "sha256": VALID_SHA, "object_key": ""},
        headers=h,
    ).status_code == 422
    assert client.get("/internal/paper-library/not-a-uuid", headers=h).status_code == 422
    assert client.get("/internal/paper-library/by-sha/not-a-sha", headers=h).status_code == 422
    assert client.post(
        "/internal/paper-library/not-a-uuid/question-links",
        json={"question_id": "q1"},
        headers=h,
    ).status_code == 422


def test_package_config_and_router_require_token(monkeypatch):
    # An unconfigured API must not be usable even with an arbitrary header.
    client = _client_without_env(monkeypatch)
    assert client.get(
        "/internal/paper-library",
        headers={"X-Aitutors-Internal-Token": "anything"},
    ).status_code == 503


def _client_without_env(monkeypatch: pytest.MonkeyPatch) -> TestClient:
    monkeypatch.delenv("AITUTORS_INTERNAL_TOKEN", raising=False)
    monkeypatch.setattr(api, "_ensure_schema", lambda: (_ for _ in ()).throw(AssertionError("DDL reached")))
    app = FastAPI()
    app.include_router(api.router)
    return TestClient(app)
