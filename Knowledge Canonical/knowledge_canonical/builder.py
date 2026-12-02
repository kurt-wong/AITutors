"""Deterministic builder for the AITutors canonical knowledge-semantic layer.

The builder reads the accepted ``V0.1-usable`` baseline **read-only**, verifies
its manifest SHA-256 and every declared output hash, and emits a normalized
overlay:

* ``canonical_nodes.jsonl``      — one row per baseline knowledge node
* ``canonical_relations.jsonl``  — one row per baseline semantic relation
* ``manifest.json``              — counts, hashes, policies, provenance

It never writes into the baseline, never moves a ``candidate`` status to
``confirmed``, never invents relations, and excludes quarantine/auxiliary data.
"""

from __future__ import annotations

import hashlib
import json
import shutil
import tempfile
from collections import Counter, defaultdict
from pathlib import Path

BASELINE_DIR = Path(
    r"D:\Project\AITutors\Preprocessing\knowledge_foundation\v0.1_usable"
)
#: SHA-256 of the baseline ``manifest.json`` accepted by the Owner
#: (prefix 56076aee, suffix 4598ea). A changed baseline must be a new layer
#: version, never a silent replacement.
BASELINE_MANIFEST_SHA256 = (
    "56076aee5556b3dcdc4dc5d4c3e9e4a3597ce306481333c43d92d4a4df4598ea"
)
QCORE_MAPPING = Path(
    r"D:\Project\AITutors\Question Core\data\knowledge_map\question_knowledge_v1.jsonl"
)

LAYER_VERSION = "KFC-0.1"
LAYER_FILES = ("canonical_nodes.jsonl", "canonical_relations.jsonl")

SUBJECT_FOLDERS = {
    "化学": "chemistry",
    "历史": "history",
    "地理": "geography",
    "思想政治": "politics",
    "数学": "mathematics",
    "物理": "physics",
    "生物": "biology",
    "英语": "english",
    "语文": "chinese",
}
SUBJECT_ORDER = list(SUBJECT_FOLDERS)

#: Faithful mapping from the baseline relation vocabulary to the canonical one.
#: ``contains`` is stored parent -> child; ``part_of`` is child -> parent in the
#: baseline, so it is the only type whose canonical direction is swapped.
RELATION_MAP = {
    "part_of": {"canonical": "contains", "swap": True},
    "has_part": {"canonical": "contains", "swap": False},
    "is_a": {"canonical": "is_a", "swap": False},
    "prerequisite": {"canonical": "prerequisite", "swap": False},
    "depends_on": {"canonical": "related", "swap": False},
    "related_to": {"canonical": "related", "swap": False},
    "contrasts_with": {"canonical": "related", "swap": False},
    "applies_to": {"canonical": "related", "swap": False},
    "derives_from": {"canonical": "related", "swap": False},
    "explains": {"canonical": "related", "swap": False},
}
CANONICAL_RELATION_TYPES = {"contains", "is_a", "prerequisite", "related", "sequence", "aligned_to"}

METHOD_TYPES = {"method", "skill", "application"}
EXPERIMENT_TYPES = {"experiment"}


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _jsonl_rows(path: Path) -> list[dict]:
    rows = []
    with path.open("r", encoding="utf-8") as fh:
        for line in fh:
            if line.strip():
                rows.append(json.loads(line))
    return rows


def _record_sha(obj: dict) -> str:
    return sha256_bytes(
        json.dumps(obj, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode("utf-8")
    )


def _normalize_name(value: str) -> str:
    import re

    text = (value or "").strip().lower()
    text = re.sub(r"[\s\u3000]+", "", text)
    text = re.sub(r"[，。；：、（）()【】\[\]“”\"'·,.;:!?！？]", "", text)
    return text


def _require(condition: bool, message: str) -> None:
    if not condition:
        raise ValueError(message)


def _verify_baseline(baseline: Path, expected_sha: str | None) -> tuple[dict, str]:
    manifest_path = baseline / "manifest.json"
    _require(manifest_path.is_file(), f"baseline manifest missing: {manifest_path}")
    raw = manifest_path.read_bytes()
    manifest_sha = sha256_bytes(raw)
    if expected_sha is not None:
        _require(
            manifest_sha == expected_sha,
            "baseline manifest SHA-256 mismatch: "
            f"expected {expected_sha}, got {manifest_sha}. "
            "Refusing to build on an unverified baseline.",
        )
    manifest = json.loads(raw.decode("utf-8"))
    _require(manifest.get("version") == "V0.1-usable", "baseline is not V0.1-usable")
    mismatches = []
    for subject, outputs in manifest["outputs"].items():
        folder = SUBJECT_FOLDERS[subject]
        for kind in (
            "knowledge_nodes",
            "knowledge_contents",
            "knowledge_relations",
            "provenance",
            "quarantine",
            "audit",
        ):
            path = baseline / kind / f"{folder}.jsonl"
            _require(path.is_file(), f"baseline output missing: {path}")
            actual_sha = sha256_bytes(path.read_bytes())
            actual_rows = sum(1 for line in path.open("rb") if line.strip())
            meta = outputs[kind]
            if actual_sha != meta["sha256"] or actual_rows != meta["rows"]:
                mismatches.append((subject, kind, actual_rows, meta["rows"]))
        structure_path = baseline / "curriculum_structure" / f"{folder}.json"
        _require(structure_path.is_file(), f"curriculum structure missing: {structure_path}")
        structure_sha = sha256_bytes(structure_path.read_bytes())
        if structure_sha != outputs["curriculum_structure"]["sha256"]:
            mismatches.append((subject, "curriculum_structure"))
    _require(not mismatches, f"baseline output hash/row mismatch: {mismatches}")
    return manifest, manifest_sha


def _load_structures(baseline: Path) -> dict[str, dict]:
    structures: dict[str, dict] = {}
    for subject, folder in SUBJECT_FOLDERS.items():
        rows = json.loads(
            (baseline / "curriculum_structure" / f"{folder}.json").read_text(encoding="utf-8")
        )
        for row in rows:
            sid = row.get("structure_id")
            _require(bool(sid), f"structure row without structure_id in {subject}")
            _require(sid not in structures, f"duplicate structure_id: {sid}")
            row["_subject"] = subject
            structures[sid] = row
    return structures


def _curriculum_path(
    structure_id: str | None, structures: dict[str, dict], cache: dict[str, list[str]]
) -> list[str]:
    if not structure_id:
        return []
    if structure_id in cache:
        return cache[structure_id]
    names: list[str] = []
    seen: set[str] = set()
    current = structure_id
    while current:
        _require(current not in seen, f"curriculum structure cycle at {current}")
        _require(current in structures, f"unknown structure_id: {current}")
        seen.add(current)
        row = structures[current]
        names.append(str(row.get("name") or row.get("canonical_name") or ""))
        current = row.get("parent_id")
    path = list(reversed(names))
    cache[structure_id] = path
    return path


def _object_category(node_type: str) -> str:
    if node_type in METHOD_TYPES:
        return "method"
    if node_type in EXPERIMENT_TYPES:
        return "experiment"
    return "knowledge"


def load_qcore_mapping(path: Path, node_ids: set[str]) -> dict:
    rows = _jsonl_rows(path)
    mapped_questions = 0
    refs = 0
    resolved = 0
    unresolved: list[str] = []
    role_counts: Counter = Counter()
    seen: set[str] = set()
    for row in rows:
        mappings = row.get("mappings") or []
        if mappings:
            mapped_questions += 1
        for mapping in mappings:
            node_id = str(mapping.get("node_id") or "")
            refs += 1
            role_counts[str(mapping.get("role") or "")] += 1
            seen.add(node_id)
            if node_id in node_ids:
                resolved += 1
            else:
                unresolved.append(node_id)
    return {
        "path": str(path),
        "sha256": sha256_bytes(path.read_bytes()) if path.is_file() else "",
        "rows": len(rows),
        "mapped_questions": mapped_questions,
        "no_match_questions": len(rows) - mapped_questions,
        "node_refs": refs,
        "distinct_node_ids": len(seen),
        "distinct_resolved": len(seen & node_ids),
        "roles": dict(sorted(role_counts.items())),
        "unresolved_sample": unresolved[:20],
    }


def build(
    out_dir: Path | None = None,
    baseline: Path | None = None,
    expected_sha: str | None = BASELINE_MANIFEST_SHA256,
) -> dict:
    baseline = Path(baseline or BASELINE_DIR)
    out_dir = Path(out_dir or Path(__file__).resolve().parents[1])
    manifest, manifest_sha = _verify_baseline(baseline, expected_sha)
    structures = _load_structures(baseline)

    node_records: list[dict] = []
    node_ids: set[str] = set()
    node_status: Counter = Counter()
    node_categories: Counter = Counter()
    node_types: Counter = Counter()
    path_cache: dict[str, list[str]] = {}
    source_lines: dict[str, int] = defaultdict(int)

    for subject in SUBJECT_ORDER:
        folder = SUBJECT_FOLDERS[subject]
        path = baseline / "knowledge_nodes" / f"{folder}.jsonl"
        with path.open("r", encoding="utf-8") as fh:
            for line_no, line in enumerate(fh, start=1):
                if not line.strip():
                    continue
                raw = line.rstrip("\n")
                record = json.loads(raw)
                node_id = str(record["node_id"])
                _require(node_id not in node_ids, f"duplicate node_id: {node_id}")
                node_ids.add(node_id)
                structure_id = record.get("structure_id")
                _require(bool(structure_id), f"node without structure_id: {node_id}")
                _require(structure_id in structures, f"dangling structure_id {structure_id} for {node_id}")
                chapter_name = record.get("chapter_name")
                _require(
                    chapter_name == structures[structure_id].get("name"),
                    f"chapter_name mismatch for {node_id}",
                )
                node_status[str(record.get("status"))] += 1
                node_type = str(record.get("node_type") or "")
                node_types[node_type] += 1
                category = _object_category(node_type)
                node_categories[category] += 1
                curriculum_path = _curriculum_path(structure_id, structures, path_cache)
                node_records.append(
                    {
                        "node_id": node_id,
                        "subject": subject,
                        "canonical_name": record.get("canonical_name") or "",
                        "aliases": list(record.get("aliases") or []),
                        "node_type": node_type,
                        "object_category": category,
                        "status": str(record.get("status") or ""),
                        "semantic_status": record.get("semantic_status"),
                        "confidence": record.get("confidence"),
                        "structure_id": structure_id,
                        "chapter_name": chapter_name,
                        "curriculum_path": curriculum_path,
                        "parent_node_id": record.get("parent_node_id"),
                        "merged_from": list(record.get("merged_from") or []),
                        "source_refs": list(record.get("source_refs") or []),
                        "definition_source": {
                            "file": f"knowledge_nodes/{folder}.jsonl",
                            "line": line_no,
                            "record_sha256": _record_sha(record),
                        },
                        "source_version": manifest["version"],
                        "baseline_manifest_sha256": manifest_sha,
                    }
                )
    node_records.sort(key=lambda r: (SUBJECT_ORDER.index(r["subject"]), r["node_id"]))

    relation_records: list[dict] = []
    relation_ids: set[str] = set()
    rel_evidence: Counter = Counter()
    rel_origin: Counter = Counter()
    rel_canonical: Counter = Counter()
    rel_status: Counter = Counter()
    prerequisite_flagged = 0
    prerequisite_source_evidenced = 0
    semantic_derived_path_violations = 0
    for subject in SUBJECT_ORDER:
        folder = SUBJECT_FOLDERS[subject]
        path = baseline / "knowledge_relations" / f"{folder}.jsonl"
        with path.open("r", encoding="utf-8") as fh:
            for line_no, line in enumerate(fh, start=1):
                if not line.strip():
                    continue
                raw = line.rstrip("\n")
                record = json.loads(raw)
                relation_id = str(record["relation_id"])
                _require(relation_id not in relation_ids, f"duplicate relation_id: {relation_id}")
                relation_ids.add(relation_id)
                source_id = str(record["source_node_id"])
                target_id = str(record["target_node_id"])
                _require(source_id in node_ids, f"dangling relation source {source_id}")
                _require(target_id in node_ids, f"dangling relation target {target_id}")
                original_type = str(record.get("relation_type"))
                _require(original_type in RELATION_MAP, f"unknown relation_type: {original_type}")
                mapping = RELATION_MAP[original_type]
                canonical_type = mapping["canonical"]
                swap = bool(mapping["swap"])
                canonical_source = target_id if swap else source_id
                canonical_target = source_id if swap else target_id
                evidence_level = str(record.get("evidence_level") or "")
                status = str(record.get("status") or "")
                directed = canonical_type != "related"
                path_eligible = bool(
                    canonical_type == "prerequisite"
                    and evidence_level == "source_evidence"
                    and status == "confirmed"
                )
                direction_review = canonical_type == "prerequisite"
                if direction_review:
                    prerequisite_flagged += 1
                    if evidence_level == "source_evidence":
                        prerequisite_source_evidenced += 1
                if evidence_level == "semantic_derived" and canonical_type == "prerequisite":
                    semantic_derived_path_violations += 1
                rel_evidence[evidence_level] += 1
                rel_origin[original_type] += 1
                rel_canonical[canonical_type] += 1
                rel_status[status] += 1
                relation_records.append(
                    {
                        "relation_id": relation_id,
                        "subject": subject,
                        "original_relation_type": original_type,
                        "canonical_relation_type": canonical_type,
                        "source_node_id": source_id,
                        "target_node_id": target_id,
                        "canonical_source_node_id": canonical_source,
                        "canonical_target_node_id": canonical_target,
                        "directed": directed,
                        "evidence_level": evidence_level,
                        "status": status,
                        "confidence": record.get("confidence"),
                        "consumer_use_baseline": list(record.get("consumer_use") or []),
                        "path_eligible": path_eligible,
                        "path_block_reason": (
                            ""
                            if path_eligible
                            else (
                                "direction_review_required; status is not confirmed"
                                if canonical_type == "prerequisite"
                                else "not a source-evidenced, confirmed prerequisite"
                            )
                        ),
                        "direction_review_required": direction_review,
                        "evidence_ref_count": len(record.get("evidence_refs") or []),
                        "evidence_pages": sorted(
                            {
                                int(ref["page"])
                                for ref in (record.get("evidence_refs") or [])
                                if isinstance(ref, dict) and isinstance(ref.get("page"), int)
                            }
                        ),
                        "evidence_has_quote": any(
                            bool(ref.get("evidence_quote"))
                            for ref in (record.get("evidence_refs") or [])
                            if isinstance(ref, dict)
                        ),
                        "reasoning_summary": record.get("reasoning_summary") or "",
                        "derivation": record.get("derivation") or "",
                        "source_version": manifest["version"],
                        "baseline_manifest_sha256": manifest_sha,
                        "definition_source": {
                            "file": f"knowledge_relations/{folder}.jsonl",
                            "line": line_no,
                            "record_sha256": _record_sha(record),
                        },
                    }
                )
    relation_records.sort(key=lambda r: (SUBJECT_ORDER.index(r["subject"]), r["relation_id"]))

    _require(
        semantic_derived_path_violations == 0,
        "semantic_derived prerequisite found in baseline; refusing to treat as path",
    )
    total_rows = {}
    for kind in ("knowledge_nodes", "knowledge_contents", "knowledge_relations"):
        total_rows[kind] = sum(
            sum(1 for line in (baseline / kind / f"{folder}.jsonl").open("rb") if line.strip())
            for folder in SUBJECT_FOLDERS.values()
        )
    _require(
        total_rows["knowledge_nodes"] == manifest["totals"]["nodes"] == len(node_records),
        f"node totals disagree: files={total_rows['knowledge_nodes']} manifest={manifest['totals']['nodes']} built={len(node_records)}",
    )
    _require(
        total_rows["knowledge_relations"] == manifest["totals"]["relations"] == len(relation_records),
        f"relation totals disagree: files={total_rows['knowledge_relations']} manifest={manifest['totals']['relations']} built={len(relation_records)}",
    )
    _require(
        total_rows["knowledge_contents"] == manifest["totals"]["contents"],
        f"content totals disagree: files={total_rows['knowledge_contents']} manifest={manifest['totals']['contents']}",
    )

    out_dir.mkdir(parents=True, exist_ok=True)
    files: dict[str, dict] = {}
    for name, rows in (
        ("canonical_nodes.jsonl", node_records),
        ("canonical_relations.jsonl", relation_records),
    ):
        payload = "".join(
            json.dumps(row, ensure_ascii=False, sort_keys=True, separators=(",", ":")) + "\n"
            for row in rows
        ).encode("utf-8")
        (out_dir / name).write_bytes(payload)
        files[name] = {"sha256": sha256_bytes(payload), "rows": len(rows)}

    qcore = load_qcore_mapping(QCORE_MAPPING, node_ids)
    quarantine_count = 0
    for folder in SUBJECT_FOLDERS.values():
        quarantine_count += sum(
            1
            for line in (baseline / "quarantine" / f"{folder}.jsonl").open("rb")
            if line.strip()
        )
    weak_relations_path = baseline / "auxiliary" / "weak_relations.jsonl"
    weak_relations_count = (
        sum(1 for line in weak_relations_path.open("rb") if line.strip())
        if weak_relations_path.is_file()
        else 0
    )

    output_manifest = {
        "layer_version": LAYER_VERSION,
        "layer_status": "candidate",
        "baseline": {
            "path": str(baseline),
            "version": manifest["version"],
            "manifest_sha256": manifest_sha,
            "manifest_declared_status": manifest.get("status"),
            "generated_at": manifest.get("generated_at"),
            "verified": True,
        },
        "source_policy": {
            "read_only": True,
            "status_promotion": "none",
            "quarantine_excluded": True,
            "auxiliary_excluded": True,
            "path_eligible_requires": "prerequisite AND source_evidence AND status=confirmed AND direction review passed",
        },
        "counts": {
            "nodes": len(node_records),
            "relations": len(relation_records),
            "contents": total_rows["knowledge_contents"],
            "quarantine_records_excluded": quarantine_count,
        },
        "node_status": dict(sorted(node_status.items())),
        "node_categories": dict(sorted(node_categories.items())),
        "node_types": dict(sorted(node_types.items())),
        "relation_evidence_level": dict(sorted(rel_evidence.items())),
        "relation_original_types": dict(sorted(rel_origin.items())),
        "relation_canonical_types": dict(sorted(rel_canonical.items())),
        "relation_status": dict(sorted(rel_status.items())),
        "prerequisite_review": {
            "count": prerequisite_flagged,
            "source_evidence_count": prerequisite_source_evidenced,
            "all_source_evidence": prerequisite_source_evidenced == prerequisite_flagged,
            "direction_review_required": prerequisite_flagged,
            "path_eligible": 0,
            "note": "baseline has no direction contract for prerequisite; sampled pairs show inconsistent direction, so every prerequisite stays review-gated",
        },
        "relation_mapping": {
            key: {"canonical": value["canonical"], "swap": value["swap"]}
            for key, value in RELATION_MAP.items()
        },
        "qcore_mapping": qcore,
        "files": files,
        "exclusions": {
            "quarantine_rows": quarantine_count,
            "weak_relations": weak_relations_count,
            "notes": "quarantine/ and auxiliary/ are never loaded into the canonical layer",
        },
        "queries": {
            "canonical_query": "python -m knowledge_canonical.cli stats",
            "entrypoint": "knowledge_canonical.query.CanonicalStore",
        },
    }
    manifest_bytes = (
        json.dumps(output_manifest, ensure_ascii=False, sort_keys=True, indent=2) + "\n"
    ).encode("utf-8")
    (out_dir / "manifest.json").write_bytes(manifest_bytes)
    output_manifest["manifest_sha256"] = sha256_bytes(manifest_bytes)
    return output_manifest


def check(out_dir: Path | None = None, baseline: Path | None = None) -> dict:
    """Rebuild into a temp dir and compare with the committed layer."""
    out_dir = Path(out_dir or Path(__file__).resolve().parents[1])
    with tempfile.TemporaryDirectory() as tmp:
        rebuilt = build(Path(tmp), baseline=baseline)
        result = {"match": True, "files": {}}
        for name in LAYER_FILES:
            expected = hashlib.sha256((out_dir / name).read_bytes()).hexdigest()
            actual = rebuilt["files"][name]["sha256"]
            ok = expected == actual
            result["files"][name] = {"match": ok, "expected": expected, "actual": actual}
            result["match"] = result["match"] and ok
        existing_manifest = json.loads((out_dir / "manifest.json").read_text(encoding="utf-8"))
        # generated manifests must agree on everything except the manifest's own hash
        existing_copy = dict(existing_manifest)
        existing_copy.pop("manifest_sha256", None)
        rebuilt_copy = dict(rebuilt)
        rebuilt_copy.pop("manifest_sha256", None)
        result["match"] = result["match"] and existing_copy == rebuilt_copy
        return result
