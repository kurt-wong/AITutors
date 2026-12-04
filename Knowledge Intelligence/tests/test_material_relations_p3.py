"""P3 cross-page relation tests: positive pairs, version isolation, negatives."""
from __future__ import annotations

import os
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "Knowledge Intelligence"))

from Retrieval import material_library as ml  # noqa: E402
from Retrieval import material_relations as mr  # noqa: E402
from Retrieval.contracts import RetrievalRequest  # noqa: E402
from Retrieval.service import retrieve  # noqa: E402

pytestmark = pytest.mark.skipif(
    not os.environ.get("LEARNING_MATERIAL_DB_URL"),
    reason="learning material DB not configured",
)

ACCEPTED = [
    ("lm-25ba1dd77b522d00", "tmu-7b522d00-p007-u00", "tmu-7b522d00-p008-u00", "3", 7, 8),
    ("lm-25ba1dd77b522d00", "tmu-7b522d00-p008-u00", "tmu-7b522d00-p009-u00", "4", 8, 9),
    ("lm-25ba1dd77b522d00", "tmu-7b522d00-p010-u00", "tmu-7b522d00-p011-u00", "1", 10, 11),
    ("lm-25ba1dd77b522d00", "tmu-7b522d00-p011-u00", "tmu-7b522d00-p013-u00", "2", 11, 13),
    ("lm-b08713dfba0842f2", "tmu-ba0842f2-p003-u00", "tmu-ba0842f2-p004-u00", "1", 3, 4),
    ("lm-b08713dfba0842f2", "tmu-ba0842f2-p005-u00", "tmu-ba0842f2-p006-u00", "3", 5, 6),
    ("lm-b08713dfba0842f2", "tmu-ba0842f2-p006-u00", "tmu-ba0842f2-p007-u00", "4", 6, 7),
    ("lm-b08713dfba0842f2", "tmu-ba0842f2-p008-u00", "tmu-ba0842f2-p009-u00", "6", 8, 9),
    ("lm-b08713dfba0842f2", "tmu-ba0842f2-p009-u00", "tmu-ba0842f2-p010-u00", "7", 9, 10),
    ("lm-b08713dfba0842f2", "tmu-ba0842f2-p011-u00", "tmu-ba0842f2-p012-u00", "1", 11, 12),
]


def _rows() -> list[dict]:
    with ml.connect() as c:
        with c.cursor() as cur:
            cur.execute("""
                select material_id,question_unit_id,answer_unit_id,question_number,
                       question_page,answer_page,relation_status,confidence,chapter
                from learning_materials.material_unit_relation
                order by material_id,question_page,question_unit_id
            """)
            cols = [d[0] for d in cur.description]
            return [dict(zip(cols, r)) for r in cur.fetchall()]


@pytest.mark.parametrize("material,q,a,number,qp,ap", ACCEPTED)
def test_accepted_cross_page_pair(material, q, a, number, qp, ap):
    rows = [r for r in _rows() if r["material_id"] == material
            and r["question_unit_id"] == q and r["answer_unit_id"] == a]
    assert len(rows) == 1
    row = rows[0]
    assert row["relation_status"] == "accepted"
    assert row["question_number"] == number
    assert row["question_page"] == qp
    assert row["answer_page"] == ap
    assert ap > qp
    assert row["confidence"] >= 0.5
    assert row["chapter"]


def test_same_page_answer_is_not_a_cross_page_relation():
    rows = _rows()
    assert not any(r["question_unit_id"] == "tmu-7b522d00-p005-u00" for r in rows)


def test_missing_number_is_not_forced():
    rows = _rows()
    assert not any(r["question_unit_id"] == "tmu-7ca5d9ee-p22-u024" for r in rows)


def test_versions_are_not_mixed():
    rows = _rows()
    for r in rows:
        assert r["material_id"] in {"lm-25ba1dd77b522d00", "lm-b08713dfba0842f2"}
    assert any(r["material_id"] == "lm-25ba1dd77b522d00" for r in rows)
    assert any(r["material_id"] == "lm-b08713dfba0842f2" for r in rows)


def test_repeated_number_only_links_the_open_example():
    rows = _rows()
    new_edition = [r for r in rows if r["material_id"] == "lm-25ba1dd77b522d00"]
    # 例1 appears on p5 with its answer and again on p10; only p10 is open.
    assert not any(r["question_unit_id"] == "tmu-7b522d00-p005-u00" for r in new_edition)
    assert any(r["question_unit_id"] == "tmu-7b522d00-p010-u00" for r in new_edition)


def test_ocr_units_have_no_relations():
    rows = _rows()
    assert not any(r["material_id"] == "lm-425bfc002d693273" for r in rows)


def test_relation_endpoints_exist_and_are_trusted():
    units = {u["unit_id"]: u for u in ml.iter_units()}
    for r in _rows():
        q = units[r["question_unit_id"]]
        a = units[r["answer_unit_id"]]
        assert q["material_id"] == r["material_id"] == a["material_id"]
        assert q["quality_status"] in {"accepted", "ocr_auto_accepted", "ocr_human_verified"}
        assert a["quality_status"] in {"accepted", "ocr_auto_accepted", "ocr_human_verified"}


def test_retrieval_joins_question_and_answer_pages():
    res = retrieve(RetrievalRequest(
        query="回旋加速器的工作原理", subject="物理",
        source_types=("teaching_material",), top_k=5,
    ))
    ids = {h.source_id for h in res.hits}
    assert "tmu-7b522d00-p010-u00" in ids
    related = [h for h in res.hits if h.source_id == "tmu-7b522d00-p011-u00"]
    assert related, "the answer page should be joined to the question"
    hit = related[0]
    assert hit.metadata["related_via"]["question_page"] == 10
    assert hit.metadata["pdf_page_start"] == 11
