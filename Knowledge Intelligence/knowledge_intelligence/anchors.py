"""Deterministic verbatim anchor extraction.

An anchor is a contiguous substring of the original input, identified by an
offset and stored verbatim. Models select anchor ids; they never write the
evidence text themselves, so a quote cannot be paraphrased or spliced.
"""

from __future__ import annotations

import re

_SPLIT = re.compile(r"[\n。！？!?；;]")


def _trim(text: str, start: int, end: int) -> tuple[str, int, int]:
    while start < end and text[start].isspace():
        start += 1
    while end > start and text[end - 1].isspace():
        end -= 1
    return text[start:end], start, end


def extract_anchors(text: str, *, min_length: int = 2, max_length: int = 500) -> list[dict]:
    """Split ``text`` into verbatim sentence anchors with exact offsets.

    Long sentences are further split on Chinese commas only when they exceed
    ``max_length``; every returned ``text`` is exactly ``source[start:end]``.
    """
    text = text or ""
    spans: list[tuple[int, int]] = []
    start = 0
    for match in _SPLIT.finditer(text):
        end = match.end()
        if end > start:
            spans.append((start, end))
        start = end
    if start < len(text):
        spans.append((start, len(text)))

    anchors: list[dict] = []
    for start, end in spans:
        piece, pstart, pend = _trim(text, start, end)
        if len(piece) < min_length:
            continue
        if len(piece) <= max_length:
            anchors.append({"text": piece, "start": pstart, "end": pend})
            continue
        # Split oversized segments on commas, preserving exact source offsets.
        sub_start = pstart
        for match in re.finditer(r"[，,]", piece):
            sub_end = pstart + match.end()
            candidate, cstart, cend = _trim(text, sub_start, sub_end)
            if len(candidate) >= min_length:
                anchors.append({"text": candidate, "start": cstart, "end": cend})
            sub_start = sub_end
        candidate, cstart, cend = _trim(text, sub_start, pend)
        if len(candidate) >= min_length:
            anchors.append({"text": candidate, "start": cstart, "end": cend})

    for index, anchor in enumerate(anchors, start=1):
        anchor["anchor_id"] = f"A{index}"
        if text[anchor["start"] : anchor["end"]] != anchor["text"]:
            raise ValueError("anchor offset mismatch")
    return anchors


def anchor_by_id(anchors: list[dict], anchor_id: str) -> dict | None:
    for anchor in anchors:
        if anchor["anchor_id"] == anchor_id:
            return anchor
    return None


def validate_anchor_ids(anchors: list[dict], anchor_ids: list[str]) -> list[str]:
    valid = {anchor["anchor_id"] for anchor in anchors}
    errors = [f"unknown anchor id {anchor_id}" for anchor_id in anchor_ids if anchor_id not in valid]
    return errors


def quote_from_anchor(anchors: list[dict], anchor_id: str) -> tuple[str, dict]:
    anchor = anchor_by_id(anchors, str(anchor_id))
    if anchor is None:
        raise ValueError(f"unknown anchor id: {anchor_id}")
    return anchor["text"], anchor


def anchor_digest(anchors: list[dict]) -> list[dict]:
    return [
        {
            "anchor_id": anchor["anchor_id"],
            "start": anchor["start"],
            "end": anchor["end"],
            "text": anchor["text"],
        }
        for anchor in anchors
    ]
