# -*- coding: utf-8 -*-
from __future__ import annotations

from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from strict_adapter.extract import _strip_nul_text  # noqa: E402


def test_strip_nul_text():
    assert _strip_nul_text("a\x00b\nc\x00") == "ab\nc"
