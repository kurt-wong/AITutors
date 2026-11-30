"""Cross-service contract: DeepTutor mints what QCore verifies."""
import importlib.util
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "Question Core"))

_spec = importlib.util.spec_from_file_location(
    "submission_token_contract",
    ROOT / "DeepTutor" / "deeptutor" / "services" / "practice" / "submission_token.py",
)
_module = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(_module)
mint_submission_token = _module.mint_submission_token

from strict_adapter.student_api import submission_token_valid  # noqa: E402


def test_minted_token_is_accepted_by_qcore(monkeypatch) -> None:
    monkeypatch.setenv("QCORE_SUBMISSION_SECRET", "contract-secret")
    token = mint_submission_token("contract-secret", "q1", "r1")
    assert token is not None
    assert submission_token_valid(token, "q1", "r1") is True
    assert submission_token_valid(token, "q1", "r2") is False
    assert submission_token_valid(token, "q2", "r1") is False


def test_missing_secret_fails_closed() -> None:
    assert mint_submission_token("", "q1", "r1") is None
