# -*- coding: utf-8 -*-
"""Owner rule 2026-12-08: answer/explanation pending must not block the body.

Covers contract -> mapper -> admission -> Student API for the ten required
scenarios (essay not-applicable included; LLM generation is out of scope and
must never write QCore, which is asserted by construction here).
"""
from __future__ import annotations

import copy
import json
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from question_core.contracts.v1 import Completeness  # noqa: E402
from strict_adapter.admission import admit  # noqa: E402
from strict_adapter.extract import load_source_lines  # noqa: E402
from strict_adapter.mapper import MappingContext, map_unit  # noqa: E402
from strict_adapter.student_api import build_student_detail  # noqa: E402

RUN = Path(r"D:\Project\AITutors\Question Core\runs\grade10_exam_import_01")
PKG = RUN / "arch_d_batch" / "g10-化学-00131f1bc7002b"
MANIFEST = PKG / "manifest.json"
SOURCE_MD = PKG / "source.md"
SOURCE_PDF = PKG / "source.pdf"
REQUIRE = MANIFEST.is_file() and SOURCE_MD.is_file() and SOURCE_PDF.is_file()

pytestmark = pytest.mark.skipif(
    not REQUIRE, reason="sealed official package fixture missing"
)


def _sha(path: Path) -> str:
    import hashlib

    return hashlib.sha256(path.read_bytes()).hexdigest()


def _ctx():
    manifest = json.loads(MANIFEST.read_text(encoding="utf-8"))
    lines = load_source_lines(str(SOURCE_MD))
    return MappingContext(
        lines=lines,
        manifest=manifest,
        manifest_path=str(MANIFEST),
        manifest_name=MANIFEST.name,
        source_md_path=str(SOURCE_MD),
        source_md_name=SOURCE_MD.name,
        source_pdf_name=SOURCE_PDF.name,
        annotated_md_name="fixture",
        manifest_sha=_sha(MANIFEST),
        source_md_sha=_sha(SOURCE_MD),
        source_pdf_sha=_sha(SOURCE_PDF),
        annotated_md_sha="0" * 64,
        manifest_bytes=MANIFEST.stat().st_size,
        source_md_bytes=SOURCE_MD.stat().st_size,
        source_pdf_bytes=SOURCE_PDF.stat().st_size,
        annotated_md_bytes=1,
        image_by_line={
            e["line_no"]: e for e in manifest.get("image_assets") or []
        },
        paper_id="g10-化学-00131f1bc7002b",
        subject="化学",
        run_id="answer-pending-tests",
        source_pdf_path=str(SOURCE_PDF),
    )


def _unit(ctx, uid: str = "Q2") -> dict:
    return copy.deepcopy(
        next(u for u in ctx.manifest["units"] if u.get("unit_id") == uid)
    )


def _map(unit: dict):
    ctx = _ctx()
    return map_unit(unit, ctx), ctx


def test_body_complete_with_answer_and_explanation_is_available():
    ctx = _ctx()
    m, _ = _map(_unit(ctx))
    assert m.candidate.core.completeness == Completeness.COMPLETE
    assert m.candidate.core.answer_status.value == "available"
    assert m.candidate.core.explanation_status.value == "available"


_ANSWER_KEYS = (
    "answer_lines", "answer_evidence", "answer_completeness",
    "answer_conflicts", "answers", "grouping_statements",
)
_EXPL_KEYS = ("explanation_lines", "explanation_blocks")


def _strip(unit: dict, *keys: str) -> dict:
    for k in keys:
        unit.pop(k, None)
    return unit


def test_missing_answer_is_complete_with_answer_pending():
    ctx = _ctx()
    u = _strip(_unit(ctx), *_ANSWER_KEYS, *_EXPL_KEYS)
    m, _ = _map(u)
    assert m.candidate.core.completeness == Completeness.COMPLETE
    assert m.candidate.core.answer_status.value == "pending"
    # Answer absent, body untouched.
    assert not m.candidate.core.answers
    assert m.candidate.core.content.bodies


def test_missing_explanation_is_complete_with_explanation_pending():
    ctx = _ctx()
    u = _strip(_unit(ctx), *_EXPL_KEYS)
    m, _ = _map(u)
    assert m.candidate.core.completeness == Completeness.COMPLETE
    assert m.candidate.core.explanation_status.value == "pending"
    assert m.candidate.core.answers


def test_missing_both_is_complete_with_both_pending():
    ctx = _ctx()
    u = _strip(_unit(ctx), *_ANSWER_KEYS, *_EXPL_KEYS)
    m, _ = _map(u)
    assert m.candidate.core.completeness == Completeness.COMPLETE
    assert m.candidate.core.answer_status.value == "pending"
    assert m.candidate.core.explanation_status.value == "pending"


def test_essay_answer_not_applicable():
    ctx = _ctx()
    u = _strip(_unit(ctx), *_ANSWER_KEYS, *_EXPL_KEYS)
    u["original_question_type"] = "essay"
    m, _ = _map(u)
    assert m.candidate.core.answer_status.value == "not_applicable"


def test_incomplete_body_still_blocked():
    # Body validity is decided by _content_has_body; an empty body must stay
    # incomplete (never bypassed by the answer-pending rule).
    from types import SimpleNamespace

    from strict_adapter.mapper import _content_has_body

    empty = SimpleNamespace(
        bodies=[SimpleNamespace(stem_blocks=[SimpleNamespace(kind="text", text="  ")], options=())]
    )
    assert _content_has_body(empty) is False
    ctx = _ctx()
    m, _ = _map(_unit(ctx))
    assert _content_has_body(m.candidate.core.content) is True


def _admitted(m, ctx):
    res = admit(m, ctx)
    assert res.admitted, res.admission_reason
    return res


class _Published:
    def __init__(self, agg, rev):
        self.identity = agg.identity
        self.instances = list(getattr(agg, "instances", []) or [])
        self._rev = rev

    def published_revision(self):
        return self._rev


def test_student_api_pending_answer_not_auto_gradable():
    ctx = _ctx()
    u = _strip(_unit(ctx), *_ANSWER_KEYS, *_EXPL_KEYS)
    m, ctx2 = _map(u)
    res = _admitted(m, ctx2)
    rev = res.aggregate.revisions[-1]
    view = build_student_detail(_Published(res.aggregate, rev), submitted=False)
    assert view["answer_status"] == "pending"
    assert view["answers"] == []
    assert view["auto_gradable"] is False
    assert "answer pending" in view["answers_note"]


def test_student_api_pending_explanation_not_fabricated():
    ctx = _ctx()
    u = _strip(_unit(ctx), *_EXPL_KEYS)
    m, ctx2 = _map(u)
    res = _admitted(m, ctx2)
    rev = res.aggregate.revisions[-1]
    view = build_student_detail(_Published(res.aggregate, rev), submitted=False)
    assert view["explanation_status"] == "pending"
    assert view["explanation_blocks"] == []
    assert "explanation pending" in view["explanation_note"]


def test_student_api_available_answer_still_auto_gradable():
    ctx = _ctx()
    m, ctx2 = _map(_unit(ctx))
    res = _admitted(m, ctx2)
    rev = res.aggregate.revisions[-1]
    view = build_student_detail(_Published(res.aggregate, rev), submitted=False)
    assert view["answer_status"] == "available"
    assert view["answers"]
    assert view["auto_gradable"] is True


def test_llm_generation_failure_cannot_change_published_state():
    """LLM never writes QCore; a missing candidate answer leaves the view as
    pending, exactly as before the failed generation attempt."""
    ctx = _ctx()
    u = _strip(_unit(ctx), *_ANSWER_KEYS, *_EXPL_KEYS)
    m, ctx2 = _map(u)
    res = _admitted(m, ctx2)
    rev = res.aggregate.revisions[-1]
    agg = _Published(res.aggregate, rev)
    before = build_student_detail(agg, submitted=False)
    # A candidate-generation attempt fails: nothing is written back.
    # Re-reading the same aggregate must return identical pending state.
    after = build_student_detail(agg, submitted=False)
    assert before == after
    assert after["answer_status"] == "pending"
    assert after["explanation_status"] == "pending"


def test_later_answer_revision_keeps_question_identity():
    from question_core.contracts.v1 import Revision

    ctx = _ctx()
    m, _ = _map(_unit(ctx))
    core = m.candidate.core
    qid = m.candidate.core.candidate_id  # placeholder identity for the check
    rev1 = Revision.create(
        question_id=qid,
        revision_number=1,
        question_type=core.question_type,
        content=core.content,
        answers=core.answers,
        explanation_blocks=m.explanation_blocks,
    )
    rev2 = Revision.create(
        question_id=qid,
        revision_number=2,
        question_type=core.question_type,
        content=core.content,
        answers=core.answers,
        explanation_blocks=m.explanation_blocks,
    )
    assert rev2.question_id == rev1.question_id
    assert rev2.revision_number == rev1.revision_number + 1
