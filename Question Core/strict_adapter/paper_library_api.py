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
import uuid
from typing import Any

import psycopg2
from fastapi import APIRouter, Depends, Header, HTTPException
from psycopg2.extras import RealDictCursor
from pydantic import BaseModel

SCHEMA = "aitutors_library"

def _require_internal_token(
    x_aitutors_internal_token: str | None = Header(
        default=None, alias="X-Aitutors-Internal-Token"
    ),
) -> None:
    """Validate the internal service token when configured.

    The gateway never exposes /internal; this is defence in depth for a
    mis-published core port.
    """
    expected = os.environ.get("AITUTORS_INTERNAL_TOKEN", "").strip()
    if expected and not hmac.compare_digest(expected, x_aitutors_internal_token or ""):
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
    with _connect() as conn:
        with conn.cursor() as cur:
            cur.execute(f"CREATE SCHEMA IF NOT EXISTS {SCHEMA}")
            cur.execute(
                f"""
                CREATE TABLE IF NOT EXISTS {SCHEMA}.paper (
                    id UUID PRIMARY KEY,
                    title TEXT NOT NULL,
                    subject TEXT NOT NULL DEFAULT '',
                    exam_type TEXT NOT NULL DEFAULT '',
                    year INTEGER,
                    region TEXT NOT NULL DEFAULT '',
                    paper_variant TEXT NOT NULL DEFAULT '',
                    source TEXT NOT NULL DEFAULT '',
                    visibility TEXT NOT NULL DEFAULT 'private',
                    sha256 TEXT NOT NULL UNIQUE,
                    object_key TEXT NOT NULL,
                    page_count INTEGER,
                    version INTEGER NOT NULL DEFAULT 1,
                    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
                )
                """
            )
            cur.execute(
                f"""
                CREATE TABLE IF NOT EXISTS {SCHEMA}.paper_question_link (
                    id UUID PRIMARY KEY,
                    paper_id UUID NOT NULL REFERENCES {SCHEMA}.paper(id) ON DELETE CASCADE,
                    question_id TEXT NOT NULL,
                    revision_id TEXT NOT NULL DEFAULT '',
                    page INTEGER,
                    region JSONB,
                    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
                )
                """
            )
        conn.commit()


def _row(row: dict[str, Any]) -> dict[str, Any]:
    data = dict(row)
    if data.get("id") is not None:
        data["id"] = str(data["id"])
    if data.get("created_at") is not None:
        data["created_at"] = data["created_at"].isoformat()
    return data


def _select_paper(paper_id: str) -> dict[str, Any] | None:
    _ensure_schema()
    with _connect() as conn:
        with conn.cursor(cursor_factory=RealDictCursor) as cur:
            cur.execute(f"SELECT * FROM {SCHEMA}.paper WHERE id = %s", (paper_id,))
            row = cur.fetchone()
            return _row(row) if row else None


class PaperCreateRequest(BaseModel):
    id: str
    title: str
    subject: str = ""
    exam_type: str = ""
    year: int | None = None
    region: str = ""
    paper_variant: str = ""
    source: str = ""
    visibility: str = "private"
    sha256: str
    object_key: str
    page_count: int | None = None


class QuestionLinkRequest(BaseModel):
    question_id: str
    revision_id: str = ""
    page: int | None = None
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
        raise HTTPException(503, str(exc)) from exc


@router.get("/by-sha/{sha256}")
def get_paper_by_sha(sha256: str) -> dict[str, Any]:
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
        raise HTTPException(503, str(exc)) from exc


@router.get("/{paper_id}")
def get_paper(paper_id: str) -> dict[str, Any]:
    try:
        paper = _select_paper(paper_id)
    except Exception as exc:  # noqa: BLE001
        raise HTTPException(503, str(exc)) from exc
    if not paper:
        raise HTTPException(404, "paper not found")
    return {"paper": paper}


@router.post("")
def create_paper(payload: PaperCreateRequest) -> dict[str, Any]:
    try:
        _ensure_schema()
        with _connect() as conn:
            with conn.cursor(cursor_factory=RealDictCursor) as cur:
                cur.execute(f"SELECT * FROM {SCHEMA}.paper WHERE sha256 = %s", (payload.sha256,))
                existing = cur.fetchone()
                if existing:
                    return {"paper": _row(existing)}
                paper_id = str(uuid.UUID(payload.id))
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
        raise HTTPException(503, str(exc)) from exc


@router.post("/{paper_id}/question-links")
def link_question(paper_id: str, payload: QuestionLinkRequest) -> dict[str, Any]:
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
        raise HTTPException(503, str(exc)) from exc


__all__ = ["router"]
