# -*- coding: utf-8 -*-
"""PaddleOCR-VL-1.6 retry client invariants (TLS1.2, token not embedded)."""
from __future__ import annotations

import importlib.util
import ssl
from pathlib import Path

import pytest

TOOL = Path(
    r"D:\Project\AITutors\Question Core\runs\grade10_exam_import_01\tools\ocr_retry_batch.py"
)
pytestmark = pytest.mark.skipif(not TOOL.is_file(), reason="ocr retry tool missing")


def _load():
    spec = importlib.util.spec_from_file_location("ocr_retry_batch_t", TOOL)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def test_tls12_forced():
    mod = _load()
    assert mod.CTX.minimum_version == ssl.TLSVersion.TLSv1_2
    assert mod.CTX.maximum_version == ssl.TLSVersion.TLSv1_2


def test_nine_targets_and_model():
    mod = _load()
    assert len(mod.TARGETS) == 9
    assert mod.MODEL == "PaddleOCR-VL-1.6"


def test_no_token_literal_in_source():
    text = TOOL.read_text(encoding="utf-8")
    assert "bearer {TOKEN}" in text
    # token value is loaded from env at runtime, never embedded
    assert "OCR_API_TOKEN" in text
    assert "sk-" not in text and "aistudio-token" not in text
