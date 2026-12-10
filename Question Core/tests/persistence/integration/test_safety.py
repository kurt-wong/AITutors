"""The test connection guard must reject non-allowlisted targets before DDL."""
from __future__ import annotations

import pytest

from tests.persistence.integration.safety import UnsafeTestTarget, verify_test_target


@pytest.mark.parametrize(
    "url",
    [
        "postgresql+psycopg2://u:p@127.0.0.1:55432/qcore_dev_test",
        "postgresql+psycopg2://u:p@127.0.0.1:55432/qcore_g4_final_01",
        "postgresql+psycopg2://u:p@127.0.0.1:55432/qcore_six_subject_accept_01",
        "postgresql+psycopg2://u:p@127.0.0.1:5432/qcore_answer_fidelity_03_pgtest",
        "postgresql+psycopg2://u:p@db.internal:55432/qcore_answer_fidelity_03_pgtest",
    ],
)
def test_non_allowlisted_test_targets_fail_closed(url):
    with pytest.raises(UnsafeTestTarget):
        verify_test_target(url)


def test_expected_database_mismatch_fails_closed():
    with pytest.raises(UnsafeTestTarget):
        verify_test_target(
            "postgresql+psycopg2://u:p@127.0.0.1:55432/qcore_answer_fidelity_03_pgtest",
            expected_database="qcore_answer_fidelity_03_pgtest_migrate",
        )
