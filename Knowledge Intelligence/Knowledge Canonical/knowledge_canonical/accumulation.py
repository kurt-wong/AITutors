"""Trusted internal boundary for real-material knowledge accumulation.

Candidate creation (proposals derived from teaching materials) and formal
confirmation/rejection are separated by explicit authority scopes held by an
application-controlled service context. The actor recorded for a confirmation
comes from the trusted context configured when the service is constructed —
never from a model output or an arbitrary request field. Ingestion/model
callers receive a propose-only context and cannot confirm or reject.

This is a narrowly scoped internal boundary, not an IAM platform: it is not
exposed through the read-only HTTP API and callers must restrict who can
construct a confirming service. The read-only ``api.py`` remains read-only.
"""
from __future__ import annotations

import re
from typing import Any

from .evolution import KnowledgeEvolutionError, KnowledgeEvolutionStore
from .sources import MaterialSourceError

SCOPE_PROPOSE = "propose"
SCOPE_CONFIRM = "confirm"
SCOPE_REJECT = "reject"


class AccumulationAuthorizationError(PermissionError):
    pass


def _compact_name(value: str) -> str:
    text = (value or "").strip().lower()
    text = re.sub(r"[\s\u3000]+", "", text)
    text = re.sub(r"[，。；：、（）()【】\[\]“”\"'·,.;:!?！？]", "", text)
    return text


class KnowledgeAccumulationService:
    """Trusted-context service combining material provenance and evolution."""

    def __init__(
        self,
        store: KnowledgeEvolutionStore,
        source: Any,
        *,
        actor_id: str,
        scopes: Any,
    ) -> None:
        if not actor_id or not str(actor_id).strip():
            raise AccumulationAuthorizationError("trusted actor_id is required")
        self._store = store
        self._source = source
        self._actor_id = str(actor_id).strip()
        self._scopes = frozenset(str(scope) for scope in (scopes or ()))

    @property
    def actor_id(self) -> str:
        return self._actor_id

    @property
    def scopes(self) -> frozenset[str]:
        return self._scopes

    def _require(self, scope: str) -> None:
        if scope not in self._scopes:
            raise AccumulationAuthorizationError(
                f"trusted context lacks scope: {scope}"
            )

    def _source_reference(self, unit_id: str, run_id: str | None = None) -> dict:
        try:
            reference = self._source.reference(unit_id, run_id=run_id)
            self._source.resolve(reference)
            return reference
        except MaterialSourceError as exc:
            raise KnowledgeEvolutionError(
                f"invalid teaching-material source reference: {exc}"
            ) from exc

    # ---- proposals (candidate creation; untrusted/AI-callable) ---------
    def propose_node_from_unit(
        self,
        unit_id: str,
        *,
        canonical_name: str,
        subject: str,
        local_key: str,
        description: str = "",
        scope: str = "",
        aliases: list[str] | None = None,
        run_id: str | None = None,
    ) -> dict:
        self._require(SCOPE_PROPOSE)
        reference = self._source_reference(unit_id, run_id)
        overlaps = self.find_overlaps(canonical_name, subject, aliases)
        event = self._store.create_node_candidate(
            canonical_name=canonical_name,
            subject=subject,
            local_key=local_key,
            source=reference,
            actor=self._actor_id,
            description=description,
            scope=scope,
            aliases=list(aliases or []),
        )
        return {
            "event": event,
            "node_id": event["node"]["node_id"],
            "source": reference,
            "overlaps": overlaps,
        }

    def propose_content_from_unit(
        self,
        node_id: str,
        unit_id: str,
        *,
        body: str,
        content_key: str = "",
        consumer_tier: str = "explanation",
        evidence_level: str = "source_evidence",
        run_id: str | None = None,
    ) -> dict:
        self._require(SCOPE_PROPOSE)
        reference = self._source_reference(unit_id, run_id)
        event = self._store.add_content(
            node_id,
            body=body,
            source=reference,
            actor=self._actor_id,
            consumer_tier=consumer_tier,
            evidence_level=evidence_level,
            content_key=content_key,
        )
        return {
            "event": event,
            "content_id": event["content"]["content_id"],
            "source": reference,
        }

    def propose_relation_from_unit(
        self,
        *,
        source_node_id: str,
        target_node_id: str,
        relation_type: str,
        unit_id: str,
        evidence_level: str = "source_evidence",
        direction: str = "out",
        run_id: str | None = None,
    ) -> dict:
        self._require(SCOPE_PROPOSE)
        reference = self._source_reference(unit_id, run_id)
        event = self._store.add_relation(
            source_node_id=source_node_id,
            target_node_id=target_node_id,
            relation_type=relation_type,
            actor=self._actor_id,
            source=reference,
            evidence_level=evidence_level,
            direction=direction,
        )
        return {
            "event": event,
            "relation_id": event["relation"]["relation_id"],
            "source": reference,
        }

    # ---- trusted decisions (actor comes from this context) -------------
    def _decision_evidence(
        self,
        *,
        decision: str,
        unit_id: str | None = None,
        source_reference: dict | None = None,
        note: str = "",
        run_id: str | None = None,
        extra: dict | None = None,
    ) -> dict:
        refs: list[dict] = []
        if source_reference is not None:
            refs.append(source_reference)
        if unit_id is not None:
            refs.append(self._source_reference(unit_id, run_id))
        evidence: dict[str, Any] = {
            "decision": decision,
            "actor_context": {
                "actor_id": self._actor_id,
                "scopes": sorted(self._scopes),
            },
        }
        if note:
            evidence["note"] = note
        if refs:
            evidence["sources"] = refs
            evidence["source"] = refs[0]
        if extra:
            evidence.update(extra)
        return evidence

    def confirm_node(
        self,
        node_id: str,
        *,
        unit_id: str | None = None,
        source_reference: dict | None = None,
        note: str = "",
        run_id: str | None = None,
    ) -> dict:
        self._require(SCOPE_CONFIRM)
        evidence = self._decision_evidence(
            decision="confirmed",
            unit_id=unit_id,
            source_reference=source_reference,
            note=note,
            run_id=run_id,
        )
        return self._store.set_status(
            node_id, "confirmed", actor=self._actor_id, evidence=evidence
        )

    def reject_node(
        self,
        node_id: str,
        *,
        reason: str,
        unit_id: str | None = None,
        source_reference: dict | None = None,
        note: str = "",
        run_id: str | None = None,
    ) -> dict:
        self._require(SCOPE_REJECT)
        if not reason or not str(reason).strip():
            raise KnowledgeEvolutionError("rejection requires a reason")
        evidence = self._decision_evidence(
            decision="rejected",
            unit_id=unit_id,
            source_reference=source_reference,
            note=note or reason,
            run_id=run_id,
            extra={"reason": str(reason)},
        )
        return self._store.set_status(
            node_id, "rejected", actor=self._actor_id, evidence=evidence
        )

    def confirm_relation(
        self,
        relation_id: str,
        *,
        unit_id: str | None = None,
        source_reference: dict | None = None,
        note: str = "",
        run_id: str | None = None,
    ) -> dict:
        self._require(SCOPE_CONFIRM)
        evidence = self._decision_evidence(
            decision="confirmed",
            unit_id=unit_id,
            source_reference=source_reference,
            note=note,
            run_id=run_id,
        )
        return self._store.set_relation_status(
            relation_id, "confirmed", actor=self._actor_id, evidence=evidence
        )

    def reject_relation(
        self,
        relation_id: str,
        *,
        reason: str,
        unit_id: str | None = None,
        source_reference: dict | None = None,
        note: str = "",
        run_id: str | None = None,
    ) -> dict:
        self._require(SCOPE_REJECT)
        if not reason or not str(reason).strip():
            raise KnowledgeEvolutionError("relationship rejection requires a reason")
        evidence = self._decision_evidence(
            decision="rejected",
            unit_id=unit_id,
            source_reference=source_reference,
            note=note or reason,
            run_id=run_id,
            extra={"reason": str(reason)},
        )
        return self._store.set_relation_status(
            relation_id, "rejected", actor=self._actor_id, evidence=evidence
        )

    def rollback(self, target_event_id: str, *, reason: str) -> dict:
        # Rollback is a decision-authority operation; the actor comes from the
        # trusted context.
        self._require(SCOPE_CONFIRM)
        if not reason or not str(reason).strip():
            raise KnowledgeEvolutionError("rollback requires a reason")
        return self._store.rollback(
            target_event_id, actor=self._actor_id, reason=str(reason)
        )

    # ---- read helpers (safe for propose-only contexts) -----------------
    def find_overlaps(
        self,
        canonical_name: str,
        subject: str,
        aliases: list[str] | tuple[str, ...] | None = None,
    ) -> list[dict]:
        names = [canonical_name] + [str(alias) for alias in (aliases or []) if alias]
        matches: list[dict] = []
        seen: set[tuple] = set()
        canonical = self._store.canonical
        for name in names:
            if not name:
                continue
            for hit in canonical.resolve_name(name, subject):
                node = hit["node"]
                key = (hit["node_id"], _compact_name(name), hit["match"])
                if key in seen:
                    continue
                seen.add(key)
                matches.append({
                    "matched_name": name,
                    "match": hit["match"],
                    "node_id": hit["node_id"],
                    "canonical_name": node.get("canonical_name"),
                })
        for name in names:
            compact = _compact_name(name)
            if not compact:
                continue
            for node_id, node in canonical.nodes.items():
                if subject and node.get("subject") != subject:
                    continue
                other = _compact_name(str(node.get("canonical_name") or ""))
                if not other or other == compact:
                    continue
                if len(other) >= 2 and (other in compact or compact in other):
                    key = (node_id, compact, "substring")
                    if key in seen:
                        continue
                    seen.add(key)
                    matches.append({
                        "matched_name": name,
                        "match": "substring",
                        "node_id": node_id,
                        "canonical_name": node.get("canonical_name"),
                    })
        return matches

    def get_node(self, node_id: str) -> dict | None:
        return self._store.get_node(node_id)

    def get_relation(self, relation_id: str) -> dict | None:
        return self._store.get_relation(relation_id)

    def list_relations(self, **kwargs: Any) -> list[dict]:
        return self._store.list_relations(**kwargs)

    def contents(self, node_id: str, **kwargs: Any) -> list[dict]:
        return self._store.contents(node_id, **kwargs)

    def list_events(self, **kwargs: Any) -> list[dict]:
        return self._store.list_events(**kwargs)

    def stats(self) -> dict:
        return self._store.stats()

    def version(self) -> str:
        return self._store.version()
