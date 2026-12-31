# -*- coding: utf-8 -*-
"""Deployment entrypoint for the existing Student API (Option A, QCORE-DEEPTUTOR-STUDENT-INTEGRATION-01).

职责仅限部署层：
    QuestionCoreRepository（只读聚合） → reader → create_student_app(reader) → uvicorn.run

不改 student_api.py / persistence / repository / state / mapper / schema / visibility /
Answer projection / Asset contract。repository 无 list_aggregates 方法（已核），
故聚合枚举在本入口文件内完成（select question_id + get_question_aggregate），
不向 repository 添加任何方法。

运行（须显式声明目标库：本机用户级 QCORE_DATABASE_URL 默认指向其他库，必须覆盖；
aitutors* 保护库由 config.py 拒绝连接）：
    QCORE_DATABASE_URL=postgresql+psycopg2://<user>:<pass>@127.0.0.1:55432/qcore_g4_final_01 \
        python strict_adapter/student_api_server.py

可选环境变量：QCORE_STUDENT_API_HOST（默认 127.0.0.1）、QCORE_STUDENT_API_PORT（默认 8801）。
"""
from __future__ import annotations

import json
import os
import sys
from pathlib import Path
from uuid import UUID

_QC_ROOT = Path(__file__).resolve().parents[1]
for _p in (str(_QC_ROOT), str(_QC_ROOT / "strict_adapter")):
    if _p not in sys.path:
        sys.path.insert(0, _p)


def _list_question_ids(session, limit: int = 50, offset: int = 0) -> list[UUID]:
    from sqlalchemy import text

    rows = session.execute(
        text(
            "select question_id from qcore_questions "
            "order by question_id limit :limit offset :offset"
        ),
        {"limit": limit, "offset": offset},
    )
    return [UUID(str(r[0])) for r in rows]


def make_knowledge_reader(path: str | None = None):
    """Read the derived QuestionNodeMapping artifact; absent file -> empty list."""
    default = _QC_ROOT / "data" / "knowledge_map" / "question_knowledge_v1.jsonl"
    target = Path(path or os.environ.get("QCORE_KNOWLEDGE_MAP", str(default)))
    mapping: dict[str, list] = {}
    if target.is_file():
        for line in target.read_text(encoding="utf-8").splitlines():
            if not line.strip():
                continue
            row = json.loads(line)
            mapping[str(row.get("question_id"))] = row.get("mappings") or []

    def knowledge_reader(question_id: str) -> list:
        return mapping.get(str(question_id), [])

    return knowledge_reader


def make_knowledge_question_finder(path: str | None = None):
    """Return a node -> question-id finder for the derived mapping artifact."""
    default = _QC_ROOT / "data" / "knowledge_map" / "question_knowledge_v1.jsonl"
    target = Path(path or os.environ.get("QCORE_KNOWLEDGE_MAP", str(default)))
    reverse: dict[str, list[str]] = {}
    if target.is_file():
        for line in target.read_text(encoding="utf-8").splitlines():
            if not line.strip():
                continue
            row = json.loads(line)
            qid = str(row.get("question_id") or "")
            if not qid:
                continue
            for mapping in row.get("mappings") or []:
                node_id = str(mapping.get("node_id") or "")
                if node_id:
                    reverse.setdefault(node_id, []).append(qid)

    def finder(node_id: str) -> list[str]:
        return list(reverse.get(str(node_id), []))

    return finder


def make_formal_mapping_reader(path: str | None = None):
    """Read the QCore-owned pilot formal mapping store (accepted by default)."""
    from strict_adapter.knowledge_mapping_store import KnowledgeMappingStore

    target = path or os.environ.get("QCORE_FORMAL_MAPPING_STORE")
    if not target:
        return None
    if str(target).lower().startswith(("postgresql", "postgres")):
        from strict_adapter.postgres_knowledge_mapping_store import PostgresKnowledgeMappingStore
        store = PostgresKnowledgeMappingStore(target)
    else:
        store = KnowledgeMappingStore(target)

    def reader(question_id: str, *, revision_id=None, include_candidates=False, mapping_version=None):
        return store.get(
            question_id,
            revision_id=revision_id,
            mapping_version=mapping_version,
            include_candidates=include_candidates,
        )

    return reader


def make_formal_knowledge_question_finder(path: str | None = None):
    from strict_adapter.knowledge_mapping_store import KnowledgeMappingStore

    target = path or os.environ.get("QCORE_FORMAL_MAPPING_STORE")
    if not target:
        return lambda node_id: []
    if str(target).lower().startswith(("postgresql", "postgres")):
        from strict_adapter.postgres_knowledge_mapping_store import PostgresKnowledgeMappingStore
        store = PostgresKnowledgeMappingStore(target)
    else:
        store = KnowledgeMappingStore(target)

    def finder(node_id: str) -> list[str]:
        return store.accepted_question_ids_for_node(node_id)

    return finder


def make_readers(engine):
    """Build the list/detail readers for one engine (importable for tests)."""
    from question_core.persistence import (
        NotFoundError,
        QuestionCoreRepository,
        session_scope,
    )

    def reader(limit: int = 50, offset: int = 0):
        out = []
        with session_scope(engine) as session:
            repo = QuestionCoreRepository(session)
            for qid in _list_question_ids(session, limit=limit, offset=offset):
                out.append(repo.get_question_aggregate(qid))
        return out

    def one_reader(question_id: str):
        try:
            qid = UUID(str(question_id))
        except (TypeError, ValueError):
            return None
        try:
            with session_scope(engine) as session:
                return QuestionCoreRepository(session).get_question_aggregate(qid)
        except NotFoundError:
            return None

    return reader, one_reader


def make_identity_reader(engine):
    from question_core.persistence import session_scope
    from strict_adapter.question_identity_query import identity_view

    def identity_reader(question_id: str):
        try:
            with session_scope(engine) as session:
                return identity_view(session, question_id)
        except Exception:  # noqa: BLE001
            return None

    return identity_reader


def make_frequency_reader(engine):
    from question_core.persistence import session_scope
    from strict_adapter.question_identity_query import frequency_top

    def frequency_reader(limit: int = 20):
        with session_scope(engine) as session:
            return frequency_top(session, limit)

    return frequency_reader


def main() -> int:
    from question_core.persistence import (
        DatabaseSettings,
        create_db_engine,
    )
    from strict_adapter.student_api import create_student_app
    from strict_adapter.source_document_projection import make_summary_reader

    settings = DatabaseSettings.from_env()
    engine = create_db_engine(settings)
    reader, one_reader = make_readers(engine)
    knowledge_reader = make_knowledge_reader()
    legacy_finder = make_knowledge_question_finder()
    formal_finder = make_formal_knowledge_question_finder()

    def knowledge_question_finder(node_id: str) -> list[str]:
        merged = list(legacy_finder(node_id))
        for qid in formal_finder(node_id):
            if qid not in merged:
                merged.append(qid)
        return merged

    formal_mapping_reader = make_formal_mapping_reader()
    identity_reader = make_identity_reader(engine)
    frequency_reader = make_frequency_reader(engine)
    summary_reader = make_summary_reader(engine)

    app = create_student_app(
        reader,
        one_reader,
        knowledge_reader,
        identity_reader,
        frequency_reader,
        knowledge_question_finder=knowledge_question_finder,
        formal_mapping_reader=formal_mapping_reader,
        summary_reader=summary_reader,
    )

    # Internal Paper Library metadata API for DeepTutor (server-to-server; the
    # gateway never exposes /internal routes). Keeps QCore DB ownership in
    # QCore while DeepTutor keeps only MinIO object access.
    from strict_adapter.paper_library_api import router as paper_library_router

    app.include_router(paper_library_router)

    # 部署层跨源配置（供 DeepTutor web 本地开发源消费）；不触碰路由/响应契约。
    from fastapi.middleware.cors import CORSMiddleware

    app.add_middleware(
        CORSMiddleware,
        allow_origins=["http://localhost:3000", "http://127.0.0.1:3000",
                       "http://localhost:5173", "http://127.0.0.1:5173"],
        allow_methods=["GET"],
        allow_headers=["*"],
    )

    import uvicorn

    host = os.environ.get("QCORE_STUDENT_API_HOST", "127.0.0.1")
    port = int(os.environ.get("QCORE_STUDENT_API_PORT", "8801"))
    print(f"qcore-student-api on http://{host}:{port}  db={settings.dbname}")
    uvicorn.run(app, host=host, port=port)
    return 0


if __name__ == "__main__":
    sys.exit(main())
