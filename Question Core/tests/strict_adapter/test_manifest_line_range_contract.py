# -*- coding: utf-8 -*-
"""Official Manifest contract: *lines fields are single [start, end] ranges."""
from __future__ import annotations

import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from strict_adapter.mapper import (  # noqa: E402
    ManifestContractError,
    validate_unit_line_ranges,
)


def test_single_ranges_accepted():
    validate_unit_line_ranges(
        {
            "unit_id": "Q1",
            "stem_lines": [180, 188],
            "options_lines": (189, 190),
            "answer_lines": [568, 588],
            "explanation_lines": [576, 588],
        }
    )


def test_missing_and_empty_ranges_allowed():
    validate_unit_line_ranges({"unit_id": "Q2"})
    validate_unit_line_ranges(
        {"unit_id": "Q2", "explanation_lines": [], "extra_lines": None}
    )


def test_multi_interval_rejected():
    with pytest.raises(ManifestContractError) as exc:
        validate_unit_line_ranges(
            {"unit_id": "Q38", "explanation_lines": [[576, 579], [581, 588]]}
        )
    msg = str(exc.value)
    assert "Q38" in msg and "explanation_lines" in msg
    assert "multi-interval" in msg


def test_string_range_rejected():
    with pytest.raises(ManifestContractError):
        validate_unit_line_ranges({"unit_id": "Q3", "stem_lines": "88-93"})


def test_non_pair_rejected():
    with pytest.raises(ManifestContractError):
        validate_unit_line_ranges({"unit_id": "Q4", "stem_lines": [1, 2, 3]})


def test_reversed_range_rejected():
    with pytest.raises(ManifestContractError):
        validate_unit_line_ranges({"unit_id": "Q5", "answer_lines": [93, 88]})
