"""MRR standard-denominator regression for the retrieval evaluation tool."""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "Retrieval"
                   / "subject_coverage_quality_01"))

import run_eval  # noqa: E402


def _row(rank, grade="E3"):
    return {"gold_rank": rank, "gold_grade": grade}


def test_mrr_includes_misses_and_excludes_ne():
    rows = [_row(1), _row(None), _row(2), _row(None, "NO_EVIDENCE")]
    # answerable = 3 (rank 1, miss, rank 2); NE excluded from denominator
    assert run_eval.mrr_standard(rows) == round((1 + 0 + 0.5) / 3, 4)


def test_mrr_hit_only_keeps_old_semantics():
    rows = [_row(1), _row(None), _row(2)]
    assert run_eval.mrr_hit_only(rows) == round((1 + 0.5) / 2, 4)


def test_all_misses_is_zero():
    assert run_eval.mrr_standard([_row(None), _row(None)]) == 0.0
