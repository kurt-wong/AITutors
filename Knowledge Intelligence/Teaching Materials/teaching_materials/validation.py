"""Deterministic validation for the minimal Teaching Materials catalogue."""

from __future__ import annotations

import hashlib
from pathlib import Path

from .materials import MATERIAL_TYPES, unit_hash


def _sha(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1 << 20), b""):
            digest.update(chunk)
    return digest.hexdigest()


def validate_catalog(
    *,
    root: Path,
    source: dict,
    pages: list[dict],
    units: list[dict],
    assets: list[dict],
    bindings: list[dict],
    nodes: dict[str, dict],
) -> dict:
    errors: list[str] = []
    warnings: list[str] = []

    pdf_path = Path(source["source_path"])
    if not pdf_path.is_absolute():
        pdf_path = root / pdf_path
    if not pdf_path.is_file():
        errors.append("source PDF missing")
    elif _sha(pdf_path) != source["pdf_sha256"]:
        errors.append("source PDF hash mismatch")

    page_by_no = {page["pdf_page"]: page for page in pages}
    if [page["pdf_page"] for page in pages] != list(
        range(source["pdf_page_start"], source["pdf_page_end"] + 1)
    ):
        errors.append("page coverage does not match selected source range")

    asset_by_id = {asset["asset_id"]: asset for asset in assets}
    for asset in assets:
        path = root / asset["path"]
        if not path.is_file():
            errors.append(f"asset missing: {asset['asset_id']}")
        elif _sha(path) != asset["sha256"]:
            errors.append(f"asset hash mismatch: {asset['asset_id']}")
        if not (source["pdf_page_start"] <= asset["pdf_page"] <= source["pdf_page_end"]):
            errors.append(f"asset page outside source: {asset['asset_id']}")
        if asset.get("source_document_id") != source["source_document_id"]:
            errors.append(f"asset source mismatch: {asset['asset_id']}")

    unit_by_id = {unit["unit_id"]: unit for unit in units}
    for unit in units:
        if unit["source_document_id"] != source["source_document_id"]:
            errors.append(f"unit source mismatch: {unit['unit_id']}")
        if not (
            source["pdf_page_start"]
            <= unit["pdf_page_start"]
            <= unit["pdf_page_end"]
            <= source["pdf_page_end"]
        ):
            errors.append(f"unit page outside source: {unit['unit_id']}")
        if unit["material_type"] not in MATERIAL_TYPES:
            errors.append(f"bad material type: {unit['unit_id']}")
        if not unit.get("text", "").strip():
            errors.append(f"empty unit text: {unit['unit_id']}")
        if not unit.get("line_refs"):
            errors.append(f"unit has no source lines: {unit['unit_id']}")
        for ref in unit.get("line_refs") or []:
            page = page_by_no.get(ref["page"])
            if page is None:
                errors.append(f"unit line references missing page: {unit['unit_id']}")
                continue
            if not any(line["line_id"] == ref["line_id"] for line in page["lines"]):
                errors.append(f"unit line not found: {unit['unit_id']}/{ref['line_id']}")
            if not (0 <= ref["bbox"][0] <= ref["bbox"][2] <= page["width"]):
                errors.append(f"unit bbox x outside page: {unit['unit_id']}")
            if not (0 <= ref["bbox"][1] <= ref["bbox"][3] <= page["height"]):
                errors.append(f"unit bbox y outside page: {unit['unit_id']}")
        if unit["material_type"] in {"image", "table"} and not unit.get("asset_ids"):
            errors.append(f"{unit['material_type']} unit has no asset: {unit['unit_id']}")
        if unit.get("example_unit_id") and unit["example_unit_id"] not in unit_by_id:
            errors.append(f"missing example link: {unit['unit_id']}")
        if unit.get("solution_unit_ids"):
            for solution_id in unit["solution_unit_ids"]:
                if solution_id not in unit_by_id:
                    errors.append(f"missing solution link: {unit['unit_id']}")
        for asset_id in unit.get("asset_ids") or []:
            if asset_id not in asset_by_id:
                errors.append(f"unit references unknown asset: {unit['unit_id']}")

    binding_ids = set()
    for binding in bindings:
        if binding["binding_id"] in binding_ids:
            errors.append(f"duplicate binding: {binding['binding_id']}")
        binding_ids.add(binding["binding_id"])
        unit = unit_by_id.get(binding["unit_id"])
        if unit is None:
            errors.append(f"binding unit missing: {binding['binding_id']}")
            continue
        if binding.get("input_hash") != unit_hash(unit):
            errors.append(f"binding unit hash mismatch: {binding['binding_id']}")
        if binding["status"] not in {"accepted", "needs_review", "candidate"}:
            errors.append(f"bad binding status: {binding['binding_id']}")
        node_ids = binding.get("node_ids") or []
        for node_id in node_ids:
            node = nodes.get(node_id)
            if node is None:
                errors.append(f"unknown KFC node: {binding['binding_id']}/{node_id}")
            elif node.get("subject") != unit.get("subject"):
                errors.append(f"KFC subject mismatch: {binding['binding_id']}/{node_id}")
        if binding["status"] == "accepted":
            if not node_ids:
                errors.append(f"accepted binding without node: {binding['binding_id']}")
            evidence = binding.get("evidence") or {}
            quote = evidence.get("quote") or ""
            if not quote:
                errors.append(f"accepted binding without evidence: {binding['binding_id']}")
            elif quote not in unit["text"]:
                errors.append(f"binding quote not in unit: {binding['binding_id']}")
            if binding.get("confidence_level") not in {"high", "medium"}:
                errors.append(f"accepted binding with low confidence: {binding['binding_id']}")
            if evidence.get("anchor_id") not in [anchor["anchor_id"] for anchor in binding.get("anchors") or []]:
                errors.append(f"binding anchor unknown: {binding['binding_id']}")

    return {
        "ok": not errors,
        "errors": errors,
        "warnings": warnings,
        "source_document_id": source["source_document_id"],
        "page_count": len(pages),
        "unit_count": len(units),
        "unit_types": {
            material_type: sum(1 for unit in units if unit["material_type"] == material_type)
            for material_type in MATERIAL_TYPES
        },
        "asset_count": len(assets),
        "binding_count": len(bindings),
        "binding_statuses": {
            status: sum(1 for binding in bindings if binding["status"] == status)
            for status in ("accepted", "needs_review", "candidate")
        },
    }
