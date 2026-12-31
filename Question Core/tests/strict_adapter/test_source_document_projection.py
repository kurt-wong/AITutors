"""Unit/contract tests for Source Document projection and Student Summary API.

Real-data generation/parity/performance evidence is produced separately in the task
workspace; these tests cover deterministic rules, store lifecycle, and API contracts
without writing production data.
"""

from __future__ import annotations

import json
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, text

_QROOT = Path(__file__).resolve().parents[2]
if str(_QROOT) not in sys.path:
    sys.path.insert(0, str(_QROOT))

from strict_adapter.source_document_projection import (  # noqa: E402
    DEFAULT_VALID_FOR_SECONDS,
    PROJECTION_SCHEMA_VERSION,
    SummaryProjectionError,
    SummaryProjectionIncomplete,
    SummaryProjectionStale,
    SourceDocumentSummaryReader,
    ProjectionStore,
    extract_metadata_from_text,
    normalize_source_document_id,
    SourceFileIndex,
    _validate_records,
    _validate_manifest,
    build_projection_payload,
)
from strict_adapter.student_api import create_student_app  # noqa: E402


def _record(rec_id="src-1", *, grade="高一", exam="期末", subject="历史",
            published=1, question_count=2):
    return {
        "normalized_source_document_id": rec_id,
        "paper_title": "2023北京重点校高一（下）期末历史",
        "subject": subject,
        "grade": grade,
        "academic_year": 2023,
        "semester": "下",
        "exam_type": exam,
        "region": "北京",
        "school": None,
        "question_count": question_count,
        "published_count": published,
        "published_by_subject": {subject or "unknown": published},
        "published_by_question_type": {"single_choice": published},
        "source_file_status": "source_md_ok",
        "field_provenance": {},
        "conflicts": [],
        "unknown_fields": ["school"],
    }


def _manifest(version="v1", watermark=5, *, now=None, valid_for=3600):
    now = now or datetime(2026, 12, 30, tzinfo=timezone.utc)
    return {
        "projection_schema_version": PROJECTION_SCHEMA_VERSION,
        "extraction_rule_version": "sdp-extract-v1",
        "projection_version": version,
        "generation_id": f"gen-{version}",
        "generated_at": now.isoformat(),
        "source_roots": ["/test/root"],
        "source_document_count": 1,
        "record_count": 1,
        "source_inventory_hash": "a" * 64,
        "generation_status": "valid",
        "warnings": [],
        "errors": [],
        "previous_projection_version": None,
        "published_state_watermark": watermark,
        "valid_until": (now + timedelta(seconds=valid_for)).isoformat(),
        "stale_after_seconds": valid_for,
        "checksums": {},
    }


def test_normalization_q_and_u_suffixes():
    assert normalize_source_document_id("g10-化学-abc/Q1") == "g10-化学-abc"
    assert normalize_source_document_id("g10-化学-abc/Q11") == "g10-化学-abc"
    assert normalize_source_document_id("2022全国.../U1") == "2022全国..."
    assert normalize_source_document_id("g10-化学-abc") == "g10-化学-abc"


def test_title_fields_and_precedence():
    d = extract_metadata_from_text("2023北京重点校高一（下）期末化学汇编", "paper.pdf")
    f = d["fields"]
    assert f["paper_title"] == "2023北京重点校高一（下）期末化学汇编"
    assert f["academic_year"] == 2023
    assert f["grade"] == "高一"
    assert f["exam_type"] == "期末"
    assert f["semester"] == "下"
    assert f["region"] == "北京"
    assert d["field_provenance"]["grade"]["source"] == "source_md_first_line"


def test_filename_fallback_and_unknown():
    d = extract_metadata_from_text(None, "2023北京高一期末历史.md")
    assert d["source"] == "original_filename"
    assert d["fields"]["grade"] == "高一"
    assert d["fields"]["exam_type"] == "期末"
    d2 = extract_metadata_from_text("没有可识别字段", "source.md")
    assert d2["fields"]["grade"] is None
    assert "grade" in d2["unknown_fields"]
    assert d2["source"] == "source_md_first_line"
    d3 = extract_metadata_from_text(None, "source.md")
    assert d3["source"] == "unknown"
    assert d3["fields"]["paper_title"] is None


def test_multiple_year_values_unknown_and_conflict_recorded():
    d = extract_metadata_from_text("2020-2022北京高一期末历史", "source.md")
    assert d["fields"]["academic_year"] is None
    assert "academic_year" in d["unknown_fields"]
    assert any(c["field"] == "academic_year" and c["resolution"] == "unknown" for c in d["conflicts"])


def test_exam_keyword_precedence_and_conflict():
    d = extract_metadata_from_text("2023北京高一期中期末历史", "source.md")
    # deterministic precedence list: 期中 before 期末
    assert d["fields"]["exam_type"] == "期中"
    assert any(c["field"] == "exam_type" and c["rejected_value"] == "期末" for c in d["conflicts"])


def test_missing_source_file_and_candidate_index(tmp_path):
    index = SourceFileIndex([tmp_path])
    path, title, line_no, headers, cleanups = index.resolve("unknown-source-id", None)
    assert path is None and title is None
    assert line_no is None and headers == []
    assert cleanups == []
    d = extract_metadata_from_text(None, None)
    assert d["source"] == "unknown"
    assert d["fields"]["paper_title"] is None
    assert "grade" in d["unknown_fields"]


def test_duplicate_and_missing_record_inventory_rejected(tmp_path):
    store = ProjectionStore(tmp_path)
    rec = _record()
    with pytest.raises(SummaryProjectionIncomplete):
        _validate_records([rec, rec], expected_ids={"src-1"})
    with pytest.raises(SummaryProjectionIncomplete):
        _validate_records([rec], expected_ids={"src-1", "src-missing"})
    with pytest.raises(SummaryProjectionIncomplete):
        store.publish([rec], _manifest("dup"), expected_ids={"src-1", "src-2"})
    assert store.current_pointer() is None


def test_v2_page_header_is_skipped_with_evidence(tmp_path):
    d = tmp_path / "g10-x"
    d.mkdir()
    (d / "source.md").write_text("第1页/共3页\n\n2026 北京四中高一（上）期中\n正文\n", encoding="utf-8")
    index = SourceFileIndex([tmp_path])
    path, title, line_no, headers, cleanups = index.resolve("g10-x", None)
    assert path is not None
    assert title == "2026 北京四中高一（上）期中"
    assert line_no == 3
    assert headers == [{"line_number": 1, "text": "第1页/共3页", "pattern": "page_header"}]
    assert cleanups[0]["outcome"] == "skipped_page_header"
    assert cleanups[0]["source_document_id"] == "g10-x"


def test_v2_does_not_skip_lookalike_titles(tmp_path):
    for text in ("第1次月考", "第1题", "第1单元测试", "2025年", "2025-2026学年",
                 "2025年第一次月考", "高一数学（B 卷）"):
        d = tmp_path / text.replace("/", "_")
        d.mkdir()
        (d / "source.md").write_text(text + "\n", encoding="utf-8")
        index = SourceFileIndex([d])
        _, title, line_no, headers, cleanups = index.resolve(d.name, None)
        assert title == text
        assert line_no == 1
        assert headers == []
        assert cleanups == []


def test_v3_mixed_title_page_cleanup_examples(tmp_path):
    cases = {
        "高一数学（B 卷）第1页": "高一数学（B 卷）",
        "高一数学（B卷）第1页": "高一数学（B卷）",
        "北京市海淀区2025年高二数学期中考试 第1页（共10页）": "北京市海淀区2025年高二数学期中考试",
        "2025年高二数学期中考试 第2页，共10页": "2025年高二数学期中考试",
        "Page 1 2025 Grade 10 Mathematics Exam": "2025 Grade 10 Mathematics Exam",
    }
    for original, expected in cases.items():
        d = tmp_path / str(abs(hash(original)))
        d.mkdir()
        (d / "source.md").write_text(original + "\n", encoding="utf-8")
        index = SourceFileIndex([tmp_path / d.name])
        _, title, line_no, headers, cleanups = index.resolve(d.name, None)
        assert title == expected
        assert line_no == 1 and headers == []
        assert cleanups and cleanups[0]["outcome"] == "stripped_page_marker"
        assert cleanups[0]["original_text"] == original
        assert cleanups[0]["cleaned_text"] == expected
        assert cleanups[0]["rule_version"] == "sdp-extract-v3"
        assert cleanups[0]["removed_positions"]


def test_v3_pure_page_headers_and_standalone_markers(tmp_path):
    for marker in ("第1页", "第 1 页", "第1页/共10页", "第1页（共10页）", "第1页，共10页",
                   "（第1页）", "- 第1页 -", "Page 1", "Page 1 of 10", "1 / 10",
                   "1 of 10", "- 1 -", "— 1 —"):
        d = tmp_path / marker.replace("/", "_").replace(" ", "_")
        d.mkdir()
        (d / "source.md").write_text(marker + "\n\n2025 北京高一数学期中考试\n", encoding="utf-8")
        index = SourceFileIndex([d])
        _, title, line_no, headers, cleanups = index.resolve(d.name, None)
        assert title == "2025 北京高一数学期中考试", (marker, title)
        assert line_no == 3, (marker, line_no)
        assert headers and headers[0]["line_number"] == 1
        assert cleanups[0]["outcome"] == "skipped_page_header"
        assert cleanups[0]["removed_positions"]


def test_f1_fallback_warnings_enter_final_manifest(tmp_path, monkeypatch):
    import strict_adapter.source_document_projection as proj
    r1, r2 = tmp_path / "r1" / "g10-x", tmp_path / "r2" / "g10-x"
    r1.mkdir(parents=True); r2.mkdir(parents=True)
    (r1 / "source.md").write_text("2026 北京四中高一（上）期中\n", encoding="utf-8")
    (r2 / "source.md").write_text("2026 北京四中高一（上）期中\n", encoding="utf-8")
    monkeypatch.setattr(proj, "_load_candidate_sources", lambda engine: {
        "g10-x": {"grades": set(), "subjects": set(), "md_locators": set(), "manifest_locators": set()}
    })
    monkeypatch.setattr(proj, "_load_primary_instances", lambda engine: ({"q1": "g10-x"}, {"g10-x"}, 0))
    monkeypatch.setattr(proj, "_load_visibility", lambda engine: ({}, 0, ["q-bad"]))
    _, manifest = build_projection_payload(None, [tmp_path / "r1", tmp_path / "r2"])
    assert any("multiple indexed candidates" in w for w in manifest["warnings"])
    assert any("malformed multiple-published" in w for w in manifest["warnings"])
    assert len(manifest["warnings"]) == len(set(manifest["warnings"]))
    assert manifest["warnings"].count(next(w for w in manifest["warnings"] if "multiple indexed candidates" in w)) == 1


def test_f1_single_candidate_has_no_multi_candidate_warning(tmp_path, monkeypatch):
    import strict_adapter.source_document_projection as proj
    d = tmp_path / "g10-y"; d.mkdir()
    (d / "source.md").write_text("2026 北京四中高一（上）期中\n", encoding="utf-8")
    monkeypatch.setattr(proj, "_load_candidate_sources", lambda engine: {
        "g10-y": {"grades": set(), "subjects": set(), "md_locators": set(), "manifest_locators": set()}
    })
    monkeypatch.setattr(proj, "_load_primary_instances", lambda engine: ({}, {"g10-y"}, 0))
    monkeypatch.setattr(proj, "_load_visibility", lambda engine: ({}, 0, []))
    _, manifest = build_projection_payload(None, [tmp_path])
    assert not any("multiple indexed candidates" in w for w in manifest["warnings"])


def test_lk_strict_runtime_schema_rejects_extra_and_bad_enums(tmp_path):
    rec = _record()
    bad = dict(rec, extra_field=1)
    with pytest.raises(SummaryProjectionIncomplete):
        _validate_records([bad], expected_ids={"src-1"})
    bad = dict(rec, conflicts=[{"field": "grade", "chosen_value": "高一",
                                "chosen_source": "source_md_first_line", "rejected_value": "高二",
                                "rejected_source": "candidate_source", "rule_version": "sdp-extract-v1",
                                "resolution": "resolved", "extra": 1}])
    with pytest.raises(SummaryProjectionIncomplete):
        _validate_records([bad], expected_ids={"src-1"})
    bad = dict(rec, field_provenance={"grade": {"source": "source_md_first_line", "rule_version": "v1",
                                                "raw_value": "高一", "extra": 1}})
    with pytest.raises(SummaryProjectionIncomplete):
        _validate_records([bad], expected_ids={"src-1"})
    bad = dict(rec, source_file_status="not-a-status")
    with pytest.raises(SummaryProjectionIncomplete):
        _validate_records([bad], expected_ids={"src-1"})
    bad_manifest = _manifest("bad")
    bad_manifest["extra"] = 1
    with pytest.raises(SummaryProjectionIncomplete):
        _validate_manifest(bad_manifest)
    # duplicate/conflict enum validation is exercised through publish
    store = ProjectionStore(tmp_path)
    with pytest.raises(SummaryProjectionIncomplete):
        store.publish([dict(rec, conflicts=[{"field": "grade", "chosen_value": "高一",
                                           "chosen_source": "source_md_first_line", "rejected_value": "高二",
                                           "rejected_source": "candidate_source", "rule_version": "v1",
                                           "resolution": "bogus"}])], _manifest("bad2"), expected_ids={"src-1"})
    assert store.current_pointer() is None


def test_lk_missing_required_nullable_and_reader_fail_closed(tmp_path):
    rec = _record()
    missing = dict(rec); missing.pop("grade")
    with pytest.raises(SummaryProjectionIncomplete):
        _validate_records([missing], expected_ids={"src-1"})
    nullable = dict(rec, paper_title=None, grade=None, school=None, academic_year=None)
    nullable["unknown_fields"] = ["paper_title", "grade", "school", "academic_year"]
    _validate_records([nullable], expected_ids={"src-1"})
    manifest = _manifest("bad-missing"); manifest.pop("warnings")
    with pytest.raises(SummaryProjectionIncomplete):
        _validate_manifest(manifest)
    engine = create_engine("sqlite://")
    with engine.begin() as c:
        c.execute(text("create table qcore_state_history (id integer primary key)"))
        c.execute(text("insert into qcore_state_history (id) values (5)"))
    store = ProjectionStore(tmp_path)
    fixed = datetime(2026, 12, 30, 1, tzinfo=timezone.utc)
    store.publish([rec], _manifest("valid", 5, now=fixed, valid_for=3600), expected_ids={"src-1"})
    reader = SourceDocumentSummaryReader(engine, tmp_path, now_fn=lambda: fixed)
    assert reader()["total"] == 1
    # Inject an undefined key into the published record file: reader must fail closed.
    path = store.version_dir("valid") / "records.jsonl"
    row = json.loads(path.read_text(encoding="utf-8").splitlines()[0])
    row["extra_field"] = 1
    path.write_text(json.dumps(row) + "\n", encoding="utf-8")
    reader2 = SourceDocumentSummaryReader(engine, tmp_path, now_fn=lambda: fixed)
    with pytest.raises(SummaryProjectionError):
        reader2()


def test_store_publish_checksum_rollback_and_failure_protection(tmp_path):
    store = ProjectionStore(tmp_path)
    rec = _record()
    m = _manifest("v1")
    store.publish([rec], m, expected_ids={"src-1"})
    manifest, records, pointer = store.load_current()
    assert pointer["projection_version"] == "v1"
    assert records[0]["published_count"] == 1
    # publish v2 then rollback
    m2 = _manifest("v2", watermark=6)
    store.publish([rec], m2, expected_ids={"src-1"})
    assert store.current_pointer()["projection_version"] == "v2"
    store.rollback("v1")
    assert store.current_pointer()["projection_version"] == "v1"
    # failed validation must not replace current
    bad = dict(rec, published_by_subject={"历史": 99})
    with pytest.raises(SummaryProjectionIncomplete):
        store.publish([bad], _manifest("v3"), expected_ids={"src-1"})
    assert store.current_pointer()["projection_version"] == "v1"
    # corrupt records must not load
    (store.version_dir("v1") / "records.jsonl").write_text("not-json\n", encoding="utf-8")
    with pytest.raises(SummaryProjectionError):
        store.load_current()


def test_generation_lock_prevents_concurrent_writer(tmp_path):
    store = ProjectionStore(tmp_path)
    store.acquire_lock()
    with pytest.raises(RuntimeError):
        store.acquire_lock(timeout=0.01)
    store.release_lock()
    store.acquire_lock(timeout=0.01)
    store.release_lock()


def test_summary_reader_and_errors(tmp_path):
    engine = create_engine("sqlite://")
    with engine.begin() as c:
        c.execute(text("create table qcore_state_history (id integer primary key)"))
        c.execute(text("insert into qcore_state_history (id) values (5)"))
    store = ProjectionStore(tmp_path)
    fixed = datetime(2026, 12, 30, 1, tzinfo=timezone.utc)
    store.publish([_record()], _manifest("v1", 5, now=fixed, valid_for=3600), expected_ids={"src-1"})
    reader = SourceDocumentSummaryReader(engine, tmp_path, now_fn=lambda: fixed)
    result = reader()
    assert result["total"] == 1
    assert result["by_grade"] == {"高一": 1}
    assert result["by_exam_type"] == {"期末": 1}
    assert result["by_question_type"] == {"single_choice": 1}
    assert sum(result["by_subject"].values()) == result["total"]
    # stale by age
    late = SourceDocumentSummaryReader(engine, tmp_path,
                                       now_fn=lambda: fixed + timedelta(seconds=7200))
    with pytest.raises(SummaryProjectionStale):
        late()
    # watermark change
    with engine.begin() as c:
        c.execute(text("insert into qcore_state_history (id) values (6)"))
    with pytest.raises(SummaryProjectionStale):
        reader()
    # missing projection
    empty = SourceDocumentSummaryReader(engine, tmp_path / "missing", now_fn=lambda: fixed)
    with pytest.raises(SummaryProjectionError):
        empty()


def test_summary_api_contract_no_store_and_503():
    app = create_student_app(
        lambda limit=50, offset=0: [],
        summary_reader=lambda: {
            "schema_version": "qcore-student-summary-v1",
            "projection_version": "v1",
            "total": 0,
            "by_subject": {}, "by_grade": {}, "by_exam_type": {}, "by_question_type": {},
        },
    )
    client = TestClient(app)
    r = client.get("/student/summary")
    assert r.status_code == 200
    assert r.headers.get("cache-control") == "no-store"

    def stale():
        raise SummaryProjectionStale("projection stale")

    app2 = create_student_app(lambda limit=50, offset=0: [], summary_reader=stale)
    r2 = TestClient(app2).get("/student/summary")
    assert r2.status_code == 503
    assert r2.headers.get("cache-control") == "no-store"
    assert r2.json()["code"] == "projection_stale"
    app3 = create_student_app(lambda limit=50, offset=0: [])
    r3 = TestClient(app3).get("/student/summary")
    assert r3.status_code == 503
    assert r3.json()["code"] == "projection_unavailable"
