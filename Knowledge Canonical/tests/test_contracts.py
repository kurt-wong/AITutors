"""Contract tests for future teaching-material and learning-evidence bindings."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from knowledge_canonical import CanonicalStore
from knowledge_canonical.contracts import (
    validate_learning_binding,
    validate_material_binding,
)

ROOT = Path(__file__).resolve().parents[1]


@pytest.fixture(scope="module")
def store() -> CanonicalStore:
    return CanonicalStore()


def _node(store):
    return next(iter(store.nodes.values()))


def test_material_binding_accepts_candidate_with_locator(store):
    node = _node(store)
    binding = {
        "material_id": "kb.math.001",
        "material_version": "v1",
        "subject": node["subject"],
        "locator": {"page": 12, "block_id": "b-3"},
        "node_ids": [node["node_id"]],
        "evidence": {"page": 12},
        "status": "candidate",
    }
    result = validate_material_binding(binding, store)
    assert result["ok"] is True
    assert result["binding"]["node_ids"] == [node["node_id"]]


def test_material_binding_rejects_unknown_node(store):
    node = _node(store)
    binding = {
        "material_id": "kb.math.001",
        "material_version": "v1",
        "subject": node["subject"],
        "locator": {"page": 12},
        "node_ids": ["kfch:不存在:0000"],
        "status": "candidate",
    }
    with pytest.raises(ValueError, match="unknown canonical node"):
        validate_material_binding(binding, store)


def test_material_binding_rejects_confirmed_without_evidence(store):
    node = _node(store)
    binding = {
        "material_id": "kb.math.001",
        "material_version": "v1",
        "subject": node["subject"],
        "locator": {"page": 12},
        "node_ids": [node["node_id"]],
        "status": "confirmed",
    }
    with pytest.raises(ValueError, match="requires evidence.quote"):
        validate_material_binding(binding, store)


def test_material_binding_rejects_subject_mismatch(store):
    node = _node(store)
    other = next(n for n in store.nodes.values() if n["subject"] != node["subject"])
    binding = {
        "material_id": "kb.math.001",
        "material_version": "v1",
        "subject": node["subject"],
        "locator": {"page": 12},
        "node_ids": [other["node_id"]],
        "status": "candidate",
    }
    with pytest.raises(ValueError, match="subject mismatch"):
        validate_material_binding(binding, store)


def test_learning_binding_accepts_graded_submission(store):
    mapping = store.question_nodes("0354e2c6-fbf9-4a60-8e5b-056dcd7b8fe9")
    nodes = mapping["nodes"]
    binding = {
        "question_id": "0354e2c6-fbf9-4a60-8e5b-056dcd7b8fe9",
        "revision_id": mapping["revision_id"],
        "evidence_id": "text-e2e-1",
        "result": "incorrect",
        "gradable": True,
        "node_ids": [n["node_id"] for n in nodes],
        "roles": {n["node_id"]: n["role"] for n in nodes},
        "mapping_version": mapping["mapping_version"],
    }
    result = validate_learning_binding(binding, store)
    assert result["ok"] is True
    assert result["binding"]["gradable"] is True


def test_learning_binding_rejects_ungraded_as_gradable(store):
    mapping = store.question_nodes("0354e2c6-fbf9-4a60-8e5b-056dcd7b8fe9")
    node = mapping["nodes"][0]
    binding = {
        "question_id": "0354e2c6-fbf9-4a60-8e5b-056dcd7b8fe9",
        "revision_id": mapping["revision_id"],
        "evidence_id": "text-e2e-2",
        "result": "ungraded",
        "gradable": True,
        "node_ids": [node["node_id"]],
        "roles": {node["node_id"]: node["role"]},
        "mapping_version": mapping["mapping_version"],
    }
    with pytest.raises(ValueError, match="ungraded evidence cannot be marked gradable"):
        validate_learning_binding(binding, store)


def test_learning_binding_rejects_revision_mismatch(store):
    mapping = store.question_nodes("0354e2c6-fbf9-4a60-8e5b-056dcd7b8fe9")
    node = mapping["nodes"][0]
    binding = {
        "question_id": "0354e2c6-fbf9-4a60-8e5b-056dcd7b8fe9",
        "revision_id": "00000000-0000-4000-8000-000000000000",
        "evidence_id": "text-e2e-3",
        "result": "correct",
        "gradable": True,
        "node_ids": [node["node_id"]],
        "roles": {node["node_id"]: node["role"]},
        "mapping_version": mapping["mapping_version"],
    }
    with pytest.raises(ValueError, match="question mapping unavailable"):
        validate_learning_binding(binding, store)


def test_learning_binding_rejects_unknown_node(store):
    mapping = store.question_nodes("0354e2c6-fbf9-4a60-8e5b-056dcd7b8fe9")
    binding = {
        "question_id": "0354e2c6-fbf9-4a60-8e5b-056dcd7b8fe9",
        "revision_id": mapping["revision_id"],
        "evidence_id": "text-e2e-4",
        "result": "correct",
        "gradable": True,
        "node_ids": ["kfch:不存在:0000"],
        "roles": {},
        "mapping_version": mapping["mapping_version"],
    }
    with pytest.raises(ValueError, match="unknown canonical node"):
        validate_learning_binding(binding, store)


def test_contract_schemas_exist_and_are_json(store):
    for name in ("material_node_binding.schema.json", "learning_evidence_binding.schema.json"):
        payload = json.loads((ROOT / "contracts" / name).read_text(encoding="utf-8"))
        assert payload["type"] == "object"
        assert payload["required"]
