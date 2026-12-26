"""PostgreSQL isolated mapping store for QCore OI-029-03.

Used only against explicitly configured isolated PostgreSQL databases. The
production QCore database is never selected by this module's tests.
"""
from __future__ import annotations

import json
from datetime import datetime, timezone
from typing import Any

from .knowledge_mapping_store import (
    ACCEPTABLE_STATUSES,
    WRITABLE_STATUSES,
    MappingValidationError,
    KnowledgeMappingStore,
)


def _utc() -> str:
    return datetime.now(timezone.utc).isoformat()


class PostgresKnowledgeMappingStore:
    def __init__(self, dsn: str) -> None:
        import psycopg2

        if str(dsn).lower().startswith("postgresql+psycopg2"):
            dsn = str(dsn).replace("postgresql+psycopg2", "postgresql", 1)
        self.dsn = str(dsn)
        self._psycopg2 = psycopg2
        self._init()

    def _connect(self):
        return self._psycopg2.connect(self.dsn)

    def _init(self) -> None:
        with self._connect() as con, con.cursor() as cur:
            cur.execute("""
                CREATE TABLE IF NOT EXISTS qcore_formal_mapping_versions (
                    question_id TEXT NOT NULL, revision_id TEXT NOT NULL,
                    mapping_version TEXT NOT NULL, status TEXT NOT NULL,
                    input_sha256 TEXT, contract_version TEXT, foundation_version TEXT,
                    model_id TEXT, model_version TEXT, prompt_version TEXT,
                    source_run_id TEXT, reason TEXT, created_at TEXT NOT NULL,
                    confirmation_method TEXT, reviewed_at TEXT, reviewed_by TEXT,
                    review_note TEXT,
                    PRIMARY KEY (question_id, revision_id, mapping_version)
                )
            """)
            cur.execute("""
                CREATE TABLE IF NOT EXISTS qcore_formal_mapping_nodes (
                    question_id TEXT NOT NULL, revision_id TEXT NOT NULL,
                    mapping_version TEXT NOT NULL, node_id TEXT NOT NULL,
                    role TEXT NOT NULL, parent_primary_node_id TEXT,
                    confidence DOUBLE PRECISION, confidence_level TEXT,
                    confidence_source TEXT, evidence_quote TEXT NOT NULL,
                    evidence_anchor_json TEXT, reason TEXT, rule_ids_json TEXT,
                    created_at TEXT NOT NULL,
                    PRIMARY KEY (question_id, revision_id, mapping_version, node_id, role)
                )
            """)
            cur.execute("CREATE INDEX IF NOT EXISTS ix_qcore_formal_mapping_node ON qcore_formal_mapping_nodes(node_id, role)")

    def put_version(self, *, question_id: str, revision_id: str, mapping_version: str,
                    mappings: list[dict[str, Any]], status: str = "candidate",
                    input_sha256: str = "", contract_version: str = "qcore-dt-knowledge-contract/v1",
                    foundation_version: str = "V0.1-usable", model_id: str = "",
                    model_version: str = "", prompt_version: str = "", source_run_id: str = "",
                    reason: str = "") -> dict:
        if status not in WRITABLE_STATUSES:
            raise MappingValidationError(f"invalid status: {status}")
        KnowledgeMappingStore._validate_nodes(mappings, require_verified=False)
        now = _utc()
        with self._connect() as con, con.cursor() as cur:
            cur.execute("select status from qcore_formal_mapping_versions where question_id=%s and revision_id=%s and mapping_version=%s", (question_id, revision_id, mapping_version))
            if cur.fetchone():
                return self.get(question_id, revision_id, mapping_version, include_candidates=True) or {}
            cur.execute("""insert into qcore_formal_mapping_versions
                (question_id,revision_id,mapping_version,status,input_sha256,contract_version,foundation_version,model_id,model_version,prompt_version,source_run_id,reason,created_at,confirmation_method)
                values (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)""",
                (question_id, revision_id, mapping_version, status, input_sha256, contract_version,
                 foundation_version, model_id, model_version, prompt_version, source_run_id, reason, now, None))
            for item in mappings:
                cur.execute("""insert into qcore_formal_mapping_nodes
                    (question_id,revision_id,mapping_version,node_id,role,parent_primary_node_id,confidence,confidence_level,confidence_source,evidence_quote,evidence_anchor_json,reason,rule_ids_json,created_at)
                    values (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)""",
                    (question_id, revision_id, mapping_version, item["node_id"], item["role"],
                     item.get("parent_primary_node_id"), item.get("confidence"), item.get("confidence_level"),
                     item.get("confidence_source"), item["evidence_quote"],
                     json.dumps(item.get("evidence_anchor") or {}, ensure_ascii=False), item.get("reason"),
                     json.dumps(item.get("rule_ids") or [], ensure_ascii=False), now))
        return self.get(question_id, revision_id, mapping_version, include_candidates=True) or {}

    def review(self, *, question_id: str, revision_id: str, mapping_version: str,
               decision: str, reviewed_by: str, note: str = "") -> dict:
        if decision not in {"accept", "reject"} or not str(reviewed_by or "").strip():
            raise MappingValidationError("decision and reviewed_by are required")
        version = self.get(question_id, revision_id, mapping_version, include_candidates=True)
        if not version or version.get("status") not in ACCEPTABLE_STATUSES:
            raise MappingValidationError("mapping version not reviewable")
        if decision == "accept":
            if not version.get("nodes"):
                raise MappingValidationError("cannot accept version without nodes")
            KnowledgeMappingStore._validate_nodes(version["nodes"], require_verified=True)
            target = "accepted"
        else:
            target = "rejected"
        with self._connect() as con, con.cursor() as cur:
            cur.execute("update qcore_formal_mapping_versions set status=%s, confirmation_method=%s, reviewed_at=%s, reviewed_by=%s, review_note=%s where question_id=%s and revision_id=%s and mapping_version=%s",
                        (target, "human_review", _utc(), reviewed_by, note, question_id, revision_id, mapping_version))
        return self.get(question_id, revision_id, mapping_version, include_candidates=True) or {}

    def auto_confirm(self, *, question_id: str, revision_id: str, mapping_version: str, note: str = "") -> dict:
        version = self.get(question_id, revision_id, mapping_version, include_candidates=True)
        if not version or version.get("status") not in ACCEPTABLE_STATUSES or not version.get("nodes"):
            raise MappingValidationError("mapping version not auto-confirmable")
        KnowledgeMappingStore._validate_nodes(version["nodes"], require_verified=True)
        with self._connect() as con, con.cursor() as cur:
            cur.execute("update qcore_formal_mapping_versions set status='accepted', confirmation_method='rule_auto', reviewed_at=%s, reviewed_by=null, review_note=%s where question_id=%s and revision_id=%s and mapping_version=%s",
                        (_utc(), note or "auto-confirmed by contract validation", question_id, revision_id, mapping_version))
        return self.get(question_id, revision_id, mapping_version, include_candidates=True) or {}

    def get(self, question_id: str, revision_id: str | None = None, mapping_version: str | None = None, *, include_candidates: bool = False) -> dict:
        where = ["question_id=%s"]; args: list[Any] = [question_id]
        if revision_id:
            where.append("revision_id=%s"); args.append(revision_id)
        if mapping_version:
            where.append("mapping_version=%s"); args.append(mapping_version)
        if not include_candidates:
            where.append("status='accepted'")
        with self._connect() as con, con.cursor() as cur:
            cur.execute("select question_id,revision_id,mapping_version,status,input_sha256,contract_version,foundation_version,model_id,model_version,prompt_version,source_run_id,reason,created_at,confirmation_method,reviewed_at,reviewed_by,review_note from qcore_formal_mapping_versions where " + " and ".join(where) + " order by created_at desc", args)
            cols = [d[0] for d in cur.description]; versions = [dict(zip(cols, r)) for r in cur.fetchall()]
            if not versions:
                return {"question_id": question_id, "revision_id": revision_id, "available": False, "versions": [], "nodes": []}
            chosen = versions[0]
            cur.execute("select node_id,role,parent_primary_node_id,confidence,confidence_level,confidence_source,evidence_quote,evidence_anchor_json,reason,rule_ids_json from qcore_formal_mapping_nodes where question_id=%s and revision_id=%s and mapping_version=%s order by role,node_id", (chosen["question_id"], chosen["revision_id"], chosen["mapping_version"]))
            nc = [d[0] for d in cur.description]; nodes = [dict(zip(nc, r)) for r in cur.fetchall()]
        for n in nodes:
            n["evidence_anchor"] = json.loads(n.pop("evidence_anchor_json") or "{}")
            n["rule_ids"] = json.loads(n.pop("rule_ids_json") or "[]")
        result = dict(chosen)
        result.update({"available": True, "versions": versions, "nodes": nodes})
        return result

    def accepted_question_ids_for_node(self, node_id: str) -> list[str]:
        with self._connect() as con, con.cursor() as cur:
            cur.execute("select distinct n.question_id from qcore_formal_mapping_nodes n join qcore_formal_mapping_versions v on v.question_id=n.question_id and v.revision_id=n.revision_id and v.mapping_version=n.mapping_version where n.node_id=%s and v.status='accepted' order by n.question_id", (node_id,))
            return [str(r[0]) for r in cur.fetchall()]

    @staticmethod
    def student_projection(result: dict) -> dict:
        return KnowledgeMappingStore.student_projection(result)
