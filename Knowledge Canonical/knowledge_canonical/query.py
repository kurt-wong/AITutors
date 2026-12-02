"""Read-only query layer for the canonical knowledge-semantic overlay."""

from __future__ import annotations

import json
from collections import defaultdict
from pathlib import Path

DEFAULT_QCORE_MAPPING = Path(
    r"D:\Project\AITutors\Question Core\data\knowledge_map\question_knowledge_v1.jsonl"
)
ALLOWED_STATUS = {"candidate", "confirmed", "uncertain", "unresolved", "rejected"}
ALLOWED_CANONICAL_TYPES = {"contains", "is_a", "prerequisite", "related", "sequence", "aligned_to"}


class CanonicalLayerError(RuntimeError):
    pass


def _rows(path: Path) -> list[dict]:
    with path.open("r", encoding="utf-8") as fh:
        return [json.loads(line) for line in fh if line.strip()]


def _normalize(value: str) -> str:
    import re

    text = (value or "").strip().lower()
    text = re.sub(r"[\s\u3000]+", "", text)
    text = re.sub(r"[，。；：、（）()【】\[\]“”\"'·,.;:!?！？]", "", text)
    return text


class CanonicalStore:
    def __init__(
        self,
        root: Path | str | None = None,
        baseline: Path | str | None = None,
        qcore_mapping: Path | str | None = None,
    ) -> None:
        self.root = Path(root or Path(__file__).resolve().parents[1])
        self._manifest_path = self.root / "manifest.json"
        if not self._manifest_path.is_file():
            raise CanonicalLayerError(
                f"canonical manifest missing: {self._manifest_path}; run the builder first"
            )
        self.manifest = json.loads(self._manifest_path.read_text(encoding="utf-8"))
        self.nodes = {row["node_id"]: row for row in _rows(self.root / "canonical_nodes.jsonl")}
        self.relations = {
            row["relation_id"]: row for row in _rows(self.root / "canonical_relations.jsonl")
        }
        self._baseline = Path(baseline or self.manifest["baseline"]["path"])
        self._qcore_mapping = Path(qcore_mapping or DEFAULT_QCORE_MAPPING)
        self._by_source = defaultdict(list)
        self._by_target = defaultdict(list)
        for relation in self.relations.values():
            self._by_source[relation["canonical_source_node_id"]].append(relation)
            self._by_target[relation["canonical_target_node_id"]].append(relation)
        self._line_cache: dict[tuple[str, int], dict] = {}
        self._content_cache: dict[str, list[dict]] | None = None
        self._mapping_cache: dict[str, dict] | None = None
        self._provenance_cache: dict[str, list[dict]] | None = None

    # ---- identity -----------------------------------------------------
    def stats(self) -> dict:
        return {
            "layer_version": self.manifest["layer_version"],
            "baseline_version": self.manifest["baseline"]["version"],
            "baseline_manifest_sha256": self.manifest["baseline"]["manifest_sha256"],
            "nodes": len(self.nodes),
            "relations": len(self.relations),
            "relation_canonical_types": dict(self.manifest["relation_canonical_types"]),
            "status": self.manifest["node_status"],
            "qcore_mapping": self.manifest["qcore_mapping"],
            "path_eligible_relations": sum(
                1 for relation in self.relations.values() if relation["path_eligible"]
            ),
        }

    def get_node(self, node_id: str, include_definition: bool = True) -> dict | None:
        canonical = self.nodes.get(node_id)
        if canonical is None:
            return None
        result = dict(canonical)
        if include_definition:
            source = canonical["definition_source"]
            record = self._source_record(source["file"], source["line"])
            result["definition"] = record.get("description") or ""
            result["scope"] = record.get("scope") or ""
            result["original_node_type"] = record.get("original_node_type")
            result["source_record_sha256"] = source["record_sha256"]
        return result

    def canonical_to_original(self, node_id: str) -> dict | None:
        canonical = self.nodes.get(node_id)
        if canonical is None:
            return None
        return {
            "canonical_node_id": node_id,
            "original_node_id": node_id,
            "baseline_version": canonical["source_version"],
            "baseline_manifest_sha256": canonical["baseline_manifest_sha256"],
            "source": canonical["definition_source"],
            "status": canonical["status"],
            "identity_is_stable": True,
        }

    # ---- hierarchy / relations ---------------------------------------
    def children(self, node_id: str, include_derived: bool = False) -> list[dict]:
        return [
            {"relation_id": r["relation_id"], "node_id": r["canonical_target_node_id"]}
            for r in self._by_source.get(node_id, [])
            if r["canonical_relation_type"] == "contains"
            and (include_derived or r["evidence_level"] == "source_evidence")
        ]

    def parents(self, node_id: str, include_derived: bool = False) -> list[dict]:
        return [
            {"relation_id": r["relation_id"], "node_id": r["canonical_source_node_id"]}
            for r in self._by_target.get(node_id, [])
            if r["canonical_relation_type"] == "contains"
            and (include_derived or r["evidence_level"] == "source_evidence")
        ]

    def relations(
        self,
        node_id: str,
        canonical_type: str | None = None,
        direction: str = "both",
    ) -> list[dict]:
        if direction not in {"both", "out", "in"}:
            raise CanonicalLayerError("direction must be both/out/in")
        found = []
        if direction in {"both", "out"}:
            found.extend(self._by_source.get(node_id, []))
        if direction in {"both", "in"}:
            found.extend(self._by_target.get(node_id, []))
        if canonical_type:
            found = [r for r in found if r["canonical_relation_type"] == canonical_type]
        return sorted(found, key=lambda r: r["relation_id"])

    def relation_evidence(self, relation_id: str) -> dict | None:
        relation = self.relations.get(relation_id)
        if relation is None:
            return None
        source = relation["definition_source"]
        record = self._source_record(source["file"], source["line"])
        return {
            "relation_id": relation_id,
            "baseline_version": relation["source_version"],
            "evidence_level": relation["evidence_level"],
            "evidence_refs": record.get("evidence_refs") or [],
            "reasoning_summary": record.get("reasoning_summary") or "",
            "derivation": record.get("derivation") or "",
            "source_record_sha256": source["record_sha256"],
        }

    def prerequisite_edges(self, path_eligible_only: bool = True) -> list[dict]:
        edges = [r for r in self.relations.values() if r["canonical_relation_type"] == "prerequisite"]
        if path_eligible_only:
            edges = [r for r in edges if r["path_eligible"]]
        return sorted(edges, key=lambda r: r["relation_id"])

    # ---- names / sources ---------------------------------------------
    def resolve_name(self, name: str, subject: str | None = None) -> list[dict]:
        target = _normalize(name)
        if not target:
            return []
        matches = []
        for node in self.nodes.values():
            if subject and node["subject"] != subject:
                continue
            if _normalize(node["canonical_name"]) == target:
                matches.append({"node_id": node["node_id"], "match": "canonical_name", "node": node})
                continue
            aliases = [normalized for normalized in (_normalize(a) for a in node.get("aliases") or []) if normalized]
            if target in aliases:
                matches.append({"node_id": node["node_id"], "match": "alias", "node": node})
        matches.sort(key=lambda item: (item["node_id"]))
        return matches

    def sources(self, node_id: str, include_provenance: bool = False) -> dict | None:
        canonical = self.nodes.get(node_id)
        if canonical is None:
            return None
        result = {
            "node_id": node_id,
            "baseline_version": canonical["source_version"],
            "baseline_manifest_sha256": canonical["baseline_manifest_sha256"],
            "source_record": canonical["definition_source"],
            "source_refs": canonical["source_refs"],
        }
        if include_provenance:
            if self._provenance_cache is None:
                self._provenance_cache = defaultdict(list)
                for path in (self._baseline / "provenance").glob("*.jsonl"):
                    for row in _rows(path):
                        self._provenance_cache[str(row.get("entity_id"))].append(row)
            result["provenance"] = self._provenance_cache.get(node_id, [])
        return result

    # ---- contents ----------------------------------------------------
    def contents_for_node(self, node_id: str, tier: str | None = None) -> list[dict]:
        if node_id not in self.nodes:
            return []
        if self._content_cache is None:
            self._content_cache = defaultdict(list)
            for path in (self._baseline / "knowledge_contents").glob("*.jsonl"):
                for row in _rows(path):
                    for related in row.get("related_node_ids") or []:
                        self._content_cache[str(related)].append(row)
        rows = self._content_cache.get(node_id, [])
        if tier:
            rows = [row for row in rows if row.get("consumer_tier") == tier]
        return sorted(rows, key=lambda row: row.get("content_id", ""))

    # ---- QCore / learning compatibility ------------------------------
    def _mapping(self) -> dict[str, dict]:
        if self._mapping_cache is None:
            self._mapping_cache = {}
            if self._qcore_mapping.is_file():
                for row in _rows(self._qcore_mapping):
                    self._mapping_cache[str(row.get("question_id"))] = row
        return self._mapping_cache

    def question_nodes(self, question_id: str, revision_id: str | None = None) -> dict:
        row = self._mapping().get(question_id)
        if row is None:
            return {
                "question_id": question_id,
                "available": False,
                "reason": "no_mapping_row",
                "nodes": [],
            }
        if revision_id and str(row.get("revision_id") or "") != revision_id:
            return {
                "question_id": question_id,
                "available": False,
                "reason": "revision_mismatch",
                "mapping_revision_id": row.get("revision_id"),
                "requested_revision_id": revision_id,
                "nodes": [],
            }
        nodes = []
        for mapping in row.get("mappings") or []:
            node_id = str(mapping.get("node_id") or "")
            canonical = self.nodes.get(node_id)
            nodes.append(
                {
                    "node_id": node_id,
                    "role": mapping.get("role"),
                    "confidence": mapping.get("confidence"),
                    "canonical_name": (canonical or {}).get("canonical_name"),
                    "resolved": canonical is not None,
                    "evidence_quote": mapping.get("evidence_quote"),
                }
            )
        return {
            "question_id": question_id,
            "revision_id": row.get("revision_id"),
            "available": True,
            "mapping_status": row.get("status"),
            "mapping_version": (row.get("mappings") or [{}])[0].get("mapping_version"),
            "nodes": nodes,
            "status": "mapped" if nodes else "no_match",
        }

    def learning_evidence_scope(self, question_id: str, revision_id: str) -> dict:
        """Read-only binding path: evidence -> question -> canonical nodes.

        Returns ``available=False`` with an explicit reason instead of guessing
        when the mapping row or the revision cannot be trusted.
        """
        mapping = self.question_nodes(question_id, revision_id)
        if not mapping["available"]:
            return {
                "question_id": question_id,
                "revision_id": revision_id,
                "available": False,
                "reason": mapping["reason"],
                "nodes": [],
                "policy": "ungraded or unmapped evidence must not be diagnosed as a knowledge gap",
            }
        if not mapping["nodes"]:
            return {
                "question_id": question_id,
                "revision_id": revision_id,
                "available": False,
                "reason": "question_has_no_knowledge_mapping",
                "nodes": [],
                "policy": "ungraded or unmapped evidence must not be diagnosed as a knowledge gap",
            }
        return {
            "question_id": question_id,
            "revision_id": revision_id,
            "available": True,
            "mapping_version": mapping["mapping_version"],
            "nodes": mapping["nodes"],
            "policy": "mapping is candidate-level; do not treat as expert-certified mastery evidence",
        }

    # ---- internals / validation --------------------------------------
    def _source_record(self, relative: str, line: int) -> dict:
        key = (relative, line)
        if key not in self._line_cache:
            path = self._baseline / relative
            with path.open("r", encoding="utf-8") as fh:
                for index, raw in enumerate(fh, start=1):
                    if index == line:
                        self._line_cache[key] = json.loads(raw)
                        break
                else:
                    raise CanonicalLayerError(f"source line missing: {relative}:{line}")
        return self._line_cache[key]

    def validate(self) -> dict:
        errors: list[str] = []
        if len(self.nodes) != self.manifest["counts"]["nodes"]:
            errors.append("node count differs from manifest")
        if len(self.relations) != self.manifest["counts"]["relations"]:
            errors.append("relation count differs from manifest")
        for node_id, node in self.nodes.items():
            if node.get("status") not in ALLOWED_STATUS:
                errors.append(f"invalid node status {node.get('status')} for {node_id}")
            if node.get("node_id") != node_id:
                errors.append(f"node id mismatch for {node_id}")
        for relation in self.relations.values():
            if relation.get("canonical_relation_type") not in ALLOWED_CANONICAL_TYPES:
                errors.append(f"invalid canonical relation type {relation.get('relation_id')}")
            if (
                relation.get("canonical_relation_type") == "prerequisite"
                and relation.get("evidence_level") != "source_evidence"
            ):
                errors.append(f"prerequisite without source evidence {relation.get('relation_id')}")
            if relation.get("canonical_relation_type") == "related" and relation.get("directed"):
                errors.append(f"related relation marked directed {relation.get('relation_id')}")
            if relation.get("path_eligible") and relation.get("status") != "confirmed":
                errors.append(f"path eligible relation is not confirmed {relation.get('relation_id')}")
        mapping = self.manifest.get("qcore_mapping") or {}
        if mapping.get("distinct_node_ids") != mapping.get("distinct_resolved"):
            errors.append("QCore mapping references unresolved nodes")
        return {
            "ok": not errors,
            "errors": errors[:50],
            "nodes": len(self.nodes),
            "relations": len(self.relations),
            "path_eligible": sum(1 for r in self.relations.values() if r["path_eligible"]),
        }
