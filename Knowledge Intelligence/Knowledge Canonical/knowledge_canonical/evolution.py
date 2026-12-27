"""Append-only candidate evolution overlay for the Knowledge Foundation.

The V0.1-usable baseline stays immutable.  New materials and question
mapping candidates are recorded as an auditable event journal; the effective
view is baseline + active events.  This is deliberately *not* a second
knowledge graph and never silently upgrades a candidate to confirmed.

Main-stack integration (2026-12-27, AITUTORS-KNOWLEDGE-CANONICAL-EVOLUTION-
INTEGRATION-01): reused from the preserved OI-029 worktree with minimal
safety fixes: rejected/unresolved statuses are recorded (with history),
confirmation requires source evidence, mapping candidates require actor and
source, and duplicate-operation lookups only return active events.

Real accumulation hardening (2026-12-27, AITUTORS-KNOWLEDGE-CANONICAL-
SOLIDIFICATION-AND-REAL-KNOWLEDGE-ACCUMULATION-01):
  * explicit evolution data directory is required (no implicit data directory
    inside the tracked source module); the journal is guarded against being
    created inside the Knowledge Canonical source directory;
  * write operations (validate + append) are serialized per evolution root
    (process-level lock + journal file lock), so two writers cannot validate
    against the same stale state and silently apply conflicting changes;
  * journal reads fail closed on an incomplete/corrupted trailing record or
    an inconsistent sequence; events are written with flush + fsync;
  * a source resolver can be attached; when present, confirmation requires
    structured, resolvable source evidence (a model description is not
    evidence) and the resolved summary is retained with the decision;
  * relation lifecycle: ``set_relation_status`` confirms/rejects a candidate
    relation through an explicit actor + evidence decision; a relation to an
    unconfirmed evolution candidate node cannot be confirmed; relation
    read-back via ``get_relation``/``list_relations``; rollback remains
    append-only.
"""
from __future__ import annotations

import hashlib
import json
import os
import threading
import time
from collections import Counter
from contextlib import contextmanager
from pathlib import Path
from typing import Any

from .query import ALLOWED_CANONICAL_TYPES, ALLOWED_STATUS, CanonicalStore

EVOLUTION_ROOT_ENV = "AITUTORS_KNOWLEDGE_EVOLUTION_DIR"
ALLOWED_RELATION_STATUSES = {"candidate", "confirmed", "rejected"}

_ROOT_LOCKS: dict[str, threading.Lock] = {}
_ROOT_LOCKS_GUARD = threading.Lock()


def _root_lock_for(root: Path) -> threading.Lock:
    key = str(root.resolve())
    with _ROOT_LOCKS_GUARD:
        lock = _ROOT_LOCKS.get(key)
        if lock is None:
            lock = threading.Lock()
            _ROOT_LOCKS[key] = lock
        return lock


def _lock_file(handle, timeout: float = 15.0) -> None:
    deadline = time.monotonic() + timeout
    while True:
        try:
            handle.seek(0)
            if os.name == "nt":
                import msvcrt

                msvcrt.locking(handle.fileno(), msvcrt.LK_NBLCK, 1)
            else:
                import fcntl

                fcntl.flock(handle.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
            return
        except OSError as exc:
            if time.monotonic() >= deadline:
                raise KnowledgeEvolutionError(
                    "evolution journal lock timeout (another writer holds the journal lock)"
                ) from exc
            time.sleep(0.02)


def _unlock_file(handle) -> None:
    try:
        handle.seek(0)
        if os.name == "nt":
            import msvcrt

            msvcrt.locking(handle.fileno(), msvcrt.LK_UNLCK, 1)
        else:
            import fcntl

            fcntl.flock(handle.fileno(), fcntl.LOCK_UN)
    except OSError:
        pass


class KnowledgeEvolutionError(RuntimeError):
    pass


def _stable_hash(*parts: Any) -> str:
    raw = "\x1f".join(
        json.dumps(part, sort_keys=True, ensure_ascii=False)
        if isinstance(part, (dict, list, tuple))
        else str(part or "")
        for part in parts
    )
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()


def _has_material_identifier(value: Any) -> bool:
    if not isinstance(value, dict):
        return False
    for key in ("material_id", "source_id", "source_document_id"):
        item = value.get(key)
        if isinstance(item, (str, int)) and str(item).strip():
            return True
    return False


def _has_source_evidence(evidence: Any) -> bool:
    """Legacy structural check (no resolver attached).

    Model-generated prose is not source evidence: a plain string never counts;
    the evidence must carry a material/document identity or explicit source
    record/reference.  When a source resolver is attached, confirmation uses
    the stricter resolvable-reference check instead.
    """
    if not isinstance(evidence, dict) or not evidence:
        return False
    source = evidence.get("source")
    if isinstance(source, dict) and _has_material_identifier(source):
        return True
    sources = evidence.get("sources")
    if isinstance(sources, list) and any(_has_material_identifier(item) for item in sources):
        return True
    if _has_material_identifier(evidence):
        return True
    for key in ("source_refs", "source_ref", "source_record", "evidence_refs"):
        value = evidence.get(key)
        if isinstance(value, (list, tuple, dict, str)) and len(value) > 0:
            return True
    return False


def _extract_source_references(evidence: Any) -> list[dict]:
    if not isinstance(evidence, dict):
        return []
    refs: list[dict] = []
    source = evidence.get("source")
    if isinstance(source, dict):
        refs.append(source)
    elif isinstance(source, list):
        refs.extend(item for item in source if isinstance(item, dict))
    sources = evidence.get("sources")
    if isinstance(sources, list):
        refs.extend(item for item in sources if isinstance(item, dict))
    unique: list[dict] = []
    for ref in refs:
        if ref not in unique:
            unique.append(ref)
    return unique


class KnowledgeEvolutionStore:
    def __init__(
        self,
        canonical: CanonicalStore | None = None,
        root: Path | str | None = None,
        source_resolver: Any = None,
    ) -> None:
        self.canonical = canonical or CanonicalStore()
        if root is None:
            root = (os.environ.get(EVOLUTION_ROOT_ENV) or "").strip()
            if not root:
                raise KnowledgeEvolutionError(
                    "evolution root is not configured: pass root=... or set "
                    f"{EVOLUTION_ROOT_ENV} (the implicit directory inside the source "
                    "module was removed)"
                )
        self.root = Path(root)
        package_dir = Path(__file__).resolve().parents[1].resolve()  # Knowledge Canonical/
        legacy_default = (self.canonical.root / "evolution").resolve()
        resolved_root = self.root.resolve()
        if (
            resolved_root == package_dir
            or resolved_root == legacy_default
            or legacy_default in resolved_root.parents
        ):
            raise KnowledgeEvolutionError(
                "evolution root must not be the Knowledge Canonical source "
                "directory or its implicit evolution directory; configure a "
                "dedicated data directory"
            )
        self.source_resolver = source_resolver
        self._root_lock = _root_lock_for(self.root)
        self.events_path = self.root / "events.jsonl"
        self.events = self._load_events()

    # ---- journal ------------------------------------------------------
    def _load_events(self) -> list[dict]:
        if not self.events_path.is_file():
            return []
        raw = self.events_path.read_text(encoding="utf-8")
        if not raw:
            return []
        if not raw.endswith("\n"):
            raise KnowledgeEvolutionError(
                "incomplete or corrupted trailing record in evolution journal "
                "(missing newline terminator); fail closed"
            )
        events: list[dict] = []
        for number, line in enumerate(raw.splitlines(), start=1):
            if not line.strip():
                raise KnowledgeEvolutionError(
                    f"corrupted evolution journal: empty record at line {number}"
                )
            try:
                event = json.loads(line)
            except json.JSONDecodeError as exc:
                raise KnowledgeEvolutionError(
                    f"corrupted evolution journal: invalid JSON at line {number}"
                ) from exc
            if not isinstance(event, dict) or not event.get("event_id") or not event.get("op"):
                raise KnowledgeEvolutionError(
                    f"corrupted evolution journal: malformed record at line {number}"
                )
            if event.get("seq") != number:
                raise KnowledgeEvolutionError(
                    f"corrupted evolution journal: unexpected sequence {event.get('seq')} "
                    f"at line {number}"
                )
            events.append(event)
        return events

    @contextmanager
    def _serialized(self):
        """Serialize validate+append for this evolution root.

        A process-level lock (shared by all store instances for the same root)
        plus an OS file lock protect the whole read-validate-append cycle; the
        journal is reloaded under the lock so a writer never validates against
        a stale state.
        """
        with self._root_lock:
            self.root.mkdir(parents=True, exist_ok=True)
            lock_path = self.root / "events.lock"
            lock_path.touch(exist_ok=True)
            handle = lock_path.open("r+b")
            try:
                handle.seek(0, os.SEEK_END)
                if handle.tell() == 0:
                    handle.write(b"\0")
                    handle.flush()
                _lock_file(handle)
                try:
                    self._refresh()
                    yield
                finally:
                    _unlock_file(handle)
            finally:
                handle.close()

    def _refresh(self) -> None:
        self.events = self._load_events()

    def _append_locked(self, event: dict) -> dict:
        """Append one event. The caller holds the serialization lock."""
        event["seq"] = len(self.events) + 1
        event["event_id"] = "kev-" + _stable_hash(
            event["seq"], event["op"], json.dumps(event, sort_keys=True, ensure_ascii=False)
        )[:20]
        line = json.dumps(event, ensure_ascii=False, sort_keys=True) + "\n"
        self.root.mkdir(parents=True, exist_ok=True)
        with self.events_path.open("a", encoding="utf-8", newline="\n") as handle:
            handle.write(line)
            handle.flush()
            os.fsync(handle.fileno())
        self.events.append(event)
        return event

    def _active(self) -> tuple[list[dict], set[str]]:
        # rollback() refuses to target another rollback event, so one layer is
        # sufficient and the original target event remains in the journal.
        rolled = {
            str(event.get("target_event_id"))
            for event in self.events
            if event.get("op") == "rollback"
        }
        active = [
            event
            for event in self.events
            if event.get("op") != "rollback"
            and event.get("event_id") not in rolled
        ]
        return active, rolled

    def _state(self) -> dict[str, Any]:
        self._refresh()
        active, rolled = self._active()
        nodes: dict[str, dict] = {}
        contents: dict[str, list[dict]] = {}
        relations: dict[str, dict] = {}
        relation_status: dict[str, str] = {}
        status: dict[str, str] = {}
        merged: dict[str, str] = {}
        mappings: dict[str, list[dict]] = {}
        for event in active:
            op = event["op"]
            if op == "node_created":
                node = dict(event["node"])
                node.setdefault("status", "candidate")
                node["event_id"] = event["event_id"]
                nodes[node["node_id"]] = node
                status[node["node_id"]] = node["status"]
            elif op == "content_added":
                contents.setdefault(event["node_id"], []).append(event["content"])
            elif op == "relation_added":
                relation = dict(event["relation"])
                relation["event_id"] = event["event_id"]
                relations[relation["relation_id"]] = relation
            elif op == "relation_status_changed":
                relation_status[event["relation_id"]] = event["status"]
            elif op == "node_status_changed":
                status[event["node_id"]] = event["status"]
            elif op == "node_merged":
                merged[event["loser_node_id"]] = event["winner_node_id"]
            elif op == "node_split":
                for child in event["children"]:
                    node = dict(child)
                    node.setdefault("status", "candidate")
                    node["parent_node_id"] = event["parent_node_id"]
                    node["event_id"] = event["event_id"]
                    nodes[node["node_id"]] = node
                    status[node["node_id"]] = node["status"]
            elif op == "question_mapping_candidate":
                key = f"{event['question_id']}:{event['revision_id']}"
                mappings.setdefault(key, []).append(event)
        for relation_id, relation in relations.items():
            relation["status"] = relation_status.get(
                relation_id, relation.get("status") or "candidate"
            )
        return {
            "nodes": nodes,
            "contents": contents,
            "relations": relations,
            "relation_status": relation_status,
            "status": status,
            "merged": merged,
            "mappings": mappings,
            "rolled_back": sorted(rolled),
            "active_event_ids": [e["event_id"] for e in active],
        }

    def _active_event(self, state: dict, predicate) -> dict | None:
        active_ids = set(state["active_event_ids"])
        for event in self.events:
            if event.get("event_id") in active_ids and predicate(event):
                return event
        return None

    def _validate_confirmation_evidence(self, evidence: dict) -> list[dict]:
        if self.source_resolver is None:
            if not _has_source_evidence(evidence):
                raise KnowledgeEvolutionError("confirmation requires source evidence")
            return []
        refs = _extract_source_references(evidence)
        if not refs:
            raise KnowledgeEvolutionError(
                "confirmation requires a structured source reference (source_type, "
                "material identity, locator and fingerprint)"
            )
        resolved: list[dict] = []
        for ref in refs:
            try:
                resolved.append(self.source_resolver.resolve(ref))
            except Exception as exc:
                raise KnowledgeEvolutionError(
                    f"confirmation source evidence is not resolvable: {exc}"
                ) from exc
        return resolved

    # ---- write operations --------------------------------------------
    def _require_node(self, state: dict, node_id: str) -> dict:
        if node_id in state["nodes"]:
            return state["nodes"][node_id]
        baseline = self.canonical.nodes.get(node_id)
        if baseline is not None:
            return baseline
        raise KnowledgeEvolutionError(f"unknown knowledge node: {node_id}")

    def create_node_candidate(
        self,
        *,
        canonical_name: str,
        subject: str,
        local_key: str,
        source: dict,
        actor: str,
        description: str = "",
        scope: str = "",
        aliases: list[str] | None = None,
    ) -> dict:
        if not canonical_name.strip() or not subject.strip() or not local_key.strip():
            raise KnowledgeEvolutionError("canonical_name, subject and local_key are required")
        if not source or not actor:
            raise KnowledgeEvolutionError("source and actor are required")
        if not (source.get("material_id") or source.get("source_id")):
            raise KnowledgeEvolutionError("source requires material_id or source_id")
        node_id = "kfch2:evo:" + _stable_hash(subject, source.get("material_id") or source.get("source_id") or "", local_key)[:20]
        with self._serialized():
            state = self._state()
            if node_id in state["nodes"] or node_id in self.canonical.nodes:
                raise KnowledgeEvolutionError(f"candidate node already exists: {node_id}")
            node = {
                "node_id": node_id,
                "canonical_name": canonical_name.strip(),
                "aliases": list(aliases or []),
                "subject": subject.strip(),
                "status": "candidate",
                "origin": "evolution_overlay",
                "description": description,
                "scope": scope,
                "source": source,
                "created_by": actor,
                "created_at": time.time(),
            }
            return self._append_locked({
                "op": "node_created",
                "actor": actor,
                "source": source,
                "node": node,
            })

    def add_content(
        self,
        node_id: str,
        *,
        body: str,
        source: dict,
        actor: str,
        consumer_tier: str = "explanation",
        evidence_level: str = "semantic_consolidation",
        content_key: str = "",
    ) -> dict:
        if not body.strip():
            raise KnowledgeEvolutionError("content body is required")
        if consumer_tier not in {"fact", "explanation"}:
            raise KnowledgeEvolutionError("invalid consumer_tier")
        if not source or not actor:
            raise KnowledgeEvolutionError("source and actor are required")
        with self._serialized():
            state = self._state()
            self._require_node(state, node_id)
            content_id = "kec-" + _stable_hash(node_id, source, content_key or body)[:20]
            if any(c.get("content_id") == content_id for c in state["contents"].get(node_id, [])):
                existing = self._active_event(
                    state,
                    lambda e: e.get("op") == "content_added"
                    and e.get("content", {}).get("content_id") == content_id,
                )
                if existing is not None:
                    return existing
            content = {
                "content_id": content_id,
                "body": body,
                "consumer_tier": consumer_tier,
                "evidence_level": evidence_level,
                "source": source,
                "created_by": actor,
                "created_at": time.time(),
            }
            return self._append_locked({
                "op": "content_added",
                "actor": actor,
                "node_id": node_id,
                "source": source,
                "content": content,
            })

    def add_relation(
        self,
        *,
        source_node_id: str,
        target_node_id: str,
        relation_type: str,
        actor: str,
        source: dict,
        evidence_level: str,
        direction: str = "out",
    ) -> dict:
        if relation_type not in ALLOWED_CANONICAL_TYPES:
            raise KnowledgeEvolutionError(f"invalid canonical relation type: {relation_type}")
        if evidence_level not in {"source_evidence", "semantic_derived"}:
            raise KnowledgeEvolutionError("invalid relation evidence_level")
        if relation_type == "prerequisite" and evidence_level != "source_evidence":
            raise KnowledgeEvolutionError("prerequisite must be source_evidence")
        if not actor or not source:
            raise KnowledgeEvolutionError("actor and source are required")
        with self._serialized():
            state = self._state()
            self._require_node(state, source_node_id)
            self._require_node(state, target_node_id)
            if source_node_id in state["merged"] or target_node_id in state["merged"]:
                raise KnowledgeEvolutionError("cannot add a relation to a merged node")
            relation_id = "ker-" + _stable_hash(
                source_node_id, target_node_id, relation_type, evidence_level, source
            )[:20]
            if relation_id in state["relations"]:
                existing = self._active_event(
                    state,
                    lambda e: e.get("op") == "relation_added"
                    and e.get("relation", {}).get("relation_id") == relation_id,
                )
                if existing is not None:
                    return existing
            relation = {
                "relation_id": relation_id,
                "canonical_source_node_id": source_node_id,
                "canonical_target_node_id": target_node_id,
                "canonical_relation_type": relation_type,
                "evidence_level": evidence_level,
                "direction": direction,
                "status": "candidate",
                "source": source,
                "created_by": actor,
                "created_at": time.time(),
            }
            return self._append_locked({
                "op": "relation_added",
                "actor": actor,
                "source": source,
                "relation": relation,
            })

    def set_status(
        self,
        node_id: str,
        status: str,
        *,
        actor: str,
        evidence: dict,
    ) -> dict:
        if status not in ALLOWED_STATUS:
            raise KnowledgeEvolutionError(f"invalid status: {status}")
        if not actor or not evidence:
            raise KnowledgeEvolutionError("status change requires actor and evidence")
        with self._serialized():
            state = self._state()
            node = self._require_node(state, node_id)
            current = state["status"].get(node_id) or node.get("status") or "candidate"
            if current == status:
                raise KnowledgeEvolutionError(f"status already {status}")
            if status == "confirmed" and current == "unresolved":
                raise KnowledgeEvolutionError("unresolved node must be resolved before confirmation")
            if status == "confirmed" and current == "rejected":
                raise KnowledgeEvolutionError("rejected node cannot be confirmed; record a new candidate")
            resolved: list[dict] = []
            if status == "confirmed":
                resolved = self._validate_confirmation_evidence(evidence)
            record_evidence = dict(evidence)
            if resolved:
                record_evidence["source_validation"] = resolved
            return self._append_locked({
                "op": "node_status_changed",
                "actor": actor,
                "node_id": node_id,
                "from_status": current,
                "status": status,
                "evidence": record_evidence,
            })

    def set_relation_status(
        self,
        relation_id: str,
        status: str,
        *,
        actor: str,
        evidence: dict,
    ) -> dict:
        if status not in ALLOWED_RELATION_STATUSES:
            raise KnowledgeEvolutionError(f"invalid relation status: {status}")
        if not actor or not evidence:
            raise KnowledgeEvolutionError("relation status change requires actor and evidence")
        with self._serialized():
            state = self._state()
            relation = state["relations"].get(relation_id)
            if relation is None:
                raise KnowledgeEvolutionError(f"unknown knowledge relation: {relation_id}")
            current = (
                state["relation_status"].get(relation_id)
                or relation.get("status")
                or "candidate"
            )
            if current == status:
                raise KnowledgeEvolutionError(f"relation status already {status}")
            resolved: list[dict] = []
            if status == "confirmed":
                if current != "candidate":
                    raise KnowledgeEvolutionError(
                        f"relation in status {current} cannot be confirmed"
                    )
                for endpoint in (
                    relation["canonical_source_node_id"],
                    relation["canonical_target_node_id"],
                ):
                    if endpoint in state["merged"]:
                        raise KnowledgeEvolutionError(
                            "relation endpoint is merged; review the merged node first"
                        )
                    if endpoint in state["nodes"]:
                        endpoint_status = (
                            state["status"].get(endpoint)
                            or state["nodes"][endpoint].get("status")
                            or "candidate"
                        )
                        if endpoint_status != "confirmed":
                            raise KnowledgeEvolutionError(
                                f"relation endpoint is not confirmed: {endpoint}"
                            )
                resolved = self._validate_confirmation_evidence(evidence)
            elif status == "rejected":
                if current != "candidate":
                    raise KnowledgeEvolutionError(
                        f"relation in status {current} cannot be rejected"
                    )
            record_evidence = dict(evidence)
            if resolved:
                record_evidence["source_validation"] = resolved
            return self._append_locked({
                "op": "relation_status_changed",
                "actor": actor,
                "relation_id": relation_id,
                "from_status": current,
                "status": status,
                "evidence": record_evidence,
                "source_node_id": relation["canonical_source_node_id"],
                "target_node_id": relation["canonical_target_node_id"],
            })

    def merge_nodes(
        self,
        *,
        winner_node_id: str,
        loser_node_id: str,
        actor: str,
        evidence: dict,
    ) -> dict:
        if winner_node_id == loser_node_id:
            raise KnowledgeEvolutionError("cannot merge a node into itself")
        if not actor or not evidence:
            raise KnowledgeEvolutionError("merge requires actor and evidence")
        with self._serialized():
            state = self._state()
            self._require_node(state, winner_node_id)
            self._require_node(state, loser_node_id)
            if winner_node_id in state["merged"] or loser_node_id in state["merged"]:
                raise KnowledgeEvolutionError("cannot merge an already-merged node")
            return self._append_locked({
                "op": "node_merged",
                "actor": actor,
                "winner_node_id": winner_node_id,
                "loser_node_id": loser_node_id,
                "evidence": evidence,
            })

    def split_node(
        self,
        *,
        parent_node_id: str,
        children: list[dict],
        actor: str,
        evidence: dict,
    ) -> dict:
        if not children:
            raise KnowledgeEvolutionError("split requires at least one child")
        if not actor or not evidence:
            raise KnowledgeEvolutionError("split requires actor and evidence")
        with self._serialized():
            state = self._state()
            self._require_node(state, parent_node_id)
            if parent_node_id in state["merged"]:
                raise KnowledgeEvolutionError("cannot split a merged node")
            seen_local_keys: set[str] = set()
            normalized = []
            for child in children:
                name = str(child.get("canonical_name") or "").strip()
                local_key = str(child.get("local_key") or "").strip()
                if not name or not local_key:
                    raise KnowledgeEvolutionError("child requires canonical_name and local_key")
                if local_key in seen_local_keys:
                    raise KnowledgeEvolutionError(f"duplicate split local_key: {local_key}")
                seen_local_keys.add(local_key)
                node_id = "kfch2:evo:" + _stable_hash(
                    parent_node_id, "split", local_key
                )[:20]
                if node_id in state["nodes"] or node_id in self.canonical.nodes:
                    raise KnowledgeEvolutionError(f"child node already exists: {node_id}")
                normalized.append({
                    "node_id": node_id,
                    "canonical_name": name,
                    "aliases": list(child.get("aliases") or []),
                    "subject": child.get("subject") or self._subject_for(state, parent_node_id),
                    "status": "candidate",
                    "origin": "evolution_split",
                    "description": child.get("description", ""),
                    "scope": child.get("scope", ""),
                    "source": child.get("source") or evidence,
                    "created_by": actor,
                    "created_at": time.time(),
                })
            return self._append_locked({
                "op": "node_split",
                "actor": actor,
                "parent_node_id": parent_node_id,
                "children": normalized,
                "evidence": evidence,
            })

    def add_question_mapping_candidate(
        self,
        *,
        question_id: str,
        revision_id: str,
        node_ids: list[str],
        actor: str,
        source: dict,
    ) -> dict:
        if not question_id or not revision_id or not node_ids:
            raise KnowledgeEvolutionError("question/revision/node mapping is required")
        if not actor or not source:
            raise KnowledgeEvolutionError("mapping candidate requires actor and source")
        with self._serialized():
            state = self._state()
            for node_id in node_ids:
                self._require_node(state, node_id)
            payload = {
                "question_id": question_id,
                "revision_id": revision_id,
                "node_ids": sorted(set(str(n) for n in node_ids)),
                "status": "candidate",
                "source": source,
                "actor": actor,
            }
            # A Revision update must not inherit an older mapping silently.
            existing = state["mappings"].get(f"{question_id}:{revision_id}", [])
            signature = _stable_hash(payload["node_ids"], source)
            if any(_stable_hash(e.get("node_ids"), e.get("source")) == signature for e in existing):
                return next(
                    e for e in existing if _stable_hash(e.get("node_ids"), e.get("source")) == signature
                )
            return self._append_locked({"op": "question_mapping_candidate", **payload, "created_at": time.time()})

    def rollback(
        self,
        target_event_id: str,
        *,
        actor: str,
        reason: str,
    ) -> dict:
        with self._serialized():
            target = next((e for e in self.events if e["event_id"] == target_event_id), None)
            if target is None or target.get("op") == "rollback":
                raise KnowledgeEvolutionError("rollback target not found or not allowed")
            if any(
                e.get("op") == "rollback"
                and e.get("target_event_id") == target_event_id
                and e.get("event_id") not in {x.get("target_event_id") for x in self.events if x.get("op") == "rollback"}
                for e in self.events
            ):
                raise KnowledgeEvolutionError("target is already rolled back")
            # Keep dependency semantics simple and safe: a node_created event can
            # only be rolled back while no later active event references its node.
            affected: set[str] = set()
            if target.get("op") == "node_created":
                affected.add(target["node"]["node_id"])
            elif target.get("op") == "node_split":
                affected.add(target["parent_node_id"])
                affected.update(child["node_id"] for child in target.get("children") or [])
            elif target.get("op") == "node_merged":
                affected.update({target["winner_node_id"], target["loser_node_id"]})
            elif (
                target.get("op") == "node_status_changed"
                and target.get("status") == "confirmed"
            ):
                # Undoing a confirmation must not leave confirmed dependents behind.
                affected.add(target["node_id"])
            if target.get("op") == "relation_added":
                relation_id = target["relation"]["relation_id"]
                rolled_targets = {
                    str(e.get("target_event_id"))
                    for e in self.events
                    if e.get("op") == "rollback"
                }
                dependent = [
                    e for e in self.events
                    if e["seq"] > target["seq"]
                    and e.get("op") != "rollback"
                    and e.get("event_id") not in rolled_targets
                    and e.get("relation_id") == relation_id
                ]
                if dependent:
                    raise KnowledgeEvolutionError("target has active dependent events")
            if affected:
                rolled_targets = {
                    str(e.get("target_event_id"))
                    for e in self.events
                    if e.get("op") == "rollback"
                }
                dependent = [
                    e for e in self.events
                    if e["seq"] > target["seq"]
                    and e.get("op") != "rollback"
                    and e.get("event_id") not in rolled_targets
                    and affected.intersection({
                        *([e.get("node_id")] if e.get("node_id") else []),
                        *([e.get("winner_node_id")] if e.get("winner_node_id") else []),
                        *([e.get("loser_node_id")] if e.get("loser_node_id") else []),
                        *([e.get("parent_node_id")] if e.get("parent_node_id") else []),
                        *([e.get("source_node_id")] if e.get("source_node_id") else []),
                        *([e.get("target_node_id")] if e.get("target_node_id") else []),
                        *[
                            val
                            for val in (
                                (e.get("relation") or {}).get("canonical_source_node_id"),
                                (e.get("relation") or {}).get("canonical_target_node_id"),
                            )
                            if val
                        ],
                        *[str(n) for n in (e.get("node_ids") or [])],
                        *[
                            str(child.get("node_id"))
                            for child in (e.get("children") or [])
                            if child.get("node_id")
                        ],
                    })
                ]
                if dependent:
                    raise KnowledgeEvolutionError("target has active dependent events")
            return self._append_locked({
                "op": "rollback",
                "actor": actor,
                "target_event_id": target_event_id,
                "reason": reason,
            })

    # ---- read view ----------------------------------------------------
    def _subject_for(self, state: dict, node_id: str) -> str:
        node = state["nodes"].get(node_id) or self.canonical.nodes.get(node_id) or {}
        return str(node.get("subject") or "")

    def get_node(self, node_id: str) -> dict | None:
        state = self._state()
        requested_node_id = node_id
        if node_id in state["merged"]:
            seen: set[str] = set()
            while node_id in state["merged"] and node_id not in seen:
                seen.add(node_id)
                node_id = state["merged"][node_id]
            return {
                "node_id": requested_node_id,
                "merged_into": node_id,
                "status": state["status"].get(requested_node_id),
                "identity_preserved": True,
                "source": "evolution_overlay",
            }
        if node_id in state["nodes"]:
            node = dict(state["nodes"][node_id])
            node["status"] = state["status"].get(node_id, node.get("status"))
            node["contents"] = state["contents"].get(node_id, [])
            return node
        node = self.canonical.get_node(node_id)
        if node is None:
            return None
        if node_id in state["status"]:
            node["baseline_status"] = node.get("status")
            node["status"] = state["status"][node_id]
        if state["contents"].get(node_id):
            node["overlay_contents"] = state["contents"][node_id]
        return node

    def get_relation(self, relation_id: str) -> dict | None:
        relation = self._state()["relations"].get(relation_id)
        return dict(relation) if relation is not None else None

    def list_relations(
        self,
        *,
        node_id: str | None = None,
        status: str | None = None,
    ) -> list[dict]:
        state = self._state()
        items = sorted(state["relations"].values(), key=lambda r: r["relation_id"])
        if node_id:
            items = [
                r for r in items
                if node_id in (r["canonical_source_node_id"], r["canonical_target_node_id"])
            ]
        if status:
            items = [r for r in items if (r.get("status") or "candidate") == status]
        return [dict(r) for r in items]

    def stats(self) -> dict:
        state = self._state()
        status = Counter()
        for node_id, node in self.canonical.nodes.items():
            status[state["status"].get(node_id) or node.get("status") or "candidate"] += 1
        for node_id, node in state["nodes"].items():
            status[state["status"].get(node_id, node.get("status"))] += 1
        relation_status = Counter()
        for relation in state["relations"].values():
            relation_status[relation.get("status") or "candidate"] += 1
        baseline_path = Path(self.canonical._baseline) / "manifest.json"
        actual = hashlib.sha256(baseline_path.read_bytes()).hexdigest() if baseline_path.is_file() else ""
        return {
            "baseline_nodes": len(self.canonical.nodes),
            "evolution_nodes": len(state["nodes"]),
            "nodes_by_status": dict(status),
            "relations": len(state["relations"]),
            "relations_by_status": dict(relation_status),
            "active_events": len(state["active_event_ids"]),
            "rolled_back_events": len(state["rolled_back"]),
            "events": len(self.events),
            "evolution_id": self.version(),
            "baseline_manifest_sha256_recorded": self.canonical.manifest["baseline"]["manifest_sha256"],
            "baseline_manifest_sha256_actual": actual,
            "baseline_manifest_unchanged": bool(actual) and actual == self.canonical.manifest["baseline"]["manifest_sha256"],
        }

    def version(self) -> str:
        self._refresh()
        raw = "\n".join(json.dumps(e, sort_keys=True, ensure_ascii=False) for e in self.events)
        return "kevo-" + hashlib.sha256(raw.encode("utf-8")).hexdigest()[:16]

    def list_events(self, *, after_seq: int = 0) -> list[dict]:
        self._refresh()
        return [event for event in self.events if event["seq"] > after_seq]

    def contents(self, node_id: str, *, tier: str | None = None) -> list[dict]:
        state = self._state()
        items = list(state["contents"].get(node_id, []))
        if tier:
            items = [item for item in items if item.get("consumer_tier") == tier]
        return items

    def question_mapping_candidates(self, question_id: str, revision_id: str) -> list[dict]:
        return list(self._state()["mappings"].get(f"{question_id}:{revision_id}", []))
