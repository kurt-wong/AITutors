# -*- coding: utf-8 -*-
"""Regression: visible_text must not eat math/chemistry comparison operators.

2026-12-07 P0: `_VISIBLE_TAG_RE` matched `<b...>` / `<S...>` as if the single
letter were an HTML tag name (b/i/s/u/p), deleting text up to the next `>`.
"""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from strict_adapter.extract import visible_text  # noqa: E402


def test_chemistry_less_than_upper_case_element():
    raw = "原子半径：Cl<S，得电子能力：Cl>S"
    assert visible_text(raw) == raw


def test_math_chained_comparison():
    raw = "对于C，当a=-4，b=-1时，a<b<0，a2>ab>b2，所以C不是真命题；"
    assert visible_text(raw) == raw


def test_bare_comparisons_preserved():
    assert visible_text("a<b") == "a<b"
    assert visible_text("a>b") == "a>b"
    # 没有合法标签终止符（空白/`/`/`>`）时不得吞掉后续内容
    assert visible_text("a<b<c") == "a<b<c"
    assert visible_text("x<0 且 x>0") == "x<0 且 x>0"
    assert visible_text("Ksp(A)<Ksp(B)") == "Ksp(A)<Ksp(B)"


def test_real_html_tags_still_stripped():
    assert visible_text("<b>粗体</b>正常") == "粗体正常"
    assert visible_text("<div class='x'>t</div>") == "t"
    assert visible_text("<span>t</span>") == "t"
    assert visible_text("a<br>b") == "a\nb"


def test_sub_sup_conversion_preserved():
    assert visible_text("H<sub>2</sub>O") == "H_2O"
    assert visible_text("x<sup>2</sup>") == "x^2"
