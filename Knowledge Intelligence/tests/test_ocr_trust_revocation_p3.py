"""P3 final trust revocation and mapping tests."""
from __future__ import annotations

import hashlib
import json
import os
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "Knowledge Intelligence"))
from Retrieval import material_library as ml  # noqa: E402
from Retrieval.contracts import RetrievalRequest  # noqa: E402
from Retrieval.service import retrieve  # noqa: E402

pytestmark = pytest.mark.skipif(
    not os.environ.get("LEARNING_MATERIAL_DB_URL"),
    reason="learning material DB not configured",
)

REVOKED = ["tmu-2d693273-p030-u01", "tmu-2d693273-p033-u01"]


def _units():
    return {u["unit_id"]: u for u in ml.iter_units()}


def test_revoked_units_are_not_eligible():
    units = _units()
    for uid in REVOKED:
        u = units[uid]
        assert u["quality_status"] == "ocr_unverified"
        assert u["eligible"] is False
        assert u["verification_method"] == "MIMO_independent_review"


def test_scan_history_stays_untrusted_and_paddle_variant_is_separate():
    units = list(ml.iter_units())
    old = [u for u in units if u["material_id"] == "lm-425bfc002d693273" and not u["ocr_run_id"]]
    variant = [u for u in units if u["material_id"] == "lm-425bfc002d693273"
               and u["ocr_run_id"] == "pvl16-api-425bfc"]
    extension = [u for u in units if u["material_id"] == "lm-425bfc002d693273"
                 and u["ocr_run_id"] == "api-kb-chem-41-100"]
    assert len(old) == 64
    assert not any(u["eligible"] for u in old)
    assert len(variant) == 130
    assert sum(1 for u in variant if u["eligible"]) == 18
    assert len(extension) == 346
    assert sum(1 for u in units if u["eligible"]) >= 118


def test_printed_page_metadata_matches_images():
    units = _units()
    assert units["tmu-2d693273-p030-u01"]["printed_page_start"] == 13
    assert units["tmu-2d693273-p033-u01"]["printed_page_start"] == 16
    pkg = json.loads((ROOT / "Knowledge Intelligence" / "Retrieval"
                      / "p3_ocr_independent_review_package.json").read_text(encoding="utf-8"))
    for item in pkg["units"]:
        image = ROOT / item["page_image"]
        assert image.is_file()
        assert hashlib.sha256(image.read_bytes()).hexdigest() == item["page_image_sha256"]


def test_retrieval_never_returns_revoked_units():
    for query in ("电解质在水溶液中反应的实质", "氧化还原反应中电子转移的数目"):
        res = retrieve(RetrievalRequest(query=query, subject="化学",
                                        source_types=("teaching_material",), top_k=8))
        assert not any(h.source_id in REVOKED for h in res.hits)
