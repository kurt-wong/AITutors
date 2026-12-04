"""Fail-closed PaddleOCR-VL pipeline tests."""
from __future__ import annotations

import os
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "Knowledge Intelligence"))
from Retrieval import material_ingest as mi  # noqa: E402
from Retrieval import ocr_quality  # noqa: E402

PDF = ROOT / "Knowledge Intelligence" / "tests" / "教辅书" / "26版 化学 必刷题 狂K重点 （必修一）(1).pdf"
PADDLE_JSON = ROOT / "Knowledge Intelligence" / "runs" / "p3_paddle" / "paddle_ocr.json"
API_JSON = ROOT / "Knowledge Intelligence" / "runs" / "p3_paddle" / "api_ocr.json"
WINDOWS_JSON = ROOT / "Knowledge Intelligence" / "runs" / "p2_ingest" / "ocr" / "kbq_chem_18_40" / "ocr.json"

pytestmark = pytest.mark.skipif(
    not os.environ.get("LEARNING_MATERIAL_DB_URL"), reason="learning DB not configured"
)


def test_paddle_artifact_carries_engine_metadata():
    meta = mi.ocr_engine_metadata(PADDLE_JSON)
    assert meta["engine"] == "PaddleOCR-VL"
    assert meta["pipeline_version"] == "v1.6"
    assert meta["sha256"]


def test_windows_list_artifact_has_no_engine_metadata():
    assert mi.ocr_engine_metadata(WINDOWS_JSON) == {}


def test_scanned_ingest_rejects_missing_artifact():
    with pytest.raises(RuntimeError, match="PaddleOCR-VL"):
        mi.ingest(PDF, title="x", material_type="knowledge_notes", subject="化学",
                  pages=(18, 40), use_ocr=True, dry_run=True)


def test_scanned_ingest_rejects_windows_artifact():
    with pytest.raises(RuntimeError, match="not a PaddleOCR-VL"):
        mi.ingest(PDF, title="x", material_type="knowledge_notes", subject="化学",
                  pages=(18, 40), use_ocr=True, ocr_json=WINDOWS_JSON, dry_run=True)


def test_paddle_dry_run_stages_units_without_writes():
    result = mi.ingest(PDF, title="知识清单·化学", material_type="knowledge_notes",
                       subject="化学", pages=(18, 40), use_ocr=True,
                       ocr_json=API_JSON, dry_run=True)
    assert result["dry_run"] is True
    assert result["units"] >= 120
    assert result["ocr_engine"]["engine"] == "PaddleOCR-VL"


def test_ozone_formula_misread_is_rejected():
    text = "同素异形体之间的相互转化没有化合价变化，如 30_{2} 一定条件 20_{3}。"
    assert ocr_quality.assess(text).status == "ocr_rejected"


def test_pipeline_environment_missing_raises():
    from Retrieval import paddle_ocr_pipeline as pop
    with pytest.raises(pop.PipelineError):
        pop.check_environment(ROOT / 'does-not-exist' / 'python.exe')


def test_pipeline_manifest_rejects_wrong_engine(tmp_path):
    from Retrieval import paddle_ocr_pipeline as pop
    import json
    (tmp_path / 'pipeline_manifest.json').write_text(json.dumps({
        'engine': 'Windows.Media.Ocr', 'pipeline_version': 'v1.6', 'pages': [{'page': 1}]
    }), encoding='utf-8')
    with pytest.raises(pop.PipelineError):
        pop.validate_run(tmp_path)


def test_pipeline_manifest_accepts_real_run():
    from Retrieval import paddle_ocr_pipeline as pop
    result = pop.validate_run(ROOT / 'Knowledge Intelligence' / 'runs' / 'p3_paddle')
    assert result['engine'] == 'PaddleOCR-VL'
    assert result['pages'] == 23



def test_api_artifact_declares_aistudio_transport():
    meta = mi.ocr_engine_metadata(API_JSON)
    assert meta["transport"] == "aistudio_api"


def test_local_paddle_artifact_requires_diagnostic_flag():
    with pytest.raises(RuntimeError, match="AIStudio API"):
        mi.ingest(PDF, title="x", material_type="knowledge_notes", subject="化学",
                  pages=(18, 40), use_ocr=True, ocr_json=PADDLE_JSON, dry_run=True)



def test_run_record_describes_api_not_local_gpu():
    from Retrieval import material_library as ml
    with ml.connect() as c:
        with c.cursor() as cur:
            cur.execute("""
                select transport, endpoint, device, model_dir, layout_model_dir,
                       page_count, unit_count
                from learning_materials.material_ocr_run
                where run_id='pvl16-api-425bfc'
            """)
            transport, endpoint, device, model_dir, layout_dir, pages, units = cur.fetchone()
    assert transport == "aistudio_api"
    assert endpoint == "https://paddleocr.aistudio-app.com/api/v2/ocr/jobs"
    assert device is None
    assert model_dir is None
    assert layout_dir is None
    assert pages == 23
    assert units == 130



def test_artifact_sha_matches_current_file():
    import hashlib
    from Retrieval import material_library as ml
    artifact = ROOT / "Knowledge Intelligence" / "runs" / "p3_paddle" / "api_ocr.json"
    actual = hashlib.sha256(artifact.read_bytes()).hexdigest()
    with ml.connect() as c:
        with c.cursor() as cur:
            cur.execute("""
                select artifact_sha256, manifest->>'payload_sha256'
                from learning_materials.material_ocr_run
                where run_id='pvl16-api-425bfc'
            """)
            stored, payload = cur.fetchone()
    import json
    internal = json.loads(artifact.read_text(encoding="utf-8")).get("sha256")
    assert stored == actual
    assert payload == internal
