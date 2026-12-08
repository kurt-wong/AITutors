# -*- coding: utf-8 -*-
"""Regression: Content Audit traceability ignores decorative footer lines.

Mapper (AF2-E) removes footer lines (``第N页/共M页`` etc.) from content
blocks; the audit must use the same rule when comparing block text to the
declared source range, otherwise a footer sitting between two paragraphs makes
a faithful block look untraceable.
"""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from strict_adapter.content_audit import audit_unit  # noqa: E402


def _rec(text: str, source_lines: list[str]) -> dict:
    return {
        "unit_id": "Q1",
        "source_lines": source_lines,
        "source_line_count": len(source_lines),
        "unit_lines": [],
        "question_type": "short_answer",
        "manifest_option_lines": [],
        "options": [],
        "stem_blocks": [
            {"kind": "text", "text": text, "line_start": 1,
             "line_end": len(source_lines)}
        ],
        "material_blocks": [],
        "explanation_blocks": [],
        "options_shape": "stem_text",
    }


def test_footer_between_paragraphs_is_ignored():
    source = ["题干第一行", "第11页/共18页", "答案文本"]
    res = audit_unit(_rec("题干第一行\n答案文本", source))
    assert res["status"] == "ok", res["problems"]


def test_footer_variants_ignored():
    source = ["题干", "交互课程径课堂：", "答案"]
    res = audit_unit(_rec("题干\n答案", source))
    assert res["status"] == "ok", res["problems"]
    source2 = ["题干", "更多资料", "答案"]
    assert audit_unit(_rec("题干\n答案", source2))["status"] == "ok"


def test_real_mismatch_still_fails():
    source = ["题干第一行", "第11页/共18页", "答案文本"]
    res = audit_unit(_rec("完全不同的内容", source))
    assert res["status"] == "FAIL"
    assert any(p.startswith("C:") for p in res["problems"])
