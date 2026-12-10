"""Canonical identity for logical questions and source occurrences.

Question identity is intentionally independent of the source document, paper
segment, printed number and source PDF hash.  Occurrence identity is the
opposite: it exists to make an appearance in one source idempotent.

The question fingerprint is a conservative exact-content fingerprint.  It
returns ``None`` when identity cannot be established safely (for example an
image without a content hash), which makes the importer keep a new Question
instead of merging on incomplete evidence.
"""
from __future__ import annotations

import hashlib
import json
import re
import unicodedata
from typing import Any

from .idempotency import normalize_section_label
from .content import (
    Asset,
    ChemicalBlock,
    ImageBlock,
    MaterialRef,
    MathBlock,
    QuestionContent,
    TableBlock,
    TextBlock,
)

QUESTION_FINGERPRINT_VERSION = 1
OCCURRENCE_FINGERPRINT_VERSION = 1


class QuestionIdentityUnavailable(ValueError):
    """The content cannot be fingerprinted without risking a false merge."""


def _text(value: str | None) -> str:
    if not value:
        return ""
    value = unicodedata.normalize("NFKC", str(value))
    return re.sub(r"\s+", " ", value).strip()


def _block(block: Any, materials: dict[str, int], assets: dict[str, dict]) -> Any:
    if isinstance(block, TextBlock):
        return {"kind": "text", "text": _text(block.text)}
    if isinstance(block, MathBlock):
        return {
            "kind": "math",
            "latex": unicodedata.normalize("NFKC", block.latex).strip(),
            "display": bool(block.display),
        }
    if isinstance(block, ChemicalBlock):
        return {
            "kind": "chemical",
            "formula": unicodedata.normalize("NFKC", block.formula).strip(),
            "notation": block.notation,
        }
    if isinstance(block, ImageBlock):
        asset = assets.get(block.asset_id)
        if asset is None:
            raise QuestionIdentityUnavailable(
                f"image block references unknown asset {block.asset_id!r}"
            )
        return {"kind": "image", "asset": asset}
    if isinstance(block, TableBlock):
        return {
            "kind": "table",
            "n_rows": block.n_rows,
            "n_cols": block.n_cols,
            "caption": _text(block.caption),
            "cells": [
                {
                    "row": cell.row_index,
                    "col": cell.col_index,
                    "rowspan": cell.rowspan,
                    "colspan": cell.colspan,
                    "header": bool(cell.is_header),
                    "content": _text(cell.content),
                }
                for cell in block.cells
            ],
        }
    if isinstance(block, MaterialRef):
        index = materials.get(block.material_id)
        if index is None:
            raise QuestionIdentityUnavailable(
                f"material reference points outside the material list: {block.material_id!r}"
            )
        return {"kind": "material", "material": index}
    raise QuestionIdentityUnavailable(f"unsupported content block: {type(block).__name__}")


def _asset_identity(asset: Asset) -> dict | None:
    # Answer images are answer-side provenance, not question semantics.
    if asset.asset_role == "answer_image":
        return None
    if not asset.content_hash:
        raise QuestionIdentityUnavailable(
            f"asset {asset.asset_id!r} has no content hash"
        )
    return {
        "role": asset.asset_role,
        "mime": asset.mime_type,
        "hash": asset.content_hash,
        "width": asset.width,
        "height": asset.height,
    }


def canonical_question_fingerprint(content: QuestionContent) -> str | None:
    """Return a source-independent logical-question fingerprint.

    The canonical form includes the question structure and all semantic
    content blocks.  It deliberately excludes line ranges, printed numbers,
    local ids, source labels, asset paths/pages and answer/explanation blocks.
    """
    try:
        materials = {material.material_id: i for i, material in enumerate(content.materials)}
        assets: dict[str, dict] = {}
        for asset in content.assets:
            identity = _asset_identity(asset)
            if identity is not None:
                assets[asset.asset_id] = identity

        body_ids = {body.local_id: i for i, body in enumerate(content.bodies)}
        bodies = []
        for body in content.bodies:
            parent = None
            if body.parent_question_ref:
                parent = body_ids.get(body.parent_question_ref)
                if parent is None:
                    raise QuestionIdentityUnavailable(
                        f"body {body.local_id!r} has an unknown parent reference"
                    )
            subs = []
            for sub in body.sub_question_ids:
                index = body_ids.get(sub)
                if index is None:
                    raise QuestionIdentityUnavailable(
                        f"body {body.local_id!r} references an unknown sub-question"
                    )
                subs.append(index)
            bodies.append({
                "question_type": body.question_type.value
                if hasattr(body.question_type, "value") else str(body.question_type),
                "unit_type": body.unit_type.value
                if hasattr(body.unit_type, "value") else str(body.unit_type),
                "stem": [_block(block, materials, assets) for block in body.stem_blocks],
                "options": [
                    {
                        "label": option.label,
                        "blocks": [_block(block, materials, assets) for block in option.blocks],
                    }
                    for option in body.options
                ],
                "materials": [materials.get(mid) for mid in body.material_ids],
                "parent": parent,
                "subs": subs,
            })

        material_rows = []
        for material in content.materials:
            material_rows.append({
                "title": _text(material.title),
                "blocks": [_block(block, materials, assets) for block in material.blocks],
            })

        # Assets are deduplicated by their semantic identity; answer-side
        # artifacts are already excluded.
        asset_rows = sorted(
            assets.values(),
            key=lambda item: json.dumps(item, sort_keys=True, ensure_ascii=False),
        )
        canonical = {
            "version": QUESTION_FINGERPRINT_VERSION,
            "bodies": bodies,
            "materials": material_rows,
            "assets": asset_rows,
        }
        blob = json.dumps(canonical, sort_keys=True, separators=(",", ":"), ensure_ascii=False)
        return "qf1_" + hashlib.sha256(blob.encode("utf-8")).hexdigest()
    except QuestionIdentityUnavailable:
        return None


def occurrence_fingerprint(
    *,
    question_id: object,
    source_document_id: str,
    paper_segment_id: str | None,
    section: str | None,
    question_numbers: tuple[int, ...],
    ordinal: int,
) -> str:
    """Stable identity of one source appearance of one Question.

    The question id is included because the same physical slot can be a
    different logical question after a content correction; the source and
    position still prevent the same appearance from being inserted twice.
    """
    payload = {
        "version": OCCURRENCE_FINGERPRINT_VERSION,
        "question_id": str(question_id),
        "source_document_id": str(source_document_id),
        "paper_segment_id": str(paper_segment_id or source_document_id),
        "section": normalize_section_label(section),
        "question_numbers": list(question_numbers),
        "ordinal": int(ordinal),
    }
    blob = json.dumps(payload, sort_keys=True, separators=(",", ":"), ensure_ascii=False)
    return "of1_" + hashlib.sha256(blob.encode("utf-8")).hexdigest()
