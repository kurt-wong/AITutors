"""Future-facing binding contracts.

These validate the *shape* of material-block and learning-evidence bindings so
later pipelines can attach to canonical nodes without inventing knowledge facts.
Nothing here is persisted in this layer.
"""

from __future__ import annotations

MATERIAL_BINDING_VERSION = "kfc-material-0.1"
LEARNING_BINDING_VERSION = "kfc-learning-0.1"

LEARNING_RESULTS = {"correct", "incorrect", "partial", "ungraded"}
MAPPING_ROLES = {"primary", "secondary", "supporting"}


def validate_material_binding(binding: dict, store) -> dict:
    errors: list[str] = []
    material_id = str(binding.get("material_id") or "").strip()
    material_version = str(binding.get("material_version") or "").strip()
    subject = str(binding.get("subject") or "").strip()
    locator = binding.get("locator") or {}
    node_ids = binding.get("node_ids") or []
    evidence = binding.get("evidence") or {}
    status = str(binding.get("status") or "candidate")
    if not material_id:
        errors.append("material_id is required")
    if not material_version:
        errors.append("material_version is required")
    if not subject:
        errors.append("subject is required")
    if not isinstance(locator, dict) or not isinstance(locator.get("page"), int) or locator["page"] < 1:
        errors.append("locator.page must be a positive integer")
    if not isinstance(node_ids, list) or not node_ids:
        errors.append("node_ids must be a non-empty list")
    if status not in {"candidate", "confirmed"}:
        errors.append("status must be candidate or confirmed")
    resolved = []
    for node_id in node_ids:
        node = store.nodes.get(str(node_id))
        if node is None:
            errors.append(f"unknown canonical node: {node_id}")
            continue
        if node["subject"] != subject:
            errors.append(f"node subject mismatch: {node_id} is {node['subject']}")
        resolved.append(str(node_id))
    if status == "confirmed":
        if not evidence.get("quote"):
            errors.append("confirmed material binding requires evidence.quote")
        if not isinstance(evidence.get("page"), int):
            errors.append("confirmed material binding requires evidence.page")
    if errors:
        raise ValueError("; ".join(errors))
    return {
        "ok": True,
        "contract": MATERIAL_BINDING_VERSION,
        "binding": {
            "material_id": material_id,
            "material_version": material_version,
            "subject": subject,
            "locator": locator,
            "node_ids": resolved,
            "evidence": evidence,
            "status": status,
            "binding_version": binding.get("binding_version") or MATERIAL_BINDING_VERSION,
        },
    }


def validate_learning_binding(binding: dict, store) -> dict:
    errors: list[str] = []
    question_id = str(binding.get("question_id") or "").strip()
    revision_id = str(binding.get("revision_id") or "").strip()
    evidence_id = str(binding.get("evidence_id") or "").strip()
    result = str(binding.get("result") or "")
    gradable = binding.get("gradable")
    node_ids = binding.get("node_ids") or []
    roles = binding.get("roles") or {}
    mapping_version = str(binding.get("mapping_version") or "").strip()
    if not question_id or not revision_id:
        errors.append("question_id and revision_id are required")
    if not evidence_id:
        errors.append("evidence_id is required (P1 learning evidence id)")
    if result not in LEARNING_RESULTS:
        errors.append(f"result must be one of {sorted(LEARNING_RESULTS)}")
    if not isinstance(gradable, bool):
        errors.append("gradable must be a boolean")
    if result == "ungraded" and gradable:
        errors.append("ungraded evidence cannot be marked gradable")
    if gradable and result == "ungraded":
        errors.append("gradable evidence cannot have result=ungraded")
    if not isinstance(node_ids, list) or not node_ids:
        errors.append("node_ids must be a non-empty list")
    if not mapping_version:
        errors.append("mapping_version is required (question-knowledge mapping provenance)")
    for node_id in node_ids:
        if str(node_id) not in store.nodes:
            errors.append(f"unknown canonical node: {node_id}")
    for role in roles.values():
        if role not in MAPPING_ROLES:
            errors.append(f"invalid mapping role: {role}")
    mapping = store.question_nodes(question_id, revision_id)
    if not mapping.get("available"):
        errors.append(f"question mapping unavailable: {mapping.get('reason')}")
    if errors:
        raise ValueError("; ".join(errors))
    return {
        "ok": True,
        "contract": LEARNING_BINDING_VERSION,
        "binding": {
            "question_id": question_id,
            "revision_id": revision_id,
            "evidence_id": evidence_id,
            "result": result,
            "gradable": gradable,
            "node_ids": [str(node_id) for node_id in node_ids],
            "roles": roles,
            "mapping_version": mapping_version,
            "binding_version": binding.get("binding_version") or LEARNING_BINDING_VERSION,
        },
    }
