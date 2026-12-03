"""Composite Manifest sub_questions regression (current v4-g3 artifact).

The D9 rehearsal used a pre-v4 manifest whose composite units had
``sub_questions=null``; the current v4-g3 manifest for the same real PDF
carries the child structure. These tests guard the real artifact and the
fail-closed predecessor.
"""

from __future__ import annotations

import json
from pathlib import Path

import pytest

ROOT = Path(r"D:\Project\AITutors")
V4 = (
    ROOT
    / "runs"
    / "qcore_semantic_expansion_01"
    / "production"
    / "preprocessing"
    / "化学"
    / "2020全国I卷高考真题化学（教师版）(1).manifest.json"
)
OLD = (
    ROOT
    / "Preprocessing"
    / "runs"
    / "qcore_preimport_03"
    / "01_MANIFEST_MODEL_AB"
    / "A_MIMO"
    / "outputs"
    / "chemistry"
    / "2020全国I卷高考真题化学（教师版）(1).manifest.json"
)

requires_artifacts = pytest.mark.skipif(
    not (V4.is_file() and OLD.is_file()), reason="real composite manifest artifacts not present"
)

EXPECTED = {"U8": 6, "U9": 6, "U10": 4, "U11": 4, "U12": 6}


def _load(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


@requires_artifacts
def test_old_manifest_is_stale_for_composite_structure():
    data = _load(OLD)
    composites = [u for u in data["units"] if u.get("unit_type") == "composite_question"]
    assert len(composites) == 5
    assert all(not u.get("sub_questions") for u in composites)


@requires_artifacts
def test_current_manifest_supplies_all_five_composite_structures():
    data = _load(V4)
    units = {u["unit_id"]: u for u in data["units"]}
    for unit_id, expected in EXPECTED.items():
        unit = units[unit_id]
        assert unit["unit_type"] == "composite_question"
        subs = unit.get("sub_questions")
        assert isinstance(subs, list) and len(subs) == expected, (unit_id, len(subs or []))
        parent_lo, parent_hi = unit["questions_lines"]
        labels = []
        for child in subs:
            assert child.get("sub_id")
            assert child.get("label")
            labels.append(child["label"])
            assert parent_lo <= child["line_start"] <= child["line_end"] <= parent_hi
            assert child.get("answer_refs"), (unit_id, child["sub_id"])
        assert labels == [f"({i})" for i in range(1, expected + 1)]


@requires_artifacts
def test_current_manifest_keeps_standalone_units_unaffected():
    units = {u["unit_id"]: u for u in _load(V4)["units"]}
    for unit_id in [f"U{i}" for i in range(1, 8)]:
        assert units[unit_id]["unit_type"] == "standalone_question"
        assert not units[unit_id].get("sub_questions")
