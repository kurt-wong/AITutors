"""Admission must attach both identity stages to the formal aggregate."""
from __future__ import annotations

import json
from pathlib import Path

import pytest

from question_core.contracts.v1 import (
    canonical_question_fingerprint,
    occurrence_fingerprint,
)
from strict_adapter.admission import admit
from strict_adapter.extract import load_source_lines
from strict_adapter.mapper import MappingContext, map_all

RUN = Path(r"D:\Project\AITutors\Question Core\runs\grade10_exam_import_01\arch_batch\g10-化学-00131f1bc7002b")
MANIFEST = RUN / "manifest.json"
SOURCE_MD = RUN / "source.md"

pytestmark = pytest.mark.skipif(
    not MANIFEST.is_file() or not SOURCE_MD.is_file(),
    reason="sealed admission fixture not found",
)


def _ctx() -> MappingContext:
    manifest = json.loads(MANIFEST.read_text(encoding="utf-8"))
    lines = load_source_lines(str(SOURCE_MD))
    return MappingContext(
        lines=lines,
        manifest=manifest,
        manifest_path=str(MANIFEST),
        manifest_name=MANIFEST.name,
        source_md_path=str(SOURCE_MD),
        source_md_name=SOURCE_MD.name,
        source_pdf_name="source.pdf",
        annotated_md_name="annotated.md",
        manifest_sha="a" * 64,
        source_md_sha="b" * 64,
        source_pdf_sha="c" * 64,
        annotated_md_sha="d" * 64,
        manifest_bytes=1,
        source_md_bytes=1,
        source_pdf_bytes=1,
        annotated_md_bytes=1,
        image_by_line={},
        paper_id=RUN.name,
        subject="化学",
        run_id="identity-admission-test",
    )


def test_admission_populates_question_and_occurrence_fingerprints():
    ctx = _ctx()
    mappings = map_all(ctx)
    assert mappings
    result = admit(mappings[0], ctx)
    assert result.admitted
    identity = result.aggregate.identity
    instance = result.aggregate.instances[0]
    assert identity.content_fingerprint == canonical_question_fingerprint(
        result.aggregate.revisions[0].content
    )
    assert instance.occurrence_fingerprint == occurrence_fingerprint(
        question_id=identity.question_id,
        source_document_id=instance.source_document_id,
        paper_segment_id=instance.paper_segment_id,
        section=instance.section,
        question_numbers=instance.question_numbers,
        ordinal=instance.ordinal,
    )
