# -*- coding: utf-8 -*-
"""Regression: _strip_tags must not eat math comparison expressions."""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from strict_adapter.content_audit import _strip_tags  # noqa: E402


def test_math_comparisons_are_preserved():
    assert _strip_tags("a<b") == "a<b"
    assert _strip_tags("a>b") == "a>b"
    assert _strip_tags("a<b>c") == "a<b>c"
    assert _strip_tags("x<0 且 x>0") == "x<0 且 x>0"
    assert _strip_tags("A<B") == "A<B"


def test_real_html_tags_still_stripped():
    assert _strip_tags("<p>hello</p>") == "hello"
    assert _strip_tags("a<br>b") == "ab"
    assert _strip_tags("<div class='x'>t</div>") == "t"


def test_sub_sup_conversion_preserved():
    assert _strip_tags("H<sub>2</sub>O") == "H_2O"
    assert _strip_tags("x<sup>2</sup>") == "x^2"
