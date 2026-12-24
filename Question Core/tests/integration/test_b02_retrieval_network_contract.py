"""B-02 deployment contract: Retrieval must be reachable across containers.

This is a static contract check for both NAS compose files. The real
cross-container check is recorded separately in the Phase B evidence using an
isolated Docker Compose network.
"""
from __future__ import annotations

from pathlib import Path
import re

ROOT = Path(__file__).resolve().parents[3]
COMPOSE_FILES = (
    ROOT / "Infrastructure" / "deploy" / "nas" / "docker-compose.yml",
    ROOT / "Infrastructure" / "deploy" / "nas" / "docker-compose.acceptance.yml",
)


def _service_block(text: str, name: str) -> str:
    pattern = re.compile(rf"^  {re.escape(name)}:\n((?:    .*\n|      .*\n)*)", re.M)
    match = pattern.search(text)
    assert match, f"missing compose service {name}"
    return match.group(0)


def test_core_retrieval_binds_on_container_interface() -> None:
    for compose in COMPOSE_FILES:
        text = compose.read_text(encoding="utf-8")
        core = _service_block(text, "core")
        assert "AITUTORS_RETRIEVAL_HOST: 0.0.0.0" in core, compose
        assert 'AITUTORS_RETRIEVAL_PORT: "8810"' in core, compose


def test_deeptutor_uses_core_service_name_not_loopback() -> None:
    for compose in COMPOSE_FILES:
        text = compose.read_text(encoding="utf-8")
        deeptutor = _service_block(text, "deeptutor")
        assert "AITUTORS_RETRIEVAL_URL: http://core:8810/retrieve" in deeptutor, compose
        assert "AITUTORS_RETRIEVAL_URL: http://127.0.0.1:8810" not in deeptutor
        assert "AITUTORS_RETRIEVAL_URL: http://localhost:8810" not in deeptutor


def test_retrieval_entrypoint_reads_bind_environment() -> None:
    server = (ROOT / "Knowledge Intelligence" / "Retrieval" / "server.py").read_text(
        encoding="utf-8"
    )
    service = (ROOT / "Knowledge Intelligence" / "Retrieval" / "service.py").read_text(
        encoding="utf-8"
    )
    assert 'os.environ.get("AITUTORS_RETRIEVAL_HOST"' in server
    assert 'os.environ.get("AITUTORS_RETRIEVAL_PORT"' in server
    assert 'os.environ.get("AITUTORS_RETRIEVAL_HOST"' in service
    assert 'os.environ.get("AITUTORS_RETRIEVAL_PORT"' in service
