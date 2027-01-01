# -*- coding: utf-8 -*-
"""C-04 regression: OCR proxy defaults to direct, explicit proxy is preserved."""
from __future__ import annotations

from pathlib import Path

import tsc_compiler.config as config
from tsc_compiler.config import Settings, load_settings
from tsc_compiler.photo.ocr_client import _session


def _settings(tmp_path: Path, proxy: str = "") -> Settings:
    return Settings(data_dir=tmp_path, qcore_root=tmp_path, ocr_proxy=proxy)


def test_settings_default_proxy_is_direct(tmp_path: Path) -> None:
    settings = _settings(tmp_path)
    assert settings.ocr_proxy == ""
    assert _session(settings).proxies == {}


def test_explicit_proxy_is_preserved(tmp_path: Path) -> None:
    settings = _settings(tmp_path, "http://proxy.example:8080")
    assert settings.ocr_proxy == "http://proxy.example:8080"
    assert _session(settings).proxies == {
        "http": "http://proxy.example:8080",
        "https": "http://proxy.example:8080",
    }


def test_empty_env_proxy_is_direct(monkeypatch, tmp_path: Path) -> None:
    monkeypatch.setenv("TSC_OCR_PROXY", "")
    monkeypatch.setattr(config, "_LOCAL", {})
    settings = load_settings()
    assert settings.ocr_proxy == ""
    assert _session(settings).proxies == {}


def test_explicit_env_proxy_is_preserved(monkeypatch) -> None:
    monkeypatch.setenv("TSC_OCR_PROXY", "http://proxy.example:8080")
    settings = load_settings()
    assert settings.ocr_proxy == "http://proxy.example:8080"
    assert _session(settings).proxies == {
        "http": "http://proxy.example:8080",
        "https": "http://proxy.example:8080",
    }


def test_direct_sentinel_env_proxy_is_no_proxy(monkeypatch) -> None:
    monkeypatch.setenv("TSC_OCR_PROXY", "direct")
    monkeypatch.setattr(config, "_LOCAL", {})
    settings = load_settings()
    assert settings.ocr_proxy == ""
    assert _session(settings).proxies == {}
