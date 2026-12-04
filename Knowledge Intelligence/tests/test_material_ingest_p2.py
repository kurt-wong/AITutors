"""P2 generic ingestion tests (normalization, unit boundaries, quality gate)."""
from __future__ import annotations

import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "Knowledge Intelligence"))

from Retrieval import material_ingest as mi  # noqa: E402


def test_normalize_repairs_symbol_font_and_fullwidth():
    raw = "电解１１５\nＡ．原电池\n案例ꎬ说明ꎮ\n􀪋􀪋"
    out = mi.normalize_text(raw)
    assert "115" in out
    assert "A．原电池" in out
    assert "案例，说明。" in out
    assert "\U000F0000" not in out and "􀪋" not in out
    # newlines are preserved as text boundaries
    assert "\n" in out


def test_normalize_removes_ocr_character_spaces_but_keeps_newlines():
    assert mi.normalize_text("第 一 节\n物 质 的 分 类") == "第一节\n物质的分类"


def test_page_units_keep_question_and_answer_together():
    lines = [
        "例1 关于原电池，下列说法正确的是",
        "A．电极只能为正负极",
        "答案　A",
        "解析　原电池的电极也可以叫阴阳极",
    ]
    segments = mi._split_page(lines)
    body = "\n".join(segments[0][1])
    assert "例1" in body and "答案" in body and "解析" in body
    assert mi._unit_type(segments[0][1]) == "example"


def test_quality_gate_marks_short_and_example_without_answer():
    assert mi._quality("短", 0, "explanation", False, "pdf_text") == (
        "needs_review", "insufficient_text")
    text = "例1 已知某反应，请写出离子方程式。" + "内容" * 40
    assert mi._quality(text, 0, "example", False, "pdf_text") == (
        "needs_review", "example_without_solution_in_unit")
    assert mi._quality(text + "\n答案：略", 0, "example", True, "pdf_text") == (
        "accepted", "extraction_ok")


def test_ocr_units_are_never_trusted_without_review():
    assert mi._quality("任意 OCR 文本" * 10, 0, "explanation", True,
                       "ocr:windows_media_ocr") == ("needs_review", "ocr_unverified")


TEXT_PDF = ROOT / (
    r"Preprocessing\original\五三资料\2024版.新高考版.选考总复习.物理.5·3A版"
    r"\10_专题十磁场\4_PDF教参电子书\1_4. PDF教参电子书——知识讲解册.pdf"
)


@pytest.mark.skipif(not TEXT_PDF.is_file(), reason="real physics PDF is unavailable")
def test_real_text_pdf_units_are_page_bounded_and_traceable():
    digest = mi._sha256(TEXT_PDF)
    units, stats = mi.extract_text_pdf(TEXT_PDF, None, digest)
    assert stats["page_count"] == 13
    assert len(units) >= 15
    assert all(1 <= u.page <= stats["page_count"] for u in units)
    assert all(u.text.strip() for u in units)
    assert all(u.unit_id.startswith(f"tmu-{digest[8:16]}-") for u in units)
    accepted = [u for u in units if u.quality_status == "accepted"]
    assert accepted, "clean text PDF should yield accepted units"
    assert any("磁场" in u.text for u in units)
