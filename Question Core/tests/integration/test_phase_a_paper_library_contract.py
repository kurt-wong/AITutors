"""Phase A minimal cross-repo contract test for Paper Library.

The QCore-owned FastAPI router and DeepTutor's HTTP client are exercised against
an in-memory fake PostgreSQL connection and fake MinIO object client. No
production database, SQLite file or object store is opened.
"""
from __future__ import annotations

import datetime as dt
import json
import os
import socket
import sys
import threading
import time
import uuid
from pathlib import Path

import pytest

pytest.importorskip("fastapi")
pytest.importorskip("uvicorn")
pytest.importorskip("httpx")


def _deep_root() -> Path:
    candidates: list[Path] = []
    env = os.environ.get("DEEPTUTOR_ROOT", "").strip()
    if env:
        candidates.append(Path(env))
    candidates.append(Path(__file__).resolve().parents[3] / "DeepTutor")
    for candidate in candidates:
        if (candidate / "deeptutor" / "services" / "paper_library.py").exists():
            return candidate
    pytest.skip("DeepTutor source not available (set DEEPTUTOR_ROOT for the paired contract test)")


class _FakeCursor:
    def __init__(self, state: dict[str, dict]) -> None:
        self.state = state
        self.rows: list[dict] = []

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc, tb):
        return False

    def execute(self, sql: str, params=None) -> None:  # noqa: ANN001
        q = " ".join(str(sql).split()).lower()
        params = tuple(params or ())
        if q.startswith("insert into aitutors_library.paper "):
            paper_id, title, subject, exam_type, year, region, paper_variant, source, visibility, sha256, object_key, page_count = params
            row = {
                "id": paper_id,
                "title": title,
                "subject": subject,
                "exam_type": exam_type,
                "year": year,
                "region": region,
                "paper_variant": paper_variant,
                "source": source,
                "visibility": visibility,
                "sha256": sha256,
                "object_key": object_key,
                "page_count": page_count,
                "version": 1,
                "created_at": dt.datetime.now(dt.timezone.utc),
            }
            self.state["papers"][paper_id] = row
            self.rows = [row]
            return
        if q.startswith("insert into aitutors_library.paper_question_link"):
            link_id, paper_id, question_id, revision_id, page, region = params
            row = {
                "id": link_id,
                "paper_id": paper_id,
                "question_id": question_id,
                "revision_id": revision_id,
                "page": page,
                "region": region,
                "created_at": dt.datetime.now(dt.timezone.utc),
            }
            self.state["links"].append(row)
            self.rows = [row]
            return
        if "from aitutors_library.paper where sha256" in q:
            sha256 = params[0]
            self.rows = [v for v in self.state["papers"].values() if v.get("sha256") == sha256]
            return
        if "from aitutors_library.paper where id" in q:
            paper_id = params[0]
            row = self.state["papers"].get(paper_id)
            self.rows = [row] if row else []
            return
        if "from aitutors_library.paper" in q:
            # The minimal contract test does not exercise filters.
            self.rows = list(self.state["papers"].values())
            return
        raise AssertionError(f"unexpected SQL in fake DB: {q}")

    def fetchone(self):
        return self.rows[0] if self.rows else None

    def fetchall(self):
        return list(self.rows)


class _FakeConn:
    def __init__(self, state: dict[str, dict]) -> None:
        self.state = state

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc, tb):
        return False

    def cursor(self, cursor_factory=None):  # noqa: ANN001
        return _FakeCursor(self.state)

    def commit(self) -> None:
        return None


class _FakeMinio:
    def __init__(self) -> None:
        self.puts: list[dict] = []

    def put_object(self, **kwargs) -> None:
        self.puts.append(kwargs)

    def head_bucket(self, **kwargs) -> None:
        return None

    def create_bucket(self, **kwargs) -> None:
        return None


def test_paper_library_api_client_pair(monkeypatch: pytest.MonkeyPatch) -> None:
    import uvicorn
    from fastapi import FastAPI

    deep_root = _deep_root()
    if str(deep_root) not in sys.path:
        sys.path.insert(0, str(deep_root))

    from deeptutor.services import paper_library as client
    from strict_adapter import paper_library_api as api

    state: dict[str, dict] = {"papers": {}, "links": []}
    monkeypatch.setattr(api, "_ensure_schema", lambda: None)
    monkeypatch.setattr(api, "_connect", lambda: _FakeConn(state))
    monkeypatch.setattr(client, "_minio", lambda: _FakeMinio())
    monkeypatch.setenv("AITUTORS_INTERNAL_TOKEN", "phase-a-contract-token")

    app = FastAPI()
    app.include_router(api.router)

    sock = socket.socket()
    sock.bind(("127.0.0.1", 0))
    port = sock.getsockname()[1]
    sock.close()
    server = uvicorn.Server(
        uvicorn.Config(app, host="127.0.0.1", port=port, log_level="error", lifespan="off")
    )
    thread = threading.Thread(target=server.run, daemon=True)
    thread.start()
    for _ in range(100):
        if server.started:
            break
        time.sleep(0.05)
    try:
        assert server.started, "test Paper Library API server did not start"
        monkeypatch.setenv("QCORE_STUDENT_API_BASE", f"http://127.0.0.1:{port}")

        created = client.create_paper(
            data=b"%PDF-1.7\n% synthetic phase-a contract test\n",
            filename="phase-a-contract.pdf",
            title="Phase A synthetic paper",
            subject="test",
            exam_type="synthetic",
        )
        assert created["title"] == "Phase A synthetic paper"
        assert created["sha256"]
        paper_id = created["id"]

        listing = client.list_papers()
        assert [row["id"] for row in listing] == [paper_id]
        fetched = client.get_paper(paper_id)
        assert fetched is not None and fetched["id"] == paper_id
        by_sha = client._get_paper_by_sha(created["sha256"])
        assert by_sha is not None and by_sha["id"] == paper_id

        linked = client.link_question(
            paper_id,
            "synthetic-question-id",
            revision_id="synthetic-revision-id",
            page=1,
            region={"x": 1, "y": 2, "w": 3, "h": 4},
        )
        assert linked["paper_id"] == paper_id
        assert linked["question_id"] == "synthetic-question-id"
        assert state["links"][0]["page"] == 1
    finally:
        server.should_exit = True
        thread.join(timeout=10)
