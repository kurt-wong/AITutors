"""Deterministic validation for rule-based knowledge relations and question mappings."""

from __future__ import annotations

from collections import Counter, defaultdict

from .assets import normalize_ws

RELATION_DECISIONS = {
    "rule_accepted_prerequisite",
    "rule_accepted_related",
    "rule_rejected",
    "needs_review",
    "unresolved",
}
MAPPING_STATUS = {"rule_accepted", "no_match", "needs_review", "invalid"}
ROLES = ("primary", "secondary", "supporting")
ROLE_INDEX = {role: index for index, role in enumerate(ROLES)}
CONFIDENCE = {"high", "medium", "low"}


def _evidence_text(relation: dict) -> str:
    parts = []
    for ref in relation.get("evidence_refs") or []:
        if isinstance(ref, dict):
            parts.append(str(ref.get("evidence_quote") or ""))
    return normalize_ws(" ".join(parts))


def _quote_in(quote: str, haystack: str) -> bool:
    needle = normalize_ws(quote)
    return bool(needle) and needle in normalize_ws(haystack)


def _find_cycle(edges: list[tuple[str, str]]) -> list[tuple[str, str]]:
    graph = defaultdict(list)
    for source, target in edges:
        graph[source].append(target)
    color: dict[str, int] = {}
    stack: list[str] = []
    found: list[tuple[str, str]] = []

    def visit(node: str) -> bool:
        color[node] = 1
        stack.append(node)
        for nxt in graph.get(node, []):
            if color.get(nxt) == 1:
                index = stack.index(nxt)
                cycle = stack[index:] + [nxt]
                found.extend(zip(cycle, cycle[1:]))
                return True
            if color.get(nxt, 0) == 0 and visit(nxt):
                return True
        stack.pop()
        color[node] = 2
        return False

    for node in list(graph):
        if color.get(node, 0) == 0 and visit(node):
            break
    return found


def validate_relations(
    inputs: list[dict],
    outputs: list[dict],
    node_index: dict[str, dict],
) -> dict:
    """Validate and conservatively downgrade relation decisions.

    ``inputs`` are KFC-0.1 prerequisite rows. The returned ``outputs`` are the
    consumable asset rows (cycle edges and invalid accepts downgraded).
    """
    errors: list[str] = []
    by_id: dict[str, dict] = {}
    duplicates: list[str] = []
    for row in outputs:
        rid = str(row.get("relation_id") or "")
        if rid in by_id:
            duplicates.append(rid)
            continue
        by_id[rid] = dict(row)
    if duplicates:
        errors.append(f"duplicate output relation_id: {duplicates[:5]}")

    adjusted: list[dict] = []
    for source in inputs:
        rid = str(source["relation_id"])
        row = by_id.pop(rid, None)
        if row is None:
            row = {
                "relation_id": rid,
                "source_node_id": source["source_node_id"],
                "target_node_id": source["target_node_id"],
                "original_relation_type": "prerequisite",
                "decision": "unresolved",
                "suggested_relation_type": "none",
                "direction": "not_applicable",
                "rule_ids": ["KR-1"],
                "reason": "missing model output",
                "evidence_quote": "",
                "confidence_level": "low",
                "abstain": True,
            }
            errors.append(f"missing model output: {rid}")
        decision = str(row.get("decision") or "")
        if decision not in RELATION_DECISIONS:
            errors.append(f"invalid decision {decision!r} for {rid}")
            decision = "needs_review"
        confidence = str(row.get("confidence_level") or "low")
        if confidence not in CONFIDENCE:
            errors.append(f"invalid confidence {confidence!r} for {rid}")
            confidence = "low"
        rule_ids = [str(x) for x in (row.get("rule_ids") or [])]
        if not rule_ids:
            errors.append(f"empty rule_ids for {rid}")
        reason = str(row.get("reason") or "").strip()
        quote = str(row.get("evidence_quote") or "")
        evidence_ok = _quote_in(quote, _evidence_text(source))
        node_ok = (
            source["source_node_id"] in node_index
            and source["target_node_id"] in node_index
        )
        semantic_derived = str(source.get("evidence_level")) != "source_evidence"
        if not node_ok:
            decision = "unresolved"
            reason = (reason + "; " if reason else "") + "node missing from KFC-0.1"
            errors.append(f"node missing for {rid}")
        if semantic_derived and decision == "rule_accepted_prerequisite":
            decision = "needs_review"
            reason += "; semantic_derived cannot be prerequisite"
            errors.append(f"semantic_derived accepted as prerequisite: {rid}")
        if decision in {"rule_accepted_prerequisite", "rule_accepted_related"}:
            if not quote or not evidence_ok:
                decision = "needs_review"
                reason += "; evidence quote missing or not verbatim"
                errors.append(f"evidence quote not verifiable: {rid}")
            if confidence == "low":
                decision = "needs_review"
                reason += "; low confidence cannot be accepted"
                errors.append(f"low confidence accepted: {rid}")
        if decision == "rule_accepted_prerequisite":
            if str(row.get("direction") or "") != "source_is_prerequisite_of_target":
                decision = "needs_review"
                reason += "; direction must be source_is_prerequisite_of_target"
                errors.append(f"accepted prerequisite with wrong direction: {rid}")
            if str(row.get("suggested_relation_type") or "") != "prerequisite":
                decision = "needs_review"
                reason += "; suggested type must be prerequisite"
                errors.append(f"accepted prerequisite with wrong suggested type: {rid}")
        if decision == "rule_accepted_related":
            if str(row.get("suggested_relation_type") or "") != "related":
                decision = "needs_review"
                reason += "; accepted related must suggest related"
                errors.append(f"accepted related with wrong suggested type: {rid}")
        if row.get("abstain") and decision.startswith("rule_accepted"):
            decision = "needs_review"
            reason += "; abstain cannot be accepted"
            errors.append(f"abstain accepted: {rid}")
        adjusted.append(
            {
                "relation_id": rid,
                "source_node_id": source["source_node_id"],
                "target_node_id": source["target_node_id"],
                "original_relation_type": "prerequisite",
                "decision": decision,
                "suggested_relation_type": str(row.get("suggested_relation_type") or "none"),
                "direction": str(row.get("direction") or "not_applicable"),
                "rule_ids": rule_ids,
                "reason": reason,
                "evidence_quote": quote,
                "confidence_level": confidence,
                "abstain": bool(row.get("abstain", False)),
                "evidence_level": source.get("evidence_level"),
                "path_eligible": False,
            }
        )
    for rid in by_id:
        errors.append(f"output without matching input: {rid}")

    # DAG validation over accepted prerequisite edges (source -> target).
    edges = [
        (row["source_node_id"], row["target_node_id"])
        for row in adjusted
        if row["decision"] == "rule_accepted_prerequisite"
    ]
    cycle_edges = set(_find_cycle(edges))
    if cycle_edges:
        for row in adjusted:
            if (row["source_node_id"], row["target_node_id"]) in cycle_edges:
                row["decision"] = "needs_review"
                row["reason"] = (row["reason"] + "; " if row["reason"] else "") + "cycle in accepted prerequisite graph"
                errors.append(f"cycle downgraded: {row['relation_id']}")

    for row in adjusted:
        row["path_eligible"] = bool(
            row["decision"] == "rule_accepted_prerequisite"
            and row["evidence_level"] == "source_evidence"
            and row["confidence_level"] in {"high", "medium"}
        )
    adjusted.sort(key=lambda row: row["relation_id"])
    decisions = Counter(row["decision"] for row in adjusted)
    missing = sum(1 for row in adjusted if row.get("reason") == "missing model output")
    return {
        "errors": errors,
        "outputs": adjusted,
        "decisions": dict(decisions),
        "missing_outputs": missing,
        "accepted_prerequisites": sum(
            1 for row in adjusted if row["decision"] == "rule_accepted_prerequisite"
        ),
        "path_eligible": sum(1 for row in adjusted if row["path_eligible"]),
        "cycle_edges": [list(edge) for edge in sorted(cycle_edges)],
        "ok": (
            missing == 0
            and not cycle_edges
            and not any(
                row["decision"] == "rule_accepted_prerequisite" and not row["path_eligible"]
                for row in adjusted
            )
        ),
    }


def validate_mappings(
    inputs: list[dict],
    outputs: list[dict],
    node_index: dict[str, dict],
) -> dict:
    """Validate and conservatively downgrade question-mapping rows."""
    errors: list[str] = []
    by_id = {str(row.get("question_id")): row for row in outputs}
    if len(by_id) != len(outputs):
        errors.append("duplicate question_id in output")
    adjusted: list[dict] = []
    for source in inputs:
        qid = str(source["question_id"])
        row = dict(by_id.pop(qid, {}) or {})
        if not row:
            errors.append(f"missing mapping output: {qid}")
            row = {
                "question_id": qid,
                "revision_id": source["revision_id"],
                "input_sha256": source["input_sha256"],
                "status": "invalid",
                "mappings": [],
                "reason": "missing model output",
                "abstain": True,
            }
        if str(row.get("revision_id") or "") != source["revision_id"]:
            errors.append(f"revision mismatch in output: {qid}")
            row["status"] = "invalid"
            row["mappings"] = []
            row["reason"] = "revision mismatch"
        if str(row.get("input_sha256") or "") != source["input_sha256"]:
            errors.append(f"input hash mismatch in output: {qid}")
            row["status"] = "invalid"
            row["mappings"] = []
            row["reason"] = "input hash mismatch"
        status = str(row.get("status") or "needs_review")
        if status not in MAPPING_STATUS:
            errors.append(f"invalid mapping status {status!r} for {qid}")
            status = "needs_review"
        candidates = set(source.get("candidate_node_ids") or [])
        valid_mappings = []
        role_order = []
        for mapping in row.get("mappings") or []:
            node_id = str(mapping.get("node_id") or "")
            role = str(mapping.get("role") or "")
            reason = str(mapping.get("reason") or "").strip()
            quote = str(mapping.get("evidence_quote") or "")
            confidence = str(mapping.get("confidence_level") or "low")
            rule_ids = [str(x) for x in (mapping.get("rule_ids") or [])]
            node = node_index.get(node_id)
            if node is None or node_id not in candidates:
                errors.append(f"unknown/candidate-miss node {node_id} for {qid}")
                continue
            if node.get("subject") != source.get("subject"):
                errors.append(f"subject mismatch {node_id} for {qid}")
                continue
            if role not in ROLES:
                errors.append(f"invalid role {role!r} for {qid}")
                continue
            if not reason or not rule_ids or confidence not in CONFIDENCE:
                errors.append(f"incomplete mapping fields for {qid}/{node_id}")
                continue
            if not _quote_in(quote, source.get("text") or ""):
                errors.append(f"evidence quote not in question text for {qid}/{node_id}")
                continue
            valid_mappings.append(
                {
                    "node_id": node_id,
                    "role": role,
                    "reason": reason,
                    "evidence_quote": quote,
                    "confidence_level": confidence,
                    "rule_ids": rule_ids,
                }
            )
            role_order.append(ROLE_INDEX[role])
        adjusted_valid = []
        if status == "no_match":
            if row.get("mappings"):
                errors.append(f"no_match with mappings: {qid}")
                status = "needs_review"
        if status == "rule_accepted":
            if not valid_mappings:
                status = "needs_review"
                errors.append(f"rule_accepted without valid mapping: {qid}")
            if role_order != sorted(role_order):
                errors.append(f"role order violated: {qid}")
                status = "needs_review"
            if sum(1 for m in valid_mappings if m["role"] == "primary") > 2:
                errors.append(f"more than 2 primary mappings: {qid}")
                status = "needs_review"
            if any(m["confidence_level"] == "low" for m in valid_mappings):
                status = "needs_review"
                errors.append(f"low confidence in accepted mapping: {qid}")
            if row.get("abstain"):
                status = "needs_review"
                errors.append(f"abstain accepted mapping: {qid}")
        if status == "needs_review":
            # Keep validated mappings for audit, but the row is not consumable.
            adjusted_valid = sorted(valid_mappings, key=lambda m: ROLE_INDEX[m["role"]])
        elif status == "rule_accepted":
            adjusted_valid = sorted(valid_mappings, key=lambda m: ROLE_INDEX[m["role"]])
        elif status == "invalid":
            adjusted_valid = []
        elif status == "no_match":
            adjusted_valid = []
        adjusted.append(
            {
                "question_id": qid,
                "revision_id": source["revision_id"],
                "subject": source.get("subject"),
                "input_sha256": source["input_sha256"],
                "status": status,
                "mappings": adjusted_valid,
                "reason": str(row.get("reason") or ""),
                "abstain": bool(row.get("abstain", False)),
            }
        )
    for qid in by_id:
        errors.append(f"output without matching input: {qid}")
    adjusted.sort(key=lambda row: row["question_id"])
    statuses = Counter(row["status"] for row in adjusted)
    roles = Counter(mapping["role"] for row in adjusted for mapping in row["mappings"])
    missing = sum(1 for row in adjusted if row.get("reason") == "missing model output")
    return {
        "errors": errors,
        "outputs": adjusted,
        "statuses": dict(statuses),
        "roles": dict(roles),
        "missing_outputs": missing,
        "accepted_questions": statuses.get("rule_accepted", 0),
        "mapped_questions": sum(1 for row in adjusted if row["mappings"]),
        "no_match": statuses.get("no_match", 0),
        "needs_review": statuses.get("needs_review", 0),
        "invalid": statuses.get("invalid", 0),
        "ok": missing == 0,
    }
