# -*- coding: utf-8 -*-
"""DOCX-only formal input: no paired PDF is required (2026-12-08)."""
from __future__ import annotations

import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from strict_adapter.generic_executor import PaperInput, build_context  # noqa: E402

PKG = Path(
    r"D:\Project\AITutors\Question Core\runs\grade10_exam_import_01"
    r"\prod_docx_only\g10-化学-01d17d4fa02413"
)
REQUIRE = (PKG / "manifest.json").is_file() and (PKG / "source.md").is_file()
pytestmark = pytest.mark.skipif(not REQUIRE, reason="docx-only package fixture missing")


def _descriptor():
    return {
        "paper_id": "g10-化学-01d17d4fa02413",
        "subject": "化学",
        "manifest_path": str(PKG / "manifest.json"),
        "source_md_path": str(PKG / "source.md"),
    }


def test_descriptor_without_pdf_is_accepted():
    p = PaperInput.from_dict(_descriptor(), PKG)
    assert p.source_pdf_path is None
    assert p.manifest_path.is_file()


def test_context_uses_md_identity_without_pdf():
    p = PaperInput.from_dict(_descriptor(), PKG)
    ctx, meta = build_context(p, run_id="docx-only-test")
    assert ctx.source_pdf_name == "(docx-only)"
    assert ctx.source_pdf_sha == ctx.source_md_sha
    assert meta["manifest_source_binding"]["original_sha256_match"] == "docx_only_md_identity"
