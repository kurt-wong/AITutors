"""Graded OCR quality admission for the Learning Material Library.

The Windows OCR engine exposes no confidence score.  This module therefore uses
observable text/layout evidence only and never fabricates a confidence value.
A unit can be admitted automatically only when it looks like clean prose; any
formula/table/image risk keeps it out of the trusted evidence chain until a
human verifies that specific unit.

Statuses:
  ocr_auto_accepted    deterministic checks passed; may enter trusted retrieval
  ocr_human_verified   a person compared this unit with the original PDF page
  ocr_unverified       ambiguous; kept for diagnostics, not trusted
  ocr_rejected         clearly garbled/formula-corrupted
"""
from __future__ import annotations

import re
from dataclasses import dataclass, asdict
from typing import Any

TRUSTED_STATUSES = frozenset({"accepted", "ocr_auto_accepted", "ocr_human_verified"})

_PUA = re.compile(r"[\ue000-\uf8ff\U000F0000-\U000FFFFD\U00100000-\U0010FFFD]")
_GARBLE_CHARS = set("亻孬灬丶乛冫丿刂亅乚乁钅艹卩爿扌忄氵讠纟阝礻衤犭饣")
_GARBLE_RADICALS = set("亻孬灬丶乛冫丿刂亅乚乁钅艹卩爿扌忄氵讠纟阝礻衤犭饣")
_FORMULA_MISREAD = re.compile(
    r"(?:[A-Za-z]\s*0\s*[A-Za-z0-9]?)|(?:H\s*2\s*0)|(?:C\s*I\s*一)|(?:S\s*0\s*[24])|"
    r"(?:N\s*0\s*3)|(?:K\s*Mn\s*0\s*4)|(?:Fe\s*\(\s*0\s*H\s*\))|(?:C\s*u\s*S\s*0\s*4)|"
    r"(?:C\s*0\s*2)|(?:0\s*H\s*[-－])|(?:Na\s*\*)|(?:C\s*[lI]\s*-)|(?:洛于)"
)
_FORMULA_SYMBOLS = set("=+↑↓→⇌·×÷±<>%℃∑∫√")
_CIRCLED = re.compile(r"^[①②③④⑤⑥⑦⑧⑨⑩]")
_NUMBERED = re.compile(r"^\d{1,2}\s*[.．、]\s*")
# PaddleOCR-VL and Windows OCR both read the ozone equation 3O2 -> 2O3 as
# "30 ... 20".  A bare numeric check would be too broad, so require the
# reaction context (ozone / allotrope / "一定条件") as well.
_OZONE_MISREAD = re.compile(r"(?:30.{0,80}20|20.{0,80}30)")
_OZONE_CONTEXT = re.compile(r"同素异形体|臭氧|一定条件")


@dataclass
class OcrAssessment:
    status: str
    reason: str
    features: dict[str, Any]

    def as_dict(self) -> dict[str, Any]:
        return asdict(self)


def _features(text: str, lines: list[str]) -> dict[str, Any]:
    n = len(text)
    cjk = sum(1 for ch in text if "\u4e00" <= ch <= "\u9fff")
    pua = len(_PUA.findall(text))
    garble = sum(1 for ch in text if ch in _GARBLE_CHARS)
    radicals = sum(1 for ch in text if ch in _GARBLE_RADICALS)
    symbols = sum(1 for ch in text if ch in _FORMULA_SYMBOLS)
    digits = sum(1 for ch in text if ch.isdigit())
    short = sum(1 for ln in lines if len(ln.strip()) <= 3)
    formula_hits = _FORMULA_MISREAD.findall(text)
    return {
        "chars": n,
        "lines": len(lines),
        "cjk_ratio": round(cjk / max(1, n), 4),
        "pua": pua,
        "garble_chars": garble,
        "garble_radicals": radicals,
        "symbol_density": round(symbols / max(1, n), 5),
        "digit_ratio": round(digits / max(1, n), 4),
        "short_line_ratio": round(short / max(1, len(lines)), 4) if lines else 1.0,
        "formula_misread_hits": len(formula_hits),
        "formula_misread_samples": formula_hits[:5],
        "max_line": max((len(x) for x in lines), default=0),
    }


def assess(text: str, *, unit_type: str = "explanation",
           language: str = "zh") -> OcrAssessment:
    lines = [x for x in (text or "").splitlines() if x.strip()]
    f = _features(text or "", lines)
    n = max(1, f["chars"])
    latin = sum(1 for ch in (text or "") if ch.isascii() and ch.isalpha())
    latin_words = len(re.findall(r"[A-Za-z]{2,}", text or ""))
    english = language == "en"
    if not text or f["chars"] < 40:
        return OcrAssessment("ocr_rejected", "too_short", f)
    if f["pua"] > 0:
        return OcrAssessment("ocr_rejected", "unexpected_unicode", f)
    if english:
        # English grammar material is legitimately low-CJK.  Require enough
        # Latin letters or a bilingual text instead of the Chinese ratio.
        if latin < 40 and f["cjk_ratio"] < 0.10:
            return OcrAssessment("ocr_rejected", "low_text_quality", f)
        if latin / n < 0.20 and f["cjk_ratio"] < 0.20:
            return OcrAssessment("ocr_rejected", "low_text_quality", f)
    elif f["cjk_ratio"] < 0.25:
        return OcrAssessment("ocr_rejected", "low_cjk_ratio", f)
    if f["garble_chars"] >= 1 or f["garble_radicals"] >= 1:
        return OcrAssessment("ocr_rejected", "garbled_glyphs", f)
    if f["formula_misread_hits"] >= 2:
        return OcrAssessment("ocr_rejected", "formula_corruption", f)
    if _OZONE_MISREAD.search(text or "") and _OZONE_CONTEXT.search(text or ""):
        return OcrAssessment("ocr_rejected", "formula_fact_risk", f)
    if unit_type in ("image", "table"):
        return OcrAssessment("ocr_unverified", "layout_risk", f)
    if f["chars"] < 120:
        return OcrAssessment("ocr_unverified", "insufficient_text", f)
    if f["formula_misread_hits"] == 1:
        return OcrAssessment("ocr_unverified", "formula_risk", f)
    if f["symbol_density"] > 0.006:
        return OcrAssessment("ocr_unverified", "formula_dense", f)
    if f["digit_ratio"] > 0.06:
        return OcrAssessment("ocr_unverified", "numeric_dense", f)
    if f["cjk_ratio"] < 0.60:
        if english and latin_words >= 20:
            pass
        else:
            return OcrAssessment("ocr_unverified", "low_prose_ratio", f)
    if f["short_line_ratio"] > 0.25:
        return OcrAssessment("ocr_unverified", "fragmented_layout", f)
    return OcrAssessment("ocr_auto_accepted", "quality_checks_passed", f)


def eligible(status: str | None) -> bool:
    return (status or "") in TRUSTED_STATUSES
