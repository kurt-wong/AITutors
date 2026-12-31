"""QCore Source Document versioned read-only projection and summary reader.

Design baseline: 2026-12-10 Source Document consensus and the approved v1 design
(``.workspaces/aitutors-qcore-source-document-projection-design-and-acceptance-contract-01``).

This module is deliberately DB-write-free: the generator only reads QCore tables and source
files; projection output is written to a QCore-owned file directory.
"""

from __future__ import annotations

import hashlib
import json
import os
import re
import time
import uuid
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any, Iterable

from sqlalchemy import text

PROJECTION_SCHEMA_VERSION = "qcore-source-document-projection-v1"
EXTRACTION_RULE_VERSION = "sdp-extract-v3"
SUMMARY_SCHEMA_VERSION = "qcore-student-summary-v1"
UNKNOWN_BUCKET = "unknown"
DEFAULT_VALID_FOR_SECONDS = 7 * 24 * 3600
DEFAULT_PROJECTION_ROOT = Path.home() / ".aitutors" / "qcore-source-document-projection"
PROJECTION_ROOT_ENV = "QCORE_SOURCE_DOCUMENT_PROJECTION_ROOT"

_UNIT_SUFFIX = re.compile(r"/(?:Q|U)\d+$")
_HEADER_TITLE_EVIDENCE = re.compile(r"(中学|附中|实验|大学|学校|学年|学年度|学段|考生须知|\d{4})")
_HEADER_GENERIC_TOKENS = (
    "思想政治", "道德与法治", "高一年级", "高二年级", "高三年级", "高一", "高二", "高三",
    "语文", "数学", "英语", "物理", "化学", "生物", "历史", "地理", "政治", "科学",
    "综合", "试卷", "试题", "答案", "A卷", "B卷", "年级", "学科", "月考", "期中", "期末",
    "开学测", "诊断", "测试", "考试", "阶段", "落实", "第", "页", "共", "全卷", "总", "月",
)
# v3 page-marker patterns: order matters (longer/structured markers first).
_PAGE_MARKER_PATTERNS: tuple[tuple[str, re.Pattern[str]], ...] = (
    ("zh_total_then_page", re.compile(r"(?:共|全卷共|总)\s*[0-9]*\s*页?\s*第\s*[0-9]+\s*页")),
    ("zh_page_paren_total", re.compile(r"第\s*[0-9]+\s*页\s*[（(]\s*(?:共|全卷共|总)\s*[0-9]*\s*页?\s*[）)]")),
    ("zh_page_total", re.compile(r"第\s*[0-9]+\s*页\s*[/／,，、]?\s*(?:共|全卷共|总)\s*[0-9]*\s*页?")),
    ("zh_page_paren", re.compile(r"[（(]\s*第\s*[0-9]+\s*页\s*[）)]")),
    ("dash_zh_page", re.compile(r"[-—–]\s*第\s*[0-9]+\s*页\s*[-—–]")),
    ("zh_page", re.compile(r"第\s*[0-9]+\s*页")),
    ("en_page_of", re.compile(r"\bPage\s*\d+\s*(?:of|/)\s*\d+\b", re.I)),
    ("en_page", re.compile(r"\bPage\s*\d+\b", re.I)),
    ("en_num_of", re.compile(r"(?<![\dA-Za-z])\d{1,3}\s+of\s+\d{1,3}(?![\dA-Za-z])", re.I)),
    ("en_num_slash", re.compile(r"(?<![\dA-Za-z])\d{1,3}\s*/\s*\d{1,3}(?![\dA-Za-z])")),
    ("dash_num", re.compile(r"(?<![\dA-Za-z])[-—–]\s*\d{1,3}\s*[-—–](?![\dA-Za-z])")),
)
_YEAR = re.compile(r"(?<!\d)(20\d{2})(?!\d)")
_GRADE = re.compile(r"(高一|高二|高三)")
_SEMESTER = re.compile(r"(?:[（(]\s*(上|下)\s*[）)]|(上|下)学期)")
_EXAM_ORDER = (
    "学业水平", "合格考", "高考", "联考", "模拟", "统练", "周测",
    "单元", "专题", "月考", "期中", "期末", "竞赛",
)
_REGIONS = (
    "全国", "北京", "上海", "天津", "重庆", "河北", "山西", "辽宁", "吉林", "黑龙江",
    "江苏", "浙江", "安徽", "福建", "江西", "山东", "河南", "湖北", "湖南", "广东",
    "海南", "四川", "贵州", "云南", "陕西", "甘肃", "青海", "内蒙古", "广西", "西藏",
    "宁夏", "新疆", "香港", "澳门", "台湾",
)
_SCHOOL = re.compile(
    r"([\u4e00-\u9fffA-Za-z0-9]{2,24}(?:中学|一中|学校|附中|实验学校|小学|高中))"
)


class SummaryProjectionError(Exception):
    code = "projection_unavailable"
    detail = "projection unavailable"


class SummaryProjectionStale(SummaryProjectionError):
    code = "projection_stale"
    detail = "projection stale"


class SummaryProjectionIncomplete(SummaryProjectionError):
    code = "projection_incomplete"
    detail = "projection incomplete"


def normalize_source_document_id(value: str | None) -> str:
    """Canonical Source Document key: only terminal /Q<n> or /U<n> is stripped."""
    return _UNIT_SUFFIX.sub("", str(value or "").strip())


def projection_root_from_env() -> Path:
    raw = os.environ.get(PROJECTION_ROOT_ENV, "").strip()
    return Path(raw) if raw else DEFAULT_PROJECTION_ROOT


def _strip_page_markers(value: str) -> tuple[str, list[dict[str, Any]]]:
    """Remove explicit page markers anywhere in a title line; preserve all other text."""
    spans: list[dict[str, Any]] = []
    patterns: list[str] = []
    occupied: list[tuple[int, int]] = []
    for name, pattern in _PAGE_MARKER_PATTERNS:
        for match in pattern.finditer(value):
            a, b = match.span()
            if any(not (b <= x or a >= y) for x, y in occupied):
                continue
            occupied.append((a, b))
            spans.append({"start": a, "end": b, "text": match.group(0), "pattern": name})
            if name not in patterns:
                patterns.append(name)
    if not spans:
        return value.strip(), []
    chars = list(value)
    for s in spans:
        for i in range(s["start"], s["end"]):
            chars[i] = ""
    cleaned = re.sub(r"\s+", " ", "".join(chars)).strip()
    cleaned = re.sub(r"^[\-—–,，;；:：]+\s*", "", cleaned)
    cleaned = re.sub(r"\s*[\-—–,，;；:：]+$", "", cleaned)
    cleaned = cleaned.strip()
    for s in spans:
        s["pattern"] = s["pattern"]
    return cleaned, spans


def _is_header_only_text(cleaned: str) -> bool:
    """True when cleanup left only page/grade/subject boilerplate, not a paper title."""
    if not cleaned:
        return True
    # A/B/C paper variant is a real title component (e.g. 高一数学（B 卷）).
    if re.search(r"[ABC]\s*卷", cleaned):
        return False
    if _HEADER_TITLE_EVIDENCE.search(cleaned):
        return False
    if re.search(r"[A-Za-z]{3,}", cleaned):
        return False
    remainder = cleaned
    for token in sorted(_HEADER_GENERIC_TOKENS, key=len, reverse=True):
        remainder = remainder.replace(token, "")
    remainder = re.sub(r"[()（）\[\]【】，,、/／\-\s:：0-9A-Za-z]", "", remainder)
    return remainder == ""


def _make_cleanup_event(source_document_id: str, original: str, cleaned: str,
                        line_number: int, spans: list[dict[str, Any]], *,
                        outcome: str, unresolved_reason: str | None = None) -> dict[str, Any]:
    return {
        "source_document_id": source_document_id,
        "original_text": original.strip(),
        "cleaned_text": cleaned,
        "line_number": line_number,
        "removed_positions": [
            {"start": s["start"], "end": s["end"], "text": s["text"]} for s in spans
        ],
        "matched_pattern": ",".join(dict.fromkeys(s["pattern"] for s in spans)),
        "rule_version": EXTRACTION_RULE_VERSION,
        "unresolved_reason": unresolved_reason,
        "outcome": outcome,
    }


def _read_title_evidence(path: Path, source_document_id: str) -> tuple[
    str | None, int | None, list[dict[str, Any]], list[dict[str, Any]]
]:
    """Return (title, line, skipped headers, cleanup events) from source.md."""
    headers: list[dict[str, Any]] = []
    cleanups: list[dict[str, Any]] = []
    try:
        lines = path.read_text(encoding="utf-8", errors="ignore").splitlines()
    except OSError:
        return None, None, headers, cleanups
    for index, raw_line in enumerate(lines, start=1):
        value = raw_line.strip().lstrip("\ufeff")
        if not value:
            continue
        cleaned, spans = _strip_page_markers(value)
        if spans and (not cleaned or _is_header_only_text(cleaned)):
            has_later = any(line.strip() for line in lines[index:])
            if has_later:
                headers.append({"line_number": index, "text": raw_line.strip(), "pattern": "page_header"})
                cleanups.append(_make_cleanup_event(
                    source_document_id, value, "", index, spans, outcome="skipped_page_header"
                ))
                continue
            cleanups.append(_make_cleanup_event(
                source_document_id, value, cleaned, index, spans, outcome="unresolved",
                unresolved_reason="page_header_without_following_title",
            ))
            return None, None, headers, cleanups
        if spans:
            cleanups.append(_make_cleanup_event(
                source_document_id, value, cleaned, index, spans, outcome="stripped_page_marker"
            ))
        return cleaned, index, headers, cleanups
    return None, None, headers, cleanups


def _filename_title(locator: str | None) -> str | None:
    if not locator:
        return None
    name = Path(str(locator)).name
    if name.lower() in {"source.md", "source.pdf", "source.docx", "manifest.json", ""}:
        return None
    for suffix in (".md", ".pdf", ".docx", ".doc", ".json"):
        if name.lower().endswith(suffix):
            name = name[: -len(suffix)]
            break
    name = _UNIT_SUFFIX.sub("", name).strip()
    if name.lower().startswith("g10-") or re.fullmatch(r"[0-9a-f-]{8,}", name):
        return None
    return name or None


def _provenance(source: str, raw: str | None) -> dict[str, Any]:
    return {"source": source, "rule_version": EXTRACTION_RULE_VERSION, "raw_value": raw}


def _conflict(field: str, chosen: str | None, chosen_source: str, rejected: str,
              rejected_source: str, resolution: str = "resolved") -> dict[str, Any]:
    return {
        "field": field, "chosen_value": chosen, "chosen_source": chosen_source,
        "rejected_value": rejected, "rejected_source": rejected_source,
        "rule_version": EXTRACTION_RULE_VERSION, "resolution": resolution,
    }


def _distinct(values: Iterable[str]) -> list[str]:
    return sorted({v for v in values if v})


def extract_metadata_from_text(paper_title: str | None, locator: str | None = None) -> dict[str, Any]:
    """Apply sdp-extract-v1 title/filename rules; return fields/provenance/conflicts/unknown."""
    provenance: dict[str, Any] = {}
    conflicts: list[dict[str, Any]] = []
    fields: dict[str, Any] = {}

    title = (paper_title or "").strip()
    title_source = "source_md_first_line"
    filename = _filename_title(locator)
    if not title:
        title = filename or ""
        title_source = "original_filename" if title else "unknown"

    def choose(field: str, values: list[str], transform=lambda x: x,
               resolution: str = "resolved", chosen: str | None = None) -> Any:
        distinct = _distinct(values)
        if not distinct:
            fields[field] = None
            provenance[field] = _provenance("unknown", None)
            return None
        if chosen is not None:
            value = chosen
        elif len(distinct) == 1:
            value = distinct[0]
        else:
            fields[field] = None
            provenance[field] = _provenance(title_source, title or None)
            for v in distinct:
                conflicts.append(_conflict(field, None, "unknown", v, title_source, "unknown"))
            return None
        fields[field] = transform(value)
        provenance[field] = _provenance(title_source, value)
        for v in distinct:
            if v != value:
                conflicts.append(_conflict(field, str(transform(value)), title_source, v, title_source, resolution))
        return value

    fields["paper_title"] = title or None
    provenance["paper_title"] = _provenance(title_source, title or None)

    years = _YEAR.findall(title)
    y = choose("academic_year", years, lambda x: int(x))
    if y is not None:
        fields["academic_year"] = int(y)
    grades = _GRADE.findall(title)
    choose("grade", grades)
    exam_matches = [k for k in _EXAM_ORDER if k in title]
    chosen_exam = exam_matches[0] if exam_matches else None
    choose("exam_type", exam_matches, chosen=chosen_exam,
           resolution="precedence" if len(exam_matches) > 1 else "resolved")
    sem_values = [a or b for a, b in _SEMESTER.findall(title)]
    choose("semester", sem_values)
    region_matches = [r for r in _REGIONS if r in title]
    choose("region", region_matches)
    school_matches = _SCHOOL.findall(title)
    # A school match may contain a trailing parenthetical/region prefix; keep the explicit match.
    choose("school", school_matches)

    unknown_fields = [k for k in fields if fields[k] is None]
    return {
        "fields": fields,
        "field_provenance": provenance,
        "conflicts": conflicts,
        "unknown_fields": unknown_fields,
        "source": title_source,
        "title": title or None,
    }


class SourceFileIndex:
    """Index source.md files under explicit roots; used only by the generator."""

    def __init__(self, roots: Iterable[str | Path]):
        self.roots = [Path(r) for r in roots]
        self.by_parent: dict[str, list[Path]] = {}
        self.warnings: list[str] = []
        for root in self.roots:
            if not root.exists():
                self.warnings.append(f"source root missing: {root}")
                continue
            for path in sorted(root.rglob("source.md")):
                if not path.is_file():
                    continue
                key = path.parent.name
                self.by_parent.setdefault(key, []).append(path)

    def resolve(self, canonical_id: str, locator: str | None) -> tuple[
        Path | None, str | None, int | None, list[dict[str, Any]], list[dict[str, Any]]
    ]:
        if locator:
            p = Path(str(locator))
            if p.is_file():
                title, line, headers, cleanups = _read_title_evidence(p, canonical_id)
                return p, title, line, headers, cleanups
        paths = self.by_parent.get(canonical_id) or []
        if paths:
            p = sorted(paths)[0]
            if len(paths) > 1:
                self.warnings.append(
                    f"source.md locator missing and multiple indexed candidates for {canonical_id}; "
                    f"used {p} (of {len(paths)})"
                )
            title, line, headers, cleanups = _read_title_evidence(p, canonical_id)
            return p, title, line, headers, cleanups
        return None, None, None, [], []


def _validate_records(records: list[dict[str, Any]], expected_ids: set[str] | None = None) -> None:
    record_fields = {
        "normalized_source_document_id", "paper_title", "subject", "grade", "academic_year",
        "semester", "exam_type", "region", "school", "question_count", "published_count",
        "published_by_subject", "published_by_question_type", "source_file_status",
        "field_provenance", "conflicts", "unknown_fields", "title_line_number", "header_lines",
        "title_cleanup",
    }
    field_source_fields = {"source", "rule_version", "raw_value"}
    field_source_sources = {"source_md_first_line", "original_filename", "candidate_source", "qcore_published", "unknown"}
    conflict_fields = {"field", "chosen_value", "chosen_source", "rejected_value", "rejected_source", "rule_version", "resolution", "note"}
    conflict_sources = {"source_md_first_line", "original_filename", "candidate_source", "qcore_published"}
    conflict_resolutions = {"resolved", "precedence", "unknown", "needs_review"}
    unknown_names = {"paper_title", "subject", "grade", "academic_year", "semester", "exam_type", "region", "school"}
    seen: set[str] = set()
    for rec in records:
        if not isinstance(rec, dict):
            raise SummaryProjectionIncomplete("record is not an object")
        extra = set(rec) - record_fields
        if extra:
            raise SummaryProjectionIncomplete(f"record contains extra fields: {sorted(extra)}")
        sid = rec.get("normalized_source_document_id")
        if not isinstance(sid, str) or not sid:
            raise SummaryProjectionIncomplete("record missing normalized_source_document_id")
        if sid in seen:
            raise SummaryProjectionIncomplete(f"duplicate normalized_source_document_id: {sid}")
        seen.add(sid)
        if not isinstance(rec.get("published_count"), int) or rec["published_count"] < 0:
            raise SummaryProjectionIncomplete(f"invalid published_count for {sid}")
        if not isinstance(rec.get("question_count"), int) or rec["question_count"] < 0:
            raise SummaryProjectionIncomplete(f"invalid question_count for {sid}")
        if rec["published_count"] > rec["question_count"]:
            raise SummaryProjectionIncomplete(f"published_count > question_count for {sid}")
        subj = rec.get("published_by_subject")
        types = rec.get("published_by_question_type")
        if not isinstance(subj, dict) or not isinstance(types, dict):
            raise SummaryProjectionIncomplete(f"missing derived maps for {sid}")
        if sum(int(v) for v in subj.values()) != rec["published_count"]:
            raise SummaryProjectionIncomplete(f"published_by_subject sum mismatch for {sid}")
        if sum(int(v) for v in types.values()) != rec["published_count"]:
            raise SummaryProjectionIncomplete(f"published_by_question_type sum mismatch for {sid}")
        for key in ("paper_title", "subject", "grade", "academic_year", "semester", "exam_type",
                    "region", "school", "question_count", "published_count",
                    "published_by_subject", "published_by_question_type", "source_file_status",
                    "field_provenance", "conflicts", "unknown_fields"):
            if key not in rec:
                raise SummaryProjectionIncomplete(f"record {sid} missing {key}")
        if rec["source_file_status"] not in {
            "source_md_ok", "filename_fallback", "source_file_missing", "candidate_ref_missing", "no_metadata"
        }:
            raise SummaryProjectionIncomplete(f"invalid source_file_status for {sid}")
        for name in ("paper_title", "subject", "grade", "semester", "exam_type", "region", "school"):
            if rec[name] is not None and not isinstance(rec[name], str):
                raise SummaryProjectionIncomplete(f"invalid {name} type for {sid}")
        if rec["academic_year"] is not None and not isinstance(rec["academic_year"], int):
            raise SummaryProjectionIncomplete(f"invalid academic_year type for {sid}")
        if not isinstance(rec["field_provenance"], dict):
            raise SummaryProjectionIncomplete(f"invalid field_provenance for {sid}")
        for name, value in rec["field_provenance"].items():
            if not isinstance(value, dict) or set(value) - field_source_fields or not {"source", "rule_version"} <= set(value):
                raise SummaryProjectionIncomplete(f"invalid field_provenance entry {name} for {sid}")
            if value["source"] not in field_source_sources:
                raise SummaryProjectionIncomplete(f"invalid field_provenance source {name} for {sid}")
        if not isinstance(rec["conflicts"], list):
            raise SummaryProjectionIncomplete(f"invalid conflicts for {sid}")
        for conflict in rec["conflicts"]:
            if not isinstance(conflict, dict) or set(conflict) - conflict_fields:
                raise SummaryProjectionIncomplete(f"invalid conflict object for {sid}")
            if not {"field", "chosen_value", "chosen_source", "rejected_value", "rejected_source", "rule_version", "resolution"} <= set(conflict):
                raise SummaryProjectionIncomplete(f"conflict missing required fields for {sid}")
            if conflict["chosen_source"] not in conflict_sources | {"unknown"}:
                raise SummaryProjectionIncomplete(f"invalid conflict chosen_source for {sid}")
            if conflict["rejected_source"] not in conflict_sources:
                raise SummaryProjectionIncomplete(f"invalid conflict rejected_source for {sid}")
            if conflict["resolution"] not in conflict_resolutions:
                raise SummaryProjectionIncomplete(f"invalid conflict resolution for {sid}")
        if not isinstance(rec["unknown_fields"], list) or set(rec["unknown_fields"]) - unknown_names:
            raise SummaryProjectionIncomplete(f"invalid unknown_fields for {sid}")
        if "title_line_number" in rec and rec["title_line_number"] is not None and not isinstance(rec["title_line_number"], int):
            raise SummaryProjectionIncomplete(f"invalid title_line_number for {sid}")
        if "header_lines" in rec:
            if not isinstance(rec["header_lines"], list):
                raise SummaryProjectionIncomplete(f"invalid header_lines for {sid}")
            for h in rec["header_lines"]:
                if not isinstance(h, dict) or set(h) != {"line_number", "text", "pattern"}:
                    raise SummaryProjectionIncomplete(f"invalid header line for {sid}")
                if not isinstance(h["line_number"], int) or not isinstance(h["text"], str) or h["pattern"] != "page_header":
                    raise SummaryProjectionIncomplete(f"invalid header line value for {sid}")
        if "title_cleanup" in rec:
            if not isinstance(rec["title_cleanup"], list):
                raise SummaryProjectionIncomplete(f"invalid title_cleanup for {sid}")
            cleanup_required = {
                "source_document_id", "original_text", "cleaned_text", "line_number",
                "removed_positions", "matched_pattern", "rule_version", "unresolved_reason", "outcome",
            }
            for event in rec["title_cleanup"]:
                if not isinstance(event, dict) or set(event) != cleanup_required:
                    raise SummaryProjectionIncomplete(f"invalid title_cleanup object for {sid}")
                if event["outcome"] not in {"skipped_page_header", "stripped_page_marker", "unresolved"}:
                    raise SummaryProjectionIncomplete(f"invalid title_cleanup outcome for {sid}")
                if not isinstance(event["line_number"], int) or event["line_number"] < 1:
                    raise SummaryProjectionIncomplete(f"invalid title_cleanup line for {sid}")
                if not isinstance(event["removed_positions"], list):
                    raise SummaryProjectionIncomplete(f"invalid removed_positions for {sid}")
                for pos in event["removed_positions"]:
                    if not isinstance(pos, dict) or set(pos) != {"start", "end", "text"}:
                        raise SummaryProjectionIncomplete(f"invalid removed position for {sid}")
                    if not isinstance(pos["start"], int) or not isinstance(pos["end"], int) or pos["start"] < 0 or pos["end"] < pos["start"]:
                        raise SummaryProjectionIncomplete(f"invalid removed span for {sid}")
                if not isinstance(event["original_text"], str) or not isinstance(event["cleaned_text"], str):
                    raise SummaryProjectionIncomplete(f"invalid title_cleanup text for {sid}")
                if not isinstance(event["rule_version"], str) or not isinstance(event["matched_pattern"], str):
                    raise SummaryProjectionIncomplete(f"invalid title_cleanup metadata for {sid}")
                if event["unresolved_reason"] is not None and not isinstance(event["unresolved_reason"], str):
                    raise SummaryProjectionIncomplete(f"invalid unresolved_reason for {sid}")
    if expected_ids is not None and seen != expected_ids:
        missing = expected_ids - seen
        extra = seen - expected_ids
        raise SummaryProjectionIncomplete(
            f"record inventory mismatch missing={len(missing)} extra={len(extra)}"
        )


def _validate_manifest(manifest: dict[str, Any]) -> None:
    fields = {
        "projection_schema_version", "extraction_rule_version", "projection_version", "generation_id",
        "generated_at", "source_roots", "source_document_count", "record_count",
        "source_inventory_hash", "generation_status", "warnings", "errors",
        "previous_projection_version", "published_state_watermark", "valid_until",
        "stale_after_seconds", "checksums",
    }
    if not isinstance(manifest, dict) or set(manifest) - fields:
        raise SummaryProjectionIncomplete("manifest contains extra fields")
    required = {
        "projection_schema_version", "extraction_rule_version", "projection_version", "generation_id",
        "generated_at", "source_roots", "source_document_count", "record_count",
        "source_inventory_hash", "generation_status", "warnings", "errors",
        "previous_projection_version", "published_state_watermark", "valid_until",
        "stale_after_seconds", "checksums",
    }
    if not required <= set(manifest):
        raise SummaryProjectionIncomplete("manifest missing required fields")
    if manifest["projection_schema_version"] != PROJECTION_SCHEMA_VERSION:
        raise SummaryProjectionIncomplete("manifest schema version mismatch")
    if manifest["generation_status"] not in {"valid", "invalid", "partial", "failed"}:
        raise SummaryProjectionIncomplete("manifest invalid generation_status")
    if not isinstance(manifest["warnings"], list) or not all(isinstance(x, str) for x in manifest["warnings"]):
        raise SummaryProjectionIncomplete("manifest warnings must be strings")
    if not isinstance(manifest["errors"], list) or not all(isinstance(x, str) for x in manifest["errors"]):
        raise SummaryProjectionIncomplete("manifest errors must be strings")
    if not isinstance(manifest["checksums"], dict) or not isinstance(manifest["checksums"].get("records_sha256"), str):
        raise SummaryProjectionIncomplete("manifest checksums invalid")
    for key in ("source_document_count", "record_count", "published_state_watermark"):
        if not isinstance(manifest[key], int) or manifest[key] < 0:
            raise SummaryProjectionIncomplete(f"manifest {key} invalid")
    if not isinstance(manifest["projection_version"], str) or not manifest["projection_version"]:
        raise SummaryProjectionIncomplete("manifest projection_version invalid")
    if not isinstance(manifest["generated_at"], str) or not isinstance(manifest["valid_until"], (str, type(None))):
        raise SummaryProjectionIncomplete("manifest timestamps invalid")
    if not isinstance(manifest["source_roots"], list) or not all(isinstance(x, str) for x in manifest["source_roots"]):
        raise SummaryProjectionIncomplete("manifest source_roots invalid")


def _records_bytes(records: list[dict[str, Any]]) -> bytes:
    lines = [json.dumps(r, ensure_ascii=False, sort_keys=True, separators=(",", ":")) for r in records]
    return ("\n".join(lines) + ("\n" if lines else "")).encode("utf-8")


class ProjectionStore:
    """Immutable versioned projection directory with atomic current pointer."""

    def __init__(self, root: str | Path):
        self.root = Path(root)
        self.versions = self.root / "versions"
        self.staging = self.root / ".staging"
        self.current_path = self.root / "current.json"
        self.lock_path = self.root / ".generation.lock"

    def _ensure(self) -> None:
        self.versions.mkdir(parents=True, exist_ok=True)
        self.staging.mkdir(parents=True, exist_ok=True)

    def acquire_lock(self, timeout: float = 0.0) -> None:
        self._ensure()
        deadline = time.monotonic() + max(0.0, timeout)
        while True:
            try:
                fd = os.open(str(self.lock_path), os.O_CREAT | os.O_EXCL | os.O_WRONLY)
                os.write(fd, f"{os.getpid()} {datetime.now(timezone.utc).isoformat()}\n".encode())
                os.close(fd)
                return
            except FileExistsError:
                if time.monotonic() >= deadline:
                    raise RuntimeError("projection generation lock is held")
                time.sleep(0.1)

    def release_lock(self) -> None:
        try:
            self.lock_path.unlink()
        except FileNotFoundError:
            pass

    def current_pointer(self) -> dict[str, Any] | None:
        if not self.current_path.is_file():
            return None
        return json.loads(self.current_path.read_text(encoding="utf-8"))

    def version_dir(self, version: str) -> Path:
        return self.versions / version

    def publish(self, records: list[dict[str, Any]], manifest: dict[str, Any],
                expected_ids: set[str] | None = None) -> dict[str, Any]:
        self._ensure()
        _validate_records(records, expected_ids)
        records_bytes = _records_bytes(records)
        records_sha = hashlib.sha256(records_bytes).hexdigest()
        manifest = dict(manifest)
        manifest["checksums"] = {"records_sha256": records_sha}
        manifest["record_count"] = len(records)
        _validate_manifest(manifest)
        version = manifest["projection_version"]
        target = self.version_dir(version)
        if target.exists():
            raise RuntimeError(f"projection version already exists: {version}")
        stage = self.staging / f"{version}-{uuid.uuid4().hex[:8]}"
        stage.mkdir(parents=True, exist_ok=False)
        try:
            (stage / "records.jsonl").write_bytes(records_bytes)
            (stage / "manifest.json").write_text(
                json.dumps(manifest, ensure_ascii=False, sort_keys=True, indent=2), encoding="utf-8"
            )
            (stage / "checksums.sha256").write_text(f"{records_sha}  records.jsonl\n", encoding="utf-8")
            self.versions.mkdir(parents=True, exist_ok=True)
            os.replace(stage, target)
        finally:
            if stage.exists():
                import shutil
                shutil.rmtree(stage, ignore_errors=True)
        pointer = {
            "projection_version": version,
            "manifest_sha256": hashlib.sha256((target / "manifest.json").read_bytes()).hexdigest(),
            "published_at": datetime.now(timezone.utc).isoformat(),
            "published_by_rule_version": EXTRACTION_RULE_VERSION,
        }
        tmp = self.current_path.with_suffix(".json.tmp")
        tmp.write_text(json.dumps(pointer, ensure_ascii=False, indent=2), encoding="utf-8")
        os.replace(tmp, self.current_path)
        return manifest

    def load_current(self) -> tuple[dict[str, Any], list[dict[str, Any]], dict[str, Any]]:
        pointer = self.current_pointer()
        if not pointer or not pointer.get("projection_version"):
            raise SummaryProjectionError("projection unavailable")
        version = pointer["projection_version"]
        target = self.version_dir(version)
        manifest_path = target / "manifest.json"
        records_path = target / "records.jsonl"
        try:
            raw_manifest = manifest_path.read_bytes()
            manifest = json.loads(raw_manifest.decode("utf-8"))
            if hashlib.sha256(raw_manifest).hexdigest() != pointer.get("manifest_sha256"):
                raise SummaryProjectionError("projection manifest checksum mismatch")
            records = [json.loads(line) for line in records_path.read_text(encoding="utf-8").splitlines() if line.strip()]
            if hashlib.sha256(records_path.read_bytes()).hexdigest() != manifest.get("checksums", {}).get("records_sha256"):
                raise SummaryProjectionError("projection records checksum mismatch")
            if manifest.get("projection_schema_version") != PROJECTION_SCHEMA_VERSION:
                raise SummaryProjectionError("projection schema incompatible")
            _validate_manifest(manifest)
            _validate_records(records)
            if manifest.get("record_count") != len(records):
                raise SummaryProjectionIncomplete("manifest record_count mismatch")
            if manifest.get("source_document_count") != len(records):
                raise SummaryProjectionIncomplete("manifest source_document_count mismatch")
            return manifest, records, pointer
        except SummaryProjectionError:
            raise
        except Exception as exc:  # noqa: BLE001
            raise SummaryProjectionError(f"projection invalid: {exc}") from exc

    def rollback(self, version: str) -> dict[str, Any]:
        manifest, records, old_pointer = self._load_version(version)
        _validate_records(records)
        pointer = {
            "projection_version": version,
            "manifest_sha256": hashlib.sha256((self.version_dir(version) / "manifest.json").read_bytes()).hexdigest(),
            "published_at": datetime.now(timezone.utc).isoformat(),
            "published_by_rule_version": manifest.get("extraction_rule_version", EXTRACTION_RULE_VERSION),
        }
        tmp = self.current_path.with_suffix(".json.tmp")
        tmp.write_text(json.dumps(pointer, ensure_ascii=False, indent=2), encoding="utf-8")
        os.replace(tmp, self.current_path)
        return pointer

    def _load_version(self, version: str) -> tuple[dict[str, Any], list[dict[str, Any]], dict[str, Any]]:
        target = self.version_dir(version)
        try:
            manifest = json.loads((target / "manifest.json").read_text(encoding="utf-8"))
            records = [json.loads(x) for x in (target / "records.jsonl").read_text(encoding="utf-8").splitlines() if x.strip()]
        except Exception as exc:  # noqa: BLE001
            raise SummaryProjectionError(f"version unreadable: {exc}") from exc
        return manifest, records, {}

    def cleanup_versions(self, delete_versions: Iterable[str]) -> list[str]:
        """Controlled cleanup: only explicitly named non-current versions are removed."""
        pointer = self.current_pointer() or {}
        current = pointer.get("projection_version")
        removed: list[str] = []
        for version in delete_versions:
            if version == current:
                raise ValueError("cannot delete current projection version")
            target = self.version_dir(version)
            if target.exists():
                import shutil
                shutil.rmtree(target)
                removed.append(version)
        return removed


def _student_subject(source_document_id: str | None) -> str | None:
    try:
        from .student_api import _subject_from_document
    except ImportError:  # pragma: no cover - direct module execution fallback
        from strict_adapter.student_api import _subject_from_document
    return _subject_from_document(source_document_id)


def _load_candidate_sources(engine) -> dict[str, dict[str, Any]]:
    sql = text(
        """
        select distinct
          regexp_replace(regexp_replace(payload->'source'->>'source_document_id', '/Q[0-9]+$', ''), '/U[0-9]+$', '') as canonical,
          payload->'source'->>'grade' as grade,
          payload->'source'->>'subject' as subject,
          payload->'source'->'source_md_ref'->>'locator_uri' as md_locator,
          payload->'source'->'manifest_ref'->>'locator_uri' as manifest_locator
        from qcore_candidates
        """
    )
    out: dict[str, dict[str, Any]] = {}
    with engine.connect() as conn:
        for row in conn.execute(sql):
            sid = normalize_source_document_id(row.canonical)
            if not sid:
                continue
            item = out.setdefault(sid, {"grades": set(), "subjects": set(), "md_locators": set(),
                                        "manifest_locators": set()})
            if row.grade:
                item["grades"].add(str(row.grade))
            if row.subject:
                item["subjects"].add(str(row.subject))
            if row.md_locator:
                item["md_locators"].add(str(row.md_locator))
            if row.manifest_locator:
                item["manifest_locators"].add(str(row.manifest_locator))
    return out


def _load_primary_instances(engine) -> tuple[dict[str, str], set[str], int]:
    """Return question -> canonical primary source, all instance source IDs, orphan count.

    SQL ordering mirrors Student API ``_primary_instance`` key:
    (source_document_id, paper_segment_id or "", ordinal or 1, printed_number or "", instance_id).
    """
    sql = text(
        """
        select question_id::text, source_document_id,
               payload->>'paper_segment_id' as segment,
               ordinal, printed_number, instance_id::text
        from qcore_question_instances
        order by question_id::text, source_document_id,
                 coalesce(payload->>'paper_segment_id', ''),
                 coalesce(ordinal, 1),
                 coalesce(printed_number, ''),
                 instance_id::text
        """
    )
    primary: dict[str, str] = {}
    sources: set[str] = set()
    with engine.connect() as conn:
        for row in conn.execute(sql):
            sid = normalize_source_document_id(row.source_document_id)
            sources.add(sid)
            qid = str(row.question_id)
            if qid not in primary:
                primary[qid] = sid
    with engine.connect() as conn:
        all_questions = conn.execute(text("select count(*) from qcore_questions")).scalar() or 0
    return primary, sources, max(0, int(all_questions) - len(primary))


def _load_visibility(engine) -> tuple[dict[str, str], int, list[str]]:
    """Return published question -> question_type, state-history watermark, malformed IDs.

    This mirrors QuestionAggregate.published_revision(): latest state_history per revision,
    fallback to revision creation state when no history, then exactly one current published
    revision. It is verified against Student API in parity tests.
    """
    revisions: dict[str, list[tuple[str, str, str]]] = {}
    with engine.connect() as conn:
        for row in conn.execute(text(
            "select question_id::text, revision_id::text, payload->>'question_type', "
            "coalesce(state->>'publication', '') from qcore_revisions"
        )):
            revisions.setdefault(str(row[0]), []).append(
                (str(row[1]), str(row[2] or ""), str(row[3] or ""))
            )
        latest: dict[tuple[str, str], str] = {}
        for row in conn.execute(text(
            """
            select distinct on (question_id, snapshot->>'revision_id')
              question_id::text, snapshot->>'revision_id' as revision_id,
              snapshot->>'publication' as publication
            from qcore_state_history
            order by question_id, snapshot->>'revision_id', position desc, id desc
            """
        )):
            latest[(str(row[0]), str(row[1]))] = str(row[2] or "")
        watermark = conn.execute(text("select coalesce(max(id), 0) from qcore_state_history")).scalar() or 0
    published: dict[str, str] = {}
    malformed: list[str] = []
    for qid, revs in revisions.items():
        published_revs = []
        for rid, qtype, creation_pub in revs:
            pub = latest.get((qid, rid), creation_pub)
            if pub == "published":
                published_revs.append((rid, qtype))
        if len(published_revs) > 1:
            malformed.append(qid)
        elif len(published_revs) == 1:
            published[qid] = published_revs[0][1] or ""
    return published, int(watermark), sorted(malformed)


def _source_inventory_hash(sources: set[str], candidates: dict[str, dict[str, Any]],
                           titles: dict[str, str | None]) -> str:
    h = hashlib.sha256()
    for sid in sorted(sources):
        c = candidates.get(sid, {})
        h.update(sid.encode("utf-8"))
        h.update(b"\0")
        h.update("|".join(sorted(c.get("md_locators", set()))).encode("utf-8"))
        h.update(b"\0")
        h.update((titles.get(sid) or "").encode("utf-8"))
        h.update(b"\n")
    h.update(PROJECTION_SCHEMA_VERSION.encode())
    h.update(EXTRACTION_RULE_VERSION.encode())
    return h.hexdigest()


def build_projection_payload(
    engine,
    source_roots: Iterable[str | Path],
    *,
    now: datetime | None = None,
    valid_for_seconds: int = DEFAULT_VALID_FOR_SECONDS,
    previous_projection_version: str | None = None,
) -> tuple[list[dict[str, Any]], dict[str, Any]]:
    """Build a complete projection payload from QCore read-only facts and source files."""
    now = now or datetime.now(timezone.utc)
    if valid_for_seconds <= 0:
        raise ValueError("valid_for_seconds must be positive")
    roots = [Path(r) for r in source_roots]
    candidates = _load_candidate_sources(engine)
    primary, sources, orphan_count = _load_primary_instances(engine)
    published_types, watermark, malformed = _load_visibility(engine)
    index = SourceFileIndex(roots)
    warnings: list[str] = []
    if malformed:
        warnings.append(f"malformed multiple-published questions omitted: {len(malformed)}")
    if orphan_count:
        warnings.append(f"questions without instance omitted from source attribution: {orphan_count}")

    # A published question must have a primary instance/source; fail coverage, never undercount.
    for qid in published_types:
        if qid not in primary:
            raise SummaryProjectionIncomplete("published question has no primary instance/source")

    question_counts: dict[str, int] = {sid: 0 for sid in sources}
    for sid in primary.values():
        question_counts[sid] = question_counts.get(sid, 0) + 1
    published_counts: dict[str, int] = {sid: 0 for sid in sources}
    by_subject: dict[str, dict[str, int]] = {sid: {} for sid in sources}
    by_type: dict[str, dict[str, int]] = {sid: {} for sid in sources}
    for qid, qtype in published_types.items():
        sid = primary.get(qid)
        if sid is None or sid not in sources:
            raise SummaryProjectionIncomplete("published question primary source is not in inventory")
        published_counts[sid] += 1
        subject = _student_subject(sid) or UNKNOWN_BUCKET
        qtype_value = qtype or UNKNOWN_BUCKET
        by_subject[sid][subject] = by_subject[sid].get(subject, 0) + 1
        by_type[sid][qtype_value] = by_type[sid].get(qtype_value, 0) + 1

    titles: dict[str, str | None] = {}
    records: list[dict[str, Any]] = []
    for sid in sorted(sources):
        cand = candidates.get(sid, {})
        locator = sorted(cand.get("md_locators", set()))[0] if cand.get("md_locators") else None
        path, title, title_line_number, header_lines, title_cleanup = index.resolve(sid, locator)
        title_source = "source_md_first_line" if title else "unknown"
        if not title:
            fallback = _filename_title(locator) or _filename_title(sid)
            if fallback:
                title = fallback
                title_source = "original_filename"
        titles[sid] = title
        extracted = extract_metadata_from_text(title, locator)
        fields = extracted["fields"]
        provenance = extracted["field_provenance"]
        conflicts = list(extracted["conflicts"])
        # Candidate grade is evidence, never an override of title/filename priority.
        grade = fields.get("grade")
        if grade:
            for cg in sorted(cand.get("grades", set())):
                if cg != grade:
                    conflicts.append(_conflict("grade", grade, extracted["source"], cg,
                                               "candidate_source", "resolved"))
        subject = _student_subject(sid)
        if subject:
            provenance["subject"] = _provenance("qcore_published", subject)
            for cs in sorted(cand.get("subjects", set())):
                if cs != subject:
                    conflicts.append(_conflict("subject", subject, "qcore_published", cs,
                                               "candidate_source", "resolved"))
        elif len(cand.get("subjects", set())) == 1:
            subject = next(iter(cand["subjects"]))
            provenance["subject"] = _provenance("candidate_source", subject)
        else:
            subject = None
            provenance["subject"] = _provenance("unknown", None)
        fields["subject"] = subject
        unknown_fields = sorted({k for k, v in fields.items() if v is None})
        if not cand:
            status = "candidate_ref_missing"
        elif title_source == "source_md_first_line":
            status = "source_md_ok"
        elif title_source == "original_filename":
            status = "filename_fallback"
        elif path is None:
            status = "source_file_missing"
        else:
            status = "no_metadata"
        records.append({
            "normalized_source_document_id": sid,
            "paper_title": fields.get("paper_title"),
            "subject": subject,
            "grade": fields.get("grade"),
            "academic_year": fields.get("academic_year"),
            "semester": fields.get("semester"),
            "exam_type": fields.get("exam_type"),
            "region": fields.get("region"),
            "school": fields.get("school"),
            "question_count": int(question_counts.get(sid, 0)),
            "published_count": int(published_counts.get(sid, 0)),
            "published_by_subject": by_subject.get(sid, {}),
            "published_by_question_type": by_type.get(sid, {}),
            "source_file_status": status,
            "field_provenance": provenance,
            "conflicts": conflicts,
            "unknown_fields": unknown_fields,
            "title_line_number": title_line_number if title_source == "source_md_first_line" else None,
            "header_lines": header_lines,
            "title_cleanup": title_cleanup,
        })
    # F-1: fold warnings produced during locator resolution into the final manifest,
    # preserving order and avoiding duplicates (including pre-existing warnings).
    for warning in index.warnings:
        if warning not in warnings:
            warnings.append(warning)
    warnings = list(dict.fromkeys(warnings))
    _validate_records(records, sources)
    inventory_hash = _source_inventory_hash(sources, candidates, titles)
    content = json.dumps(records, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode("utf-8")
    content_hash = hashlib.sha256(content).hexdigest()
    version = f"sdp-v1-{now.strftime('%Y%m%dT%H%M%SZ')}-{content_hash[:8]}"
    manifest = {
        "projection_schema_version": PROJECTION_SCHEMA_VERSION,
        "extraction_rule_version": EXTRACTION_RULE_VERSION,
        "projection_version": version,
        "generation_id": str(uuid.uuid4()),
        "generated_at": now.astimezone(timezone.utc).isoformat(),
        "source_roots": [str(r) for r in roots],
        "source_document_count": len(sources),
        "record_count": len(records),
        "source_inventory_hash": inventory_hash,
        "generation_status": "valid",
        "warnings": warnings,
        "errors": [],
        "previous_projection_version": previous_projection_version,
        "published_state_watermark": watermark,
        "valid_until": (now + timedelta(seconds=int(valid_for_seconds))).astimezone(timezone.utc).isoformat(),
        "stale_after_seconds": int(valid_for_seconds),
        "checksums": {},
    }
    return records, manifest


def generate_projection(
    engine,
    store: ProjectionStore,
    source_roots: Iterable[str | Path],
    *,
    now: datetime | None = None,
    valid_for_seconds: int = DEFAULT_VALID_FOR_SECONDS,
    lock_timeout: float = 0.0,
) -> dict[str, Any]:
    """Generate a full projection and publish atomically; failure leaves current untouched."""
    store.acquire_lock(timeout=lock_timeout)
    try:
        current = store.current_pointer() or {}
        previous = current.get("projection_version")
        records, manifest = build_projection_payload(
            engine, source_roots, now=now, valid_for_seconds=valid_for_seconds,
            previous_projection_version=previous,
        )
        return store.publish(records, manifest, expected_ids={
            r["normalized_source_document_id"] for r in records
        })
    finally:
        store.release_lock()


def read_published_state_watermark(engine) -> int:
    with engine.connect() as conn:
        value = conn.execute(text("select coalesce(max(id), 0) from qcore_state_history")).scalar()
    return int(value or 0)


class SourceDocumentSummaryReader:
    """Read-only Summary consumer: current projection + cheap QCore watermark check."""

    def __init__(self, engine, projection_root: str | Path | None = None, *,
                 now_fn=None):
        self.engine = engine
        self.root = Path(projection_root) if projection_root is not None else projection_root_from_env()
        self.store = ProjectionStore(self.root)
        self._now = now_fn or (lambda: datetime.now(timezone.utc))
        self._cache_sig: tuple[str, str] | None = None
        self._cache: tuple[dict[str, Any], list[dict[str, Any]]] | None = None

    def _load(self) -> tuple[dict[str, Any], list[dict[str, Any]]]:
        pointer = self.store.current_pointer()
        if not pointer or not pointer.get("projection_version"):
            raise SummaryProjectionError("projection unavailable")
        sig = (str(pointer.get("projection_version")), str(pointer.get("manifest_sha256")))
        if self._cache is not None and self._cache_sig == sig:
            return self._cache
        try:
            manifest, records, _ = self.store.load_current()
        except SummaryProjectionIncomplete:
            raise
        except SummaryProjectionError:
            raise
        except Exception as exc:  # noqa: BLE001
            raise SummaryProjectionError("projection unavailable") from exc
        if manifest.get("projection_schema_version") != PROJECTION_SCHEMA_VERSION:
            raise SummaryProjectionError("projection unavailable")
        self._cache_sig = sig
        self._cache = (manifest, records)
        return self._cache

    def __call__(self) -> dict[str, Any]:
        manifest, records = self._load()
        if manifest.get("generation_status") != "valid":
            raise SummaryProjectionStale("projection stale")
        try:
            generated_at = datetime.fromisoformat(str(manifest["generated_at"]).replace("Z", "+00:00"))
            valid_until = datetime.fromisoformat(str(manifest["valid_until"]).replace("Z", "+00:00"))
        except Exception as exc:  # noqa: BLE001
            raise SummaryProjectionError("projection unavailable") from exc
        now = self._now()
        if now.tzinfo is None:
            now = now.replace(tzinfo=timezone.utc)
        if now > valid_until:
            raise SummaryProjectionStale("projection stale")
        try:
            watermark = read_published_state_watermark(self.engine)
        except Exception as exc:  # noqa: BLE001
            raise SummaryProjectionError("projection unavailable") from exc
        if watermark != int(manifest.get("published_state_watermark", -1)):
            raise SummaryProjectionStale("projection stale")
        total = 0
        maps = {k: {} for k in ("by_subject", "by_grade", "by_exam_type", "by_question_type")}
        for rec in records:
            pc = int(rec["published_count"])
            total += pc
            for field, bucket in (("grade", "by_grade"), ("exam_type", "by_exam_type")):
                key = rec.get(field) or UNKNOWN_BUCKET
                maps[bucket][key] = maps[bucket].get(key, 0) + pc
            for key, value in rec["published_by_subject"].items():
                key = key or UNKNOWN_BUCKET
                maps["by_subject"][key] = maps["by_subject"].get(key, 0) + int(value)
            for key, value in rec["published_by_question_type"].items():
                key = key or UNKNOWN_BUCKET
                maps["by_question_type"][key] = maps["by_question_type"].get(key, 0) + int(value)
        for name, mapping in maps.items():
            if sum(mapping.values()) != total:
                raise SummaryProjectionIncomplete(f"{name} sum mismatch")
        return {
            "schema_version": SUMMARY_SCHEMA_VERSION,
            "projection_schema_version": manifest["projection_schema_version"],
            "projection_version": manifest["projection_version"],
            "projection_generated_at": generated_at.astimezone(timezone.utc).isoformat(),
            "generated_at": now.astimezone(timezone.utc).isoformat(),
            "generated_from": "qcore_student_api_published",
            "total": total,
            "by_subject": dict(sorted(maps["by_subject"].items())),
            "by_grade": dict(sorted(maps["by_grade"].items())),
            "by_exam_type": dict(sorted(maps["by_exam_type"].items())),
            "by_question_type": dict(sorted(maps["by_question_type"].items())),
        }


def make_summary_reader(engine, projection_root: str | Path | None = None, *,
                        now_fn=None) -> SourceDocumentSummaryReader:
    return SourceDocumentSummaryReader(engine, projection_root=projection_root, now_fn=now_fn)
