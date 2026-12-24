"""WP-1 contract tests for explicit Paper Library schema provisioning.

These tests use a fake psycopg2 connection and do not require a database.
The real PostgreSQL SQL-audit tests live with the deployment evidence.
"""
from __future__ import annotations

import psycopg2
import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from strict_adapter import paper_library_api as api
from strict_adapter.paper_library_schema import (
    PaperLibrarySchemaNotProvisioned,
    PaperLibrarySchemaVersionMismatch,
    assert_schema_ready,
)


VALID_ID = "11111111-1111-4111-8111-111111111111"
VALID_SHA = "b" * 64
TOKEN = "wp1-contract-token"


class _Cursor:
    def __init__(self, connection):
        self.connection = connection

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        return False

    def execute(self, sql, params=None):
        self.connection.sql.append(sql)
        if self.connection.raise_invalid_schema:
            raise psycopg2.errors.InvalidSchemaName("missing schema")
        self.connection.last_row = self.connection.version_row

    def fetchone(self):
        return self.connection.last_row


class _Connection:
    def __init__(self, *, version_row=(1,), raise_invalid_schema=False):
        self.sql = []
        self.version_row = version_row
        self.last_row = None
        self.raise_invalid_schema = raise_invalid_schema

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        return False

    def cursor(self, *args, **kwargs):
        return _Cursor(self)

    def commit(self):
        pass


def _client(monkeypatch, connection):
    monkeypatch.setenv("AITUTORS_INTERNAL_TOKEN", TOKEN)
    monkeypatch.setattr(api, "_connect", lambda: connection)
    app = FastAPI()
    app.include_router(api.router)
    return TestClient(app)


def test_year_negative_is_rejected_before_storage(monkeypatch):
    conn = _Connection()
    client = _client(monkeypatch, conn)
    response = client.post(
        "/internal/paper-library",
        headers={"X-Aitutors-Internal-Token": TOKEN},
        json={
            "id": VALID_ID,
            "title": "x",
            "sha256": VALID_SHA,
            "object_key": "papers/x.pdf",
            "year": -1,
        },
    )
    assert response.status_code == 422
    assert conn.sql == []


def test_schema_missing_is_explicit_and_read_only(monkeypatch):
    conn = _Connection(raise_invalid_schema=True)
    client = _client(monkeypatch, conn)
    response = client.get(
        "/internal/paper-library",
        headers={"X-Aitutors-Internal-Token": TOKEN},
    )
    assert response.status_code == 503
    assert response.json()["detail"] == "Paper Library schema is not provisioned"
    assert conn.sql
    assert all(statement.lstrip().upper().startswith("SELECT") for statement in conn.sql)


def test_schema_version_mismatch_is_explicit(monkeypatch):
    conn = _Connection(version_row=(2,))
    client = _client(monkeypatch, conn)
    response = client.get(
        "/internal/paper-library",
        headers={"X-Aitutors-Internal-Token": TOKEN},
    )
    assert response.status_code == 503
    assert response.json()["detail"] == "Paper Library schema version is not compatible"
    assert all(statement.lstrip().upper().startswith("SELECT") for statement in conn.sql)


def test_readiness_check_is_select_only():
    conn = _Connection()
    assert_schema_ready(lambda: conn)
    assert len(conn.sql) == 1
    assert conn.sql[0].lstrip().upper().startswith("SELECT")
    assert "CREATE" not in conn.sql[0].upper()


def test_exceptions_are_public_types():
    assert issubclass(PaperLibrarySchemaNotProvisioned, RuntimeError)
    assert issubclass(PaperLibrarySchemaVersionMismatch, RuntimeError)
