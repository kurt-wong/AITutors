"""P1 Learning Material Library storage and retrieval tests.

These tests require the local MinIO/PostgreSQL test stack and the derived index.
They skip when the material library is not configured.
"""
from __future__ import annotations

import os
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "Knowledge Intelligence"))

from Retrieval import material_library  # noqa: E402
from Retrieval.contracts import RetrievalRequest  # noqa: E402
from Retrieval.service import retrieve  # noqa: E402

pytestmark = pytest.mark.skipif(
    not os.environ.get("LEARNING_MATERIAL_DB_URL"),
    reason="learning material DB not configured",
)


def test_material_storage_counts_and_hash():
    assert material_library.available()
    m = material_library.material("lm-c0cc8bdd7ca5d9ee")
    assert m is not None
    assert m["file_hash"] == "c0cc8bdd7ca5d9ee90fafe76d0ee784cedb7d6809f88599f26c9282113b733da"
    assert m["bucket"] == "aitutors-learning-materials"
    assert m["object_key"].endswith("/original.pdf")
    units = [
        u for u in material_library.iter_units()
        if u["material_id"] == "lm-c0cc8bdd7ca5d9ee"
    ]
    assert len(units) == 27
    assert sum(1 for u in units if u["binding_status"] == "accepted") == 3
    assert sum(1 for u in units if u["binding_status"] == "needs_review") == 24
    assert sum(1 for u in units if u["quality_status"] == "accepted") == 3


def test_units_keep_page_and_unit_identity():
    units = {u["unit_id"]: u for u in material_library.iter_units()}
    assert units["tmu-7ca5d9ee-p07-u004"]["pdf_page_start"] == 7
    assert units["tmu-7ca5d9ee-p22-u024"]["pdf_page_start"] == 22
    assert units["tmu-7ca5d9ee-p22-u024"]["pdf_page_end"] == 22
    assert units["tmu-7ca5d9ee-p07-u004"]["chapter"] == "第一章 物质及其变化"


def test_retrieval_returns_material_title_page_and_page_identity():
    r = retrieve(RetrievalRequest(
        query="同素异形体是什么？", subject="化学",
        source_types=("teaching_material",), top_k=5,
    ))
    hit = next(h for h in r.hits if h.source_id == "tmu-7ca5d9ee-p07-u004")
    assert hit.metadata["material_title"].startswith("26版 化学 必刷题")
    assert hit.metadata["pdf_page_start"] == 7
    assert hit.subject == "化学"
    assert hit.eligible_for_generation is True


def test_example_page_is_retrievable_and_accepted():
    r = retrieve(RetrievalRequest(
        query="CuO NH3 反应 例题", subject="化学",
        source_types=("teaching_material",), top_k=5,
    ))
    hit = next(h for h in r.hits if h.source_id == "tmu-7ca5d9ee-p22-u024")
    assert hit.metadata["pdf_page_start"] == 22
    assert hit.eligible_for_generation is True


def test_needs_review_material_is_not_formal():
    r = retrieve(RetrievalRequest(
        query="氧化还原反应 特征 本质", subject="化学",
        source_types=("teaching_material",), top_k=5,
    ))
    assert all(h.eligible_for_generation for h in r.hits)
