"""Deterministic validation for anchored-evidence v0.3 increments."""

from __future__ import annotations

from collections import Counter, defaultdict

from .anchors import anchor_by_id, quote_from_anchor, validate_anchor_ids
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


def validate_kr_v03(
    targets: list[dict],
    outputs: list[dict],
    node_index: dict[str, dict],
    prior_accepted_edges: list[tuple[str, str]],
) -> dict:
    errors: list[str] = []
    by_id = {str(row.get("relation_id")): row for row in outputs}
    adjusted: list[dict] = []
    for target in targets:
        rid = str(target["relation_id"])
        row = by_id.pop(rid, None) or {}
        decision = str(row.get("decision") or "needs_review")
        if decision not in RELATION_DECISIONS:
            errors.append(f"invalid decision {decision!r} for {rid}")
            decision = "needs_review"
        anchors = target["anchors"]
        anchor_ids = [str(x) for x in (row.get("evidence_anchor_ids") or [])]
        anchor_errors = validate_anchor_ids(anchors, anchor_ids)
        errors.extend(f"{rid}: {error}" for error in anchor_errors)
        quote = ""
        anchor_meta = None
        if anchor_ids and not anchor_errors:
            quote, anchor_meta = quote_from_anchor(anchors, anchor_ids[0])
        confidence = str(row.get("confidence_level") or "low")
        if confidence not in CONFIDENCE:
            errors.append(f"invalid confidence for {rid}")
            confidence = "low"
        rule_ids = [str(x) for x in (row.get("rule_ids") or [])]
        if not rule_ids:
            errors.append(f"empty rule_ids for {rid}")
        reason = str(row.get("reason") or "").strip()
        if decision in {"rule_accepted_prerequisite", "rule_accepted_related"}:
            if not anchor_ids or anchor_errors:
                decision = "needs_review"
                reason += "; no verbatim anchor selected"
                errors.append(f"accepted without anchor: {rid}")
            if confidence == "low":
                decision = "needs_review"
                reason += "; low confidence"
                errors.append(f"low confidence accepted: {rid}")
        if decision == "rule_accepted_prerequisite":
            if str(row.get("direction") or "") != "source_is_prerequisite_of_target":
                decision = "needs_review"
                reason += "; wrong direction"
                errors.append(f"wrong direction: {rid}")
            if str(row.get("suggested_relation_type") or "") != "prerequisite":
                decision = "needs_review"
                reason += "; wrong suggested type"
                errors.append(f"wrong suggested type: {rid}")
            if str(target.get("evidence_level")) != "source_evidence":
                decision = "needs_review"
                reason += "; not source evidence"
                errors.append(f"non-source evidence accepted: {rid}")
        if row.get("abstain") and decision.startswith("rule_accepted"):
            decision = "needs_review"
            reason += "; abstain cannot be accepted"
            errors.append(f"abstain accepted: {rid}")
        adjusted.append(
            {
                "relation_id": rid,
                "source_node_id": target["source_node_id"],
                "target_node_id": target["target_node_id"],
                "original_relation_type": "prerequisite",
                "prior_status": target.get("prior_status"),
                "decision": decision,
                "suggested_relation_type": str(row.get("suggested_relation_type") or "none"),
                "direction": str(row.get("direction") or "not_applicable"),
                "rule_ids": rule_ids,
                "reason": reason,
                "evidence_anchor_ids": anchor_ids,
                "evidence_quote": quote,
                "evidence_offsets": (
                    {"start": anchor_meta["start"], "end": anchor_meta["end"]}
                    if anchor_meta
                    else None
                ),
                "evidence_verified": bool(quote) and quote == (anchor_meta or {}).get("text"),
                "confidence_level": confidence,
                "abstain": bool(row.get("abstain", False)),
                "evidence_level": target.get("evidence_level"),
                "path_eligible": False,
            }
        )

    # Union DAG with already accepted v0.2 prerequisite edges.
    edges = list(prior_accepted_edges) + [
        (row["source_node_id"], row["target_node_id"])
        for row in adjusted
        if row["decision"] == "rule_accepted_prerequisite"
    ]
    cycle_edges = set(_find_cycle(edges))
    if cycle_edges:
        for row in adjusted:
            if (row["source_node_id"], row["target_node_id"]) in cycle_edges:
                row["decision"] = "needs_review"
                row["reason"] += "; cycle with accepted graph"
                errors.append(f"cycle downgraded: {row['relation_id']}")
    for row in adjusted:
        row["path_eligible"] = bool(
            row["decision"] == "rule_accepted_prerequisite"
            and row["evidence_verified"]
            and row["confidence_level"] in {"high", "medium"}
        )
    adjusted.sort(key=lambda row: row["relation_id"])
    return {
        "errors": errors,
        "outputs": adjusted,
        "decisions": dict(Counter(row["decision"] for row in adjusted)),
        "accepted_prerequisites": sum(1 for row in adjusted if row["decision"] == "rule_accepted_prerequisite"),
        "path_eligible": sum(1 for row in adjusted if row["path_eligible"]),
        "cycle_edges": [list(edge) for edge in sorted(cycle_edges)],
        "all_anchored": all(row["evidence_verified"] for row in adjusted if row["decision"].startswith("rule_accepted")),
    }


def validate_qkm_v03(
    targets: list[dict],
    outputs: list[dict],
    node_index: dict[str, dict],
) -> dict:
    errors: list[str] = []
    by_id = {str(row.get("question_id")): row for row in outputs}
    adjusted: list[dict] = []
    for target in targets:
        qid = str(target["question_id"])
        row = dict(by_id.pop(qid, {}) or {})
        status = str(row.get("status") or "needs_review")
        if status not in MAPPING_STATUS:
            errors.append(f"invalid status for {qid}")
            status = "needs_review"
        if str(row.get("revision_id") or "") != target["revision_id"]:
            errors.append(f"revision mismatch {qid}")
            status = "invalid"
        if str(row.get("input_sha256") or "") != target["input_sha256"]:
            errors.append(f"input hash mismatch {qid}")
            status = "invalid"
        anchors = target["anchors"]
        candidates = set(target["candidate_node_ids"])
        valid = []
        role_order = []
        for mapping in row.get("mappings") or []:
            node_id = str(mapping.get("node_id") or "")
            role = str(mapping.get("role") or "")
            anchor_ids = [str(x) for x in (mapping.get("evidence_anchor_ids") or [])]
            reason = str(mapping.get("reason") or "").strip()
            confidence = str(mapping.get("confidence_level") or "low")
            rule_ids = [str(x) for x in (mapping.get("rule_ids") or [])]
            node = node_index.get(node_id)
            if node is None or node_id not in candidates:
                errors.append(f"node not in candidates {qid}/{node_id}")
                continue
            if node.get("subject") != target.get("subject"):
                errors.append(f"subject mismatch {qid}/{node_id}")
                continue
            if role not in ROLES:
                errors.append(f"bad role {qid}/{node_id}")
                continue
            anchor_errors = validate_anchor_ids(anchors, anchor_ids)
            if anchor_errors or not anchor_ids:
                errors.extend(f"{qid}/{node_id}: {error}" for error in anchor_errors)
                errors.append(f"no anchor for {qid}/{node_id}")
                continue
            quote, anchor_meta = quote_from_anchor(anchors, anchor_ids[0])
            if not reason or not rule_ids or confidence not in CONFIDENCE:
                errors.append(f"incomplete mapping {qid}/{node_id}")
                continue
            valid.append(
                {
                    "node_id": node_id,
                    "role": role,
                    "reason": reason,
                    "evidence_anchor_ids": anchor_ids,
                    "evidence_quote": quote,
                    "evidence_offsets": {"start": anchor_meta["start"], "end": anchor_meta["end"]},
                    "confidence_level": confidence,
                    "rule_ids": rule_ids,
                }
            )
            role_order.append(ROLE_INDEX[role])
        if status == "rule_accepted":
            if not valid:
                status = "needs_review"
                errors.append(f"accepted without valid mapping {qid}")
            if role_order != sorted(role_order):
                status = "needs_review"
                errors.append(f"role order violation {qid}")
            if sum(1 for mapping in valid if mapping["role"] == "primary") > 2:
                status = "needs_review"
                errors.append(f">2 primary {qid}")
            if any(mapping["confidence_level"] == "low" for mapping in valid):
                status = "needs_review"
                errors.append(f"low confidence accepted {qid}")
            if row.get("abstain"):
                status = "needs_review"
                errors.append(f"abstain accepted {qid}")
        if status == "no_match" and row.get("mappings"):
            status = "needs_review"
            errors.append(f"no_match with mappings {qid}")
        if status == "invalid":
            valid = []
        elif status in {"rule_accepted", "needs_review"}:
            valid = sorted(valid, key=lambda mapping: ROLE_INDEX[mapping["role"]])
        else:
            valid = []
        adjusted.append(
            {
                "question_id": qid,
                "revision_id": target["revision_id"],
                "subject": target.get("subject"),
                "prior_status": target.get("prior_status"),
                "input_sha256": target["input_sha256"],
                "status": status,
                "mappings": valid,
                "reason": str(row.get("reason") or ""),
                "abstain": bool(row.get("abstain", False)),
                "evidence_verified": all(mapping["evidence_quote"] for mapping in valid) if valid else False,
            }
        )
    adjusted.sort(key=lambda row: row["question_id"])
    statuses = Counter(row["status"] for row in adjusted)
    roles = Counter(mapping["role"] for row in adjusted for mapping in row["mappings"])
    return {
        "errors": errors,
        "outputs": adjusted,
        "statuses": dict(statuses),
        "roles": dict(roles),
        "accepted_questions": statuses.get("rule_accepted", 0),
        "no_match": statuses.get("no_match", 0),
        "needs_review": statuses.get("needs_review", 0),
        "invalid": statuses.get("invalid", 0),
        "mapped_questions": sum(1 for row in adjusted if row["mappings"]),
        "all_anchored": all(
            mapping["evidence_quote"]
            for row in adjusted
            for mapping in row["mappings"]
        ),
    }
