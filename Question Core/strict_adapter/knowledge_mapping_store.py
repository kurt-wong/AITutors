"""Minimal QCore-owned formal question knowledge mapping store (M2 pilot).

This is an isolated-pilot sidecar: it lets QCore own versioned mapping results
without modifying production QCore data. The production target remains a
QCore-derived relational store; this module deliberately keeps the ownership
and read/acceptance boundary explicit. No legacy JSONL row is promoted here.
"""
from __future__ import annotations

import json
import sqlite3
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

ROLES = {"primary", "secondary", "supporting"}
ACCEPTABLE_STATUSES = {"candidate", "needs_review"}
WRITABLE_STATUSES = {"candidate", "needs_review", "no_match", "invalid"}
DEFAULT_PATH = Path(__file__).resolve().parents[1] / "data" / "knowledge_map" / "oi029_formal_mappings.sqlite3"


class MappingValidationError(ValueError):
    pass


def _utc() -> str:
    return datetime.now(timezone.utc).isoformat()


class KnowledgeMappingStore:
    def __init__(self, path: str | Path | None = None) -> None:
        self.path = Path(path or DEFAULT_PATH)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self._init()

    def _connect(self) -> sqlite3.Connection:
        con = sqlite3.connect(self.path, timeout=10)
        con.row_factory = sqlite3.Row
        return con

    def _init(self) -> None:
        with self._connect() as con:
            con.executescript(
                """
                CREATE TABLE IF NOT EXISTS mapping_versions (
                    question_id TEXT NOT NULL,
                    revision_id TEXT NOT NULL,
                    mapping_version TEXT NOT NULL,
                    status TEXT NOT NULL,
                    input_sha256 TEXT,
                    contract_version TEXT,
                    foundation_version TEXT,
                    model_id TEXT,
                    model_version TEXT,
                    prompt_version TEXT,
                    source_run_id TEXT,
                    reason TEXT,
                    created_at TEXT NOT NULL,
                    confirmation_method TEXT,
                    reviewed_at TEXT,
                    reviewed_by TEXT,
                    review_note TEXT,
                    PRIMARY KEY (question_id, revision_id, mapping_version)
                );
                CREATE TABLE IF NOT EXISTS mapping_nodes (
                    question_id TEXT NOT NULL,
                    revision_id TEXT NOT NULL,
                    mapping_version TEXT NOT NULL,
                    node_id TEXT NOT NULL,
                    role TEXT NOT NULL,
                    parent_primary_node_id TEXT,
                    confidence REAL,
                    confidence_level TEXT,
                    confidence_source TEXT,
                    evidence_quote TEXT NOT NULL,
                    evidence_anchor_json TEXT,
                    reason TEXT,
                    rule_ids_json TEXT,
                    created_at TEXT NOT NULL,
                    PRIMARY KEY (question_id, revision_id, mapping_version, node_id, role)
                );
                CREATE INDEX IF NOT EXISTS ix_mapping_nodes_node
                    ON mapping_nodes(node_id, role, mapping_version);
                """
            )

    def put_version(
        self,
        *,
        question_id: str,
        revision_id: str,
        mapping_version: str,
        mappings: list[dict[str, Any]],
        status: str = "candidate",
        input_sha256: str = "",
        contract_version: str = "qcore-dt-knowledge-contract/v1",
        foundation_version: str = "V0.1-usable",
        model_id: str = "",
        model_version: str = "",
        prompt_version: str = "",
        source_run_id: str = "",
        reason: str = "",
    ) -> dict:
        if status not in WRITABLE_STATUSES:
            raise MappingValidationError(f"invalid status: {status}")
        self._validate_nodes(mappings, require_verified=False)
        now = _utc()
        with self._connect() as con:
            existing = con.execute(
                "select status from mapping_versions where question_id=? and revision_id=? and mapping_version=?",
                (question_id, revision_id, mapping_version),
            ).fetchone()
            if existing is not None:
                return self.get(question_id, revision_id, mapping_version, include_candidates=True) or {}
            con.execute(
                "insert into mapping_versions (question_id, revision_id, mapping_version, status, input_sha256, contract_version, foundation_version, model_id, model_version, prompt_version, source_run_id, reason, created_at, confirmation_method) values (?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
                (question_id, revision_id, mapping_version, status, input_sha256, contract_version, foundation_version, model_id, model_version, prompt_version, source_run_id, reason, now, None),
            )
            for item in mappings:
                con.execute(
                    "insert into mapping_nodes (question_id, revision_id, mapping_version, node_id, role, parent_primary_node_id, confidence, confidence_level, confidence_source, evidence_quote, evidence_anchor_json, reason, rule_ids_json, created_at) values (?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
                    (
                        question_id, revision_id, mapping_version, item["node_id"], item["role"],
                        item.get("parent_primary_node_id"), item.get("confidence"),
                        item.get("confidence_level"), item.get("confidence_source"),
                        item["evidence_quote"], json.dumps(item.get("evidence_anchor") or {}, ensure_ascii=False),
                        item.get("reason"), json.dumps(item.get("rule_ids") or [], ensure_ascii=False), now,
                    ),
                )
        return self.get(question_id, revision_id, mapping_version, include_candidates=True) or {}

    @staticmethod
    def _validate_nodes(mappings: list[dict[str, Any]], *, require_verified: bool = False) -> None:
        primaries = 0
        seen: set[tuple[str, str]] = set()
        for item in mappings:
            role = str(item.get("role") or "")
            if role not in ROLES:
                raise MappingValidationError(f"non-canonical role: {role!r}; contextual must be reviewed or excluded")
            node_id = str(item.get("node_id") or "")
            if not node_id:
                raise MappingValidationError("node_id required")
            if not str(item.get("evidence_quote") or "").strip():
                raise MappingValidationError(f"evidence_quote required for {node_id}")
            if require_verified and not bool((item.get("evidence_anchor") or {}).get("verified")):
                raise MappingValidationError(f"evidence_anchor.verified required for acceptance: {node_id}")
            if (node_id, role) in seen:
                raise MappingValidationError(f"duplicate node/role: {node_id}/{role}")
            seen.add((node_id, role))
            if role == "primary":
                primaries += 1
            if role == "secondary" and not item.get("parent_primary_node_id"):
                raise MappingValidationError(f"secondary {node_id} requires parent_primary_node_id")
        if mappings and primaries != 1:
            raise MappingValidationError(f"exactly one primary required, got {primaries}")
        if not mappings and primaries:
            raise MappingValidationError("unmapped result cannot contain primary")

    def review(
        self,
        *,
        question_id: str,
        revision_id: str,
        mapping_version: str,
        decision: str,
        reviewed_by: str,
        note: str = "",
    ) -> dict:
        if decision not in {"accept", "reject"}:
            raise MappingValidationError("decision must be accept or reject")
        if not str(reviewed_by or "").strip():
            raise MappingValidationError("reviewed_by is required")
        version = self.get(question_id, revision_id, mapping_version, include_candidates=True)
        if not version or not version.get("available"):
            raise MappingValidationError("mapping version not found")
        if version["status"] not in ACCEPTABLE_STATUSES:
            raise MappingValidationError(f"cannot review version in status {version['status']}")
        if decision == "accept":
            if version.get("status") == "no_match":
                raise MappingValidationError("no_match is not accepted as a mapping")
            if not version.get("nodes"):
                raise MappingValidationError("cannot accept a mapping version without nodes")
            self._validate_nodes(version["nodes"], require_verified=True)
            target = "accepted"
        else:
            target = "rejected"
        now = _utc()
        with self._connect() as con:
            con.execute(
                "update mapping_versions set status=?, confirmation_method=?, reviewed_at=?, reviewed_by=?, review_note=? where question_id=? and revision_id=? and mapping_version=?",
                (target, "human_review", now, reviewed_by, note, question_id, revision_id, mapping_version),
            )
        return self.get(question_id, revision_id, mapping_version, include_candidates=True) or {}

    def auto_confirm(
        self,
        *,
        question_id: str,
        revision_id: str,
        mapping_version: str,
        note: str = "",
    ) -> dict:
        """Rule-based confirmation: explicit, auditable, no human reviewer required."""
        version = self.get(question_id, revision_id, mapping_version, include_candidates=True)
        if not version or not version.get("available"):
            raise MappingValidationError("mapping version not found")
        if version["status"] not in ACCEPTABLE_STATUSES:
            raise MappingValidationError(f"cannot auto-confirm version in status {version['status']}")
        if not version.get("nodes"):
            raise MappingValidationError("cannot auto-confirm version without nodes")
        self._validate_nodes(version["nodes"], require_verified=True)
        now = _utc()
        with self._connect() as con:
            con.execute(
                "update mapping_versions set status='accepted', confirmation_method='rule_auto', reviewed_at=?, reviewed_by=NULL, review_note=? where question_id=? and revision_id=? and mapping_version=?",
                (now, note or "auto-confirmed by contract validation; not human review", question_id, revision_id, mapping_version),
            )
        return self.get(question_id, revision_id, mapping_version, include_candidates=True) or {}

    def get(
        self,
        question_id: str,
        revision_id: str | None = None,
        mapping_version: str | None = None,
        *,
        include_candidates: bool = False,
    ) -> dict:
        q, params = ["question_id=?"], [question_id]
        if revision_id:
            q.append("revision_id=?"); params.append(revision_id)
        if mapping_version:
            q.append("mapping_version=?"); params.append(mapping_version)
        if not include_candidates:
            q.append("status='accepted'")
        with self._connect() as con:
            versions = [dict(r) for r in con.execute(
                "select * from mapping_versions where " + " and ".join(q) + " order by created_at desc", params
            ).fetchall()]
            if not versions:
                return {"question_id": question_id, "revision_id": revision_id, "available": False, "versions": [], "nodes": []}
            chosen = versions[0]
            nodes = [dict(r) for r in con.execute(
                "select * from mapping_nodes where question_id=? and revision_id=? and mapping_version=? order by role, node_id",
                (chosen["question_id"], chosen["revision_id"], chosen["mapping_version"]),
            ).fetchall()]
        for n in nodes:
            n["evidence_anchor"] = json.loads(n.pop("evidence_anchor_json") or "{}")
            n["rule_ids"] = json.loads(n.pop("rule_ids_json") or "[]")
            n["node_id"] = n.pop("node_id")
        return {
            "question_id": question_id,
            "revision_id": chosen["revision_id"],
            "available": True,
            "mapping_version": chosen["mapping_version"],
            "status": chosen["status"],
            "versions": versions,
            "nodes": nodes,
            "reason": chosen.get("reason"),
            "reviewed_by": chosen.get("reviewed_by"),
            "reviewed_at": chosen.get("reviewed_at"),
            "review_note": chosen.get("review_note"),
            "confirmation_method": chosen.get("confirmation_method"),
        }

    @staticmethod
    def student_projection(result: dict) -> dict:
        """Return only what a learner/consumer needs; never review/candidate internals."""
        if not result.get("available"):
            return {"available": False}
        return {
            "available": True,
            "question_id": result.get("question_id"),
            "revision_id": result.get("revision_id"),
            "mapping_version": result.get("mapping_version"),
            "status": result.get("status"),
            "nodes": [
                {
                    "node_id": n.get("node_id"),
                    "role": n.get("role"),
                    "parent_primary_node_id": n.get("parent_primary_node_id"),
                    "confidence_level": n.get("confidence_level"),
                    "evidence_quote": n.get("evidence_quote"),
                }
                for n in result.get("nodes") or []
            ],
        }

    def accepted_question_ids_for_node(self, node_id: str) -> list[str]:
        with self._connect() as con:
            rows = con.execute(
                """
                select distinct n.question_id from mapping_nodes n
                join mapping_versions v on v.question_id=n.question_id and v.revision_id=n.revision_id and v.mapping_version=n.mapping_version
                where n.node_id=? and v.status='accepted' order by n.question_id
                """,
                (node_id,),
            ).fetchall()
        return [str(r[0]) for r in rows]

    def accepted_nodes_for_question(self, question_id: str, revision_id: str) -> list[dict]:
        result = self.get(question_id, revision_id, include_candidates=False)
        return list(result.get("nodes") or [])
