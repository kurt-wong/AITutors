# -*- coding: utf-8 -*-
"""Internal Paper Library API hosted by the QCore service.

Paper PDFs live in MinIO; searchable metadata lives in the ``aitutors_library``
schema of the QCore database.  DeepTutor must not connect to the QCore database
directly, so these endpoints are the only database-facing Paper Library API.
The service is internal-only (not exposed through the public gateway).
"""
from __future__ import annotations

import json
import os
import hmac
import re
import uuid
from typing import Any

import psycopg2
from fastapi import APIRouter, Depends, Header, HTTPException
from psycopg2.extras import RealDictCursor
from pydantic import BaseModel, Field, field_validator

from strict_adapter.paper_library_schema import (
    PaperLibrarySchemaNotProvisioned,
    PaperLibrarySchemaVersionMismatch,
    SCHEMA,
    assert_schema_ready,
)
_UUID_RE = re.compile(r"^[0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{12}$")
_SHA256_RE = re.compile(r"^[0-9a-fA-F]{64}$")


def _bad_request(name: str, value: object) -> HTTPException:
    """Return a validation error without echoing caller-controlled values."""
    return HTTPException(422, f"invalid {name}")


def _require_uuid(value: str, name: str = "paper id") -> str:
    if not isinstance(value, str) or not _UUID_RE.fullmatch(value):
        raise _bad_request(name, value)
    try:
        return str(uuid.UUID(value))
    except (ValueError, AttributeError, TypeError):
        raise _bad_request(name, value) from None


def _require_sha256(value: str) -> str:
    if not isinstance(value, str) or not _SHA256_RE.fullmatch(value):
        raise _bad_request("sha256", value)
    return value.lower()

def _require_internal_token(
    x_aitutors_internal_token: str | None = Header(
        default=None, alias="X-Aitutors-Internal-Token"
    ),
) -> None:
    """Fail closed unless the internal service token is configured and valid.

    The gateway never exposes /internal; this is defence in depth for a
    mis-published core port.
    """
    expected = os.environ.get("AITUTORS_INTERNAL_TOKEN", "").strip()
    if not expected:
        raise HTTPException(503, "internal API token is not configured")
    provided = (x_aitutors_internal_token or "").strip()
    if not provided or not hmac.compare_digest(expected, provided):
        raise HTTPException(403, "invalid internal token")


router = APIRouter(
    prefix="/internal/paper-library",
    tags=["paper-library"],
    dependencies=[Depends(_require_internal_token)],
)


def _dsn() -> str:
    raw = os.environ.get("QCORE_DATABASE_URL", "").strip()
    if not raw:
        raise RuntimeError("QCORE_DATABASE_URL is not configured")
    return raw.replace("postgresql+psycopg2://", "postgresql://", 1)


def _connect():
    return psycopg2.connect(_dsn())


def _ensure_schema() -> None:
    """Compatibility name for the read-only readiness check.

    Schema DDL is now owned by the explicit Alembic provisioning command.
    This function never creates or alters database objects.
    """
    assert_schema_ready(_connect)


def _row(row: dict[str, Any]) -> dict[str, Any]:
    data = dict(row)
    if data.get("id") is not None:
        data["id"] = str(data["id"])
    if data.get("created_at") is not None:
        data["created_at"] = data["created_at"].isoformat()
    return data


def _select_paper(paper_id: str) -> dict[str, Any] | None:
    paper_id = _require_uuid(paper_id)
    _ensure_schema()
    with _connect() as conn:
        with conn.cursor(cursor_factory=RealDictCursor) as cur:
            cur.execute(f"SELECT * FROM {SCHEMA}.paper WHERE id = %s", (paper_id,))
            row = cur.fetchone()
            return _row(row) if row else None


class PaperCreateRequest(BaseModel):
    id: str
    title: str = Field(min_length=1, max_length=500)
    subject: str = ""
    exam_type: str = ""
    year: int | None = Field(default=None, ge=0)
    region: str = ""
    paper_variant: str = ""
    source: str = ""
    visibility: str = "private"
    sha256: str
    object_key: str = Field(min_length=1, max_length=1024)
    page_count: int | None = Field(default=None, ge=0)

    @field_validator("id")
    @classmethod
    def _validate_id(cls, value: str) -> str:
        if not isinstance(value, str) or not _UUID_RE.fullmatch(value):
            raise ValueError("invalid paper id")
        try:
            return str(uuid.UUID(value))
        except (ValueError, AttributeError, TypeError):
            raise ValueError("invalid paper id") from None

    @field_validator("sha256")
    @classmethod
    def _validate_sha256(cls, value: str) -> str:
        if not isinstance(value, str) or not _SHA256_RE.fullmatch(value):
            raise ValueError("invalid sha256")
        return value.lower()


class QuestionLinkRequest(BaseModel):
    question_id: str = Field(min_length=1, max_length=200)
    revision_id: str = ""
    page: int | None = Field(default=None, ge=0)
    region: dict[str, Any] | None = None


@router.get("")
def list_papers(
    subject: str = "",
    exam_type: str = "",
    year: int | None = None,
    region: str = "",
    limit: int = 100,
) -> dict[str, Any]:
    try:
        _ensure_schema()
        clauses, params = [], []
        for column, value in (("subject", subject), ("exam_type", exam_type), ("region", region)):
            if value:
                clauses.append(f"{column} = %s")
                params.append(value)
        if year is not None:
            clauses.append("year = %s")
            params.append(year)
        where = f"WHERE {' AND '.join(clauses)}" if clauses else ""
        params.append(max(1, min(limit, 200)))
        with _connect() as conn:
            with conn.cursor(cursor_factory=RealDictCursor) as cur:
                cur.execute(
                    f"SELECT * FROM {SCHEMA}.paper {where} ORDER BY created_at DESC LIMIT %s",
                    params,
                )
                return {"papers": [_row(row) for row in cur.fetchall()]}
    except Exception as exc:  # noqa: BLE001 - map storage failures to 503
        if isinstance(exc, PaperLibrarySchemaNotProvisioned):
            raise HTTPException(503, "Paper Library schema is not provisioned") from exc
        if isinstance(exc, PaperLibrarySchemaVersionMismatch):
            raise HTTPException(503, "Paper Library schema version is not compatible") from exc
        raise HTTPException(503, "Paper Library storage is unavailable") from exc


@router.get("/by-sha/{sha256}")
def get_paper_by_sha(sha256: str) -> dict[str, Any]:
    sha256 = _require_sha256(sha256)
    try:
        _ensure_schema()
        with _connect() as conn:
            with conn.cursor(cursor_factory=RealDictCursor) as cur:
                cur.execute(f"SELECT * FROM {SCHEMA}.paper WHERE sha256 = %s", (sha256,))
                row = cur.fetchone()
        if not row:
            raise HTTPException(404, "paper not found")
        return {"paper": _row(row)}
    except HTTPException:
        raise
    except Exception as exc:  # noqa: BLE001
        if isinstance(exc, PaperLibrarySchemaNotProvisioned):
            raise HTTPException(503, "Paper Library schema is not provisioned") from exc
        if isinstance(exc, PaperLibrarySchemaVersionMismatch):
            raise HTTPException(503, "Paper Library schema version is not compatible") from exc
        raise HTTPException(503, "Paper Library storage is unavailable") from exc


@router.get("/{paper_id}")
def get_paper(paper_id: str) -> dict[str, Any]:
    paper_id = _require_uuid(paper_id)
    try:
        paper = _select_paper(paper_id)
    except HTTPException:
        raise
    except Exception as exc:  # noqa: BLE001
        if isinstance(exc, PaperLibrarySchemaNotProvisioned):
            raise HTTPException(503, "Paper Library schema is not provisioned") from exc
        if isinstance(exc, PaperLibrarySchemaVersionMismatch):
            raise HTTPException(503, "Paper Library schema version is not compatible") from exc
        raise HTTPException(503, "Paper Library storage is unavailable") from exc
    if not paper:
        raise HTTPException(404, "paper not found")
    return {"paper": paper}


@router.post("")
def create_paper(payload: PaperCreateRequest) -> dict[str, Any]:
    try:
        paper_id = str(uuid.UUID(payload.id))
        _ensure_schema()
        with _connect() as conn:
            with conn.cursor(cursor_factory=RealDictCursor) as cur:
                cur.execute(f"SELECT * FROM {SCHEMA}.paper WHERE sha256 = %s", (payload.sha256,))
                existing = cur.fetchone()
                if existing:
                    return {"paper": _row(existing)}
                cur.execute(
                    f"""
                    INSERT INTO {SCHEMA}.paper
                        (id, title, subject, exam_type, year, region, paper_variant,
                         source, visibility, sha256, object_key, page_count, version)
                    VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,1)
                    RETURNING *
                    """,
                    (
                        paper_id,
                        payload.title,
                        payload.subject,
                        payload.exam_type,
                        payload.year,
                        payload.region,
                        payload.paper_variant,
                        payload.source,
                        payload.visibility,
                        payload.sha256,
                        payload.object_key,
                        payload.page_count,
                    ),
                )
                row = cur.fetchone()
            conn.commit()
            return {"paper": _row(row)}
    except HTTPException:
        raise
    except Exception as exc:  # noqa: BLE001
        if isinstance(exc, PaperLibrarySchemaNotProvisioned):
            raise HTTPException(503, "Paper Library schema is not provisioned") from exc
        if isinstance(exc, PaperLibrarySchemaVersionMismatch):
            raise HTTPException(503, "Paper Library schema version is not compatible") from exc
        raise HTTPException(503, "Paper Library storage is unavailable") from exc


@router.post("/{paper_id}/question-links")
def link_question(paper_id: str, payload: QuestionLinkRequest) -> dict[str, Any]:
    paper_id = _require_uuid(paper_id)
    try:
        _ensure_schema()
        if not _select_paper(paper_id):
            raise HTTPException(404, "paper not found")
        link_id = str(uuid.uuid4())
        with _connect() as conn:
            with conn.cursor(cursor_factory=RealDictCursor) as cur:
                cur.execute(
                    f"""
                    INSERT INTO {SCHEMA}.paper_question_link
                        (id, paper_id, question_id, revision_id, page, region)
                    VALUES (%s,%s,%s,%s,%s,%s)
                    RETURNING *
                    """,
                    (
                        link_id,
                        paper_id,
                        payload.question_id,
                        payload.revision_id,
                        payload.page,
                        json.dumps(payload.region) if payload.region else None,
                    ),
                )
                row = cur.fetchone()
            conn.commit()
            data = dict(row)
            if data.get("id") is not None:
                data["id"] = str(data["id"])
            if data.get("paper_id") is not None:
                data["paper_id"] = str(data["paper_id"])
            if data.get("created_at") is not None:
                data["created_at"] = data["created_at"].isoformat()
            return {"link": data}
    except HTTPException:
        raise
    except Exception as exc:  # noqa: BLE001
        if isinstance(exc, PaperLibrarySchemaNotProvisioned):
            raise HTTPException(503, "Paper Library schema is not provisioned") from exc
        if isinstance(exc, PaperLibrarySchemaVersionMismatch):
            raise HTTPException(503, "Paper Library schema version is not compatible") from exc
        raise HTTPException(503, "Paper Library storage is unavailable") from exc


__all__ = ["router"]
