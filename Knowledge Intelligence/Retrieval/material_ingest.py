"""P2 generic Learning Material ingestion: PDF -> MinIO + PostgreSQL units/chunks.

Design notes
------------
* Identity is the SHA-256 of the original file.  The material id is
  ``lm-<first 16 hex>``.  Re-importing the same bytes is idempotent; a different
  file is a different material and can be linked as an edition/variant.
* Units are page-bounded: a unit never spans two PDF pages, so a citation always
  points at a single real page.  A page is split at real headings
  (专题/考点/一、/例/答案/解析/...) and otherwise stays one unit.
* Content quality is separate from KFC binding.  ``quality_status`` decides
  whether a unit may enter the trusted evidence chain; ``binding_status`` keeps
  the optional chemistry KFC mapping.  Scanned OCR units stay ``needs_review``
  until a human verifies them.
* No write ever targets QCore/KFC/TM or the production QCore database.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import subprocess
import sys
import tempfile
import time
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Iterable

from . import material_library
from . import ocr_quality

ROOT = Path(__file__).resolve().parents[2]
SCHEMA = material_library.SCHEMA
BUCKET = material_library.BUCKET
AISTUDIO_OCR_ENDPOINT = "https://paddleocr.aistudio-app.com/api/v2/ocr/jobs"

OCR_SCRIPT = Path(__file__).resolve().parent / "win_ocr_pages.ps1"

_SYM_MAP = str.maketrans({
    "ꎬ": "，", "ꎮ": "。", "ꎻ": "；", "ꎺ": "：", "ꎨ": "（", "ꎩ": "）",
    "ꎭ": "、", "ꎯ": "？", "ꎡ": "！",
})
_PUA = re.compile(r"[\ue000-\uf8ff\U000F0000-\U000FFFFD\U00100000-\U0010FFFD]")
_CHAPTER = re.compile(r"^专题\s*[一二三四五六七八九十百零〇\d]+")
_SECTION = re.compile(r"^考点\s*[一二三四五六七八九十百零〇\d]+")
_CN_NUM = re.compile(r"^[一二三四五六七八九十]+、")
_SECTION2 = re.compile(r"^第[一二三四五六七八九十百零〇\d]+节")
_EXAMPLE = re.compile(r"^(例\s*\d+|例题|【例】)")
_ANSWER = re.compile(r"^(答案|解析|【答案】|【解析】)")
_NOTE = re.compile(r"^(归纳总结|知识拓展|方法技巧|易错警示|特别提醒|规律总结|思维拓展|拓展延伸)")
_PRINTED_PAGE = re.compile(r"^\d{1,4}$")


@dataclass
class UnitDraft:
    unit_id: str
    page: int
    unit_type: str
    title: str
    text: str
    chapter: str | None
    section: str | None
    printed_page: int | None
    quality_status: str
    quality_reason: str
    text_origin: str
    metadata: dict[str, Any] = field(default_factory=dict)


def normalize_text(text: str) -> str:
    text = (text or "").replace("\x00", "")
    """Normalize PDF/OCR text without rewriting the source content.

    Only digitization artifacts are repaired: private-use glyphs from symbol
    fonts, symbol-font punctuation, full-width ASCII letters/digits, and the
    per-character spaces Windows OCR inserts between Chinese glyphs.
    """
    text = text.replace("\r\n", "\n").replace("\r", "\n")
    text = _PUA.sub("", text)
    text = text.translate(_SYM_MAP)
    text = re.sub(
        r"[\uff10-\uff19\uff21-\uff3a\uff41-\uff5a]",
        lambda m: chr(ord(m.group(0)) - 0xFEE0),
        text,
    )
    text = re.sub(r"[ \t\u00a0]+", " ", text)
    text = re.sub(r"(?<=[\u4e00-\u9fff])[ \t\u00a0]+(?=[\u4e00-\u9fff])", "", text)
    text = re.sub(r"\n{3,}", "\n\n", text)
    return text.strip()


def _cjk_ratio(text: str) -> float:
    if not text:
        return 0.0
    cjk = sum(1 for ch in text if "\u4e00" <= ch <= "\u9fff")
    return cjk / len(text)


def _merge_vertical(lines: list[str]) -> list[str]:
    """Join runs of single-character lines produced by vertical/rotated text."""
    out: list[str] = []
    run: list[str] = []
    for line in lines:
        if len(line) == 1 and "\u4e00" <= line <= "\u9fff":
            run.append(line)
            continue
        if len(run) >= 3:
            out.append("".join(run))
        else:
            out.extend(run)
        run = []
        out.append(line)
    if len(run) >= 3:
        out.append("".join(run))
    else:
        out.extend(run)
    return out


def _quality(text: str, raw_pua: int, unit_type: str, has_answer: bool,
             origin: str) -> tuple[str, str]:
    if origin.startswith("ocr"):
        # OCR content must be human-verified before it may enter the trusted
        # evidence chain; page/page-range metadata is still recorded.
        return "needs_review", "ocr_unverified"
    if len(text) < 80:
        return "needs_review", "insufficient_text"
    if _cjk_ratio(text) < 0.12 and not re.search(r"[A-Za-z]{4,}", text):
        return "needs_review", "low_text_quality"
    if unit_type == "example" and not has_answer:
        return "needs_review", "example_without_solution_in_unit"
    return "accepted", "extraction_ok"


def _split_page(lines: list[str], fine: bool = False) -> list[tuple[str, list[str]]]:
    """Split one page into (heading, lines) segments at structural headings.

    Answer/解析 markers deliberately do not split: a question and its answer on
    the same page must stay in one unit so their association is preserved.
    ``fine=True`` (OCR) additionally splits numbered sub-headings, so a clean
    prose section can be graded independently from a formula/table section on
    the same page.
    """
    cuts: list[int] = []
    for i, line in enumerate(lines):
        if i == 0:
            continue
        if (
            _CHAPTER.match(line) or _SECTION.match(line) or _SECTION2.match(line)
            or _CN_NUM.match(line) or _NOTE.match(line)
        ):
            cuts.append(i)
        elif fine and (ocr_quality._NUMBERED.match(line) or ocr_quality._CIRCLED.match(line)):
            cuts.append(i)
    segments: list[tuple[str, list[str]]] = []
    start = 0
    for cut in cuts + [len(lines)]:
        block = lines[start:cut]
        if block:
            segments.append((block[0], block))
        start = cut
    # merge tiny segments into the previous one (page headers/footers/labels)
    merged: list[tuple[str, list[str]]] = []
    for head, block in segments:
        if merged and sum(len(x) for x in block) < 30:
            merged[-1] = (merged[-1][0], merged[-1][1] + block)
        else:
            merged.append((head, block))
    return merged


def _drop_chrome(lines: list[str]) -> list[str]:
    """Drop repeated page headers/footers and watermark lines."""
    out: list[str] = []
    for line in lines:
        s = line.strip()
        if not s:
            continue
        if _PRINTED_PAGE.match(s) and len(out) <= 2:
            continue
        if "5年高考3" in s or "5 年 高 考 3" in s or "教师用书" in s:
            continue
        if "关注精品公众号" in s or "偷着学" in s:
            continue
        out.append(s)
    return out


def _unit_type(block: list[str]) -> str:
    for line in block[:5]:
        if _EXAMPLE.match(line.strip()):
            return "example"
    if any(line.strip().startswith("答案") for line in block):
        return "solution"
    return "explanation"


def _has_answer(block: list[str]) -> bool:
    if any(_ANSWER.match(x.strip()) for x in block):
        return True
    body = "\n".join(block)
    return "答案" in body or "解析" in body


def _title(head: str, page: int) -> str:
    head = head.strip()
    if 2 <= len(head) <= 80:
        return head
    return f"P{page}"


def _printed_page(lines: Iterable[str]) -> int | None:
    for line in lines:
        line = line.strip()
        if _PRINTED_PAGE.match(line) and 0 < int(line) < 2000:
            return int(line)
    return None


def extract_text_pdf(path: Path, pages: tuple[int, int] | None,
                     digest: str) -> tuple[list[UnitDraft], dict[str, Any]]:
    import pymupdf

    doc = pymupdf.open(path)
    total_pages = doc.page_count
    first, last = (1, total_pages) if not pages else pages
    first = max(1, first)
    last = min(total_pages, last)
    units: list[UnitDraft] = []
    chapter: str | None = None
    section: str | None = None
    seen_chars = 0
    for pno in range(first, last + 1):
        raw = doc[pno - 1].get_text("text")
        pua = len(_PUA.findall(raw))
        text = normalize_text(raw)
        seen_chars += len(text)
        lines = _merge_vertical(_drop_chrome([x.strip() for x in text.splitlines() if x.strip()]))
        if not lines:
            continue
        for line in lines:
            if _CHAPTER.match(line):
                chapter = line[:80]
            elif _SECTION.match(line) or _SECTION2.match(line) or _CN_NUM.match(line):
                section = line[:80]
        printed = _printed_page(lines)
        for idx, (head, block) in enumerate(_split_page(lines)):
            body = "\n".join(block).strip()
            utype = _unit_type(block)
            status, reason = _quality(body, pua, utype, _has_answer(block), "pdf_text")
            uid = f"tmu-{digest[8:16]}-p{pno:03d}-u{idx:02d}"
            units.append(UnitDraft(
                unit_id=uid, page=pno, unit_type=utype,
                title=_title(head, pno), text=body,
                chapter=chapter, section=section, printed_page=printed,
                quality_status=status, quality_reason=reason,
                text_origin="pdf_text",
                metadata={"headings": [x for x in block[:3]]},
            ))
    doc.close()
    return units, {"page_count": total_pages, "processed_pages": [first, last],
                   "text_chars": seen_chars}


def _short_hash(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for block in iter(lambda: f.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest()[:8]


def _render_pages(path: Path, pages: tuple[int, int], outdir: Path, dpi: int = 300) -> list[Path]:
    import pymupdf

    doc = pymupdf.open(path)
    zoom = dpi / 72
    mat = pymupdf.Matrix(zoom, zoom)
    rendered: list[Path] = []
    for pno in range(pages[0], min(pages[1], doc.page_count) + 1):
        pix = doc[pno - 1].get_pixmap(matrix=mat)
        out = outdir / f"p{pno:03d}.png"
        pix.save(out)
        rendered.append(out)
    doc.close()
    return rendered


def _load_ocr(path: Path) -> dict[int, dict[str, Any]]:
    payload = json.loads(path.read_text(encoding="utf-8"))
    if isinstance(payload, dict):
        payload = payload.get("pages") or [payload]
    pages: dict[int, dict[str, Any]] = {}
    for item in payload:
        lines = list(item.get("lines") or [])
        pages[int(item["page"])] = {"width": item.get("width"), "lines": lines}
    return pages


def ocr_engine_metadata(path: Path | None) -> dict[str, Any]:
    """Read the engine metadata from an OCR JSON artifact.

    P3 Windows artifacts were a bare list and therefore have no metadata. New
    scanned imports must carry the PaddleOCR-VL engine/version fields; the
    ingest guard rejects artifacts without them.
    """
    if path is None or not path.is_file():
        return {}
    payload = json.loads(path.read_text(encoding="utf-8"))
    if isinstance(payload, list):
        return {}
    return {
        "engine": payload.get("engine"),
        "pipeline_version": payload.get("pipeline_version"),
        "transport": payload.get("transport"),
        "sha256": payload.get("sha256"),
    }


def _order_ocr_lines(lines: list[dict[str, Any]], width: float | None) -> list[dict[str, Any]]:
    """Read a two-column page column-by-column instead of interleaving rows.

    Windows OCR emits lines in a global top-to-bottom order, so a left-column
    sentence and a right-column sentence at the same height are interleaved.
    When both halves carry enough lines, order the left column first and the
    right column second; otherwise keep the engine order.
    """
    def yx(line):
        b = line["bbox"]
        return (b[1], b[0])

    if not width:
        return sorted(lines, key=yx)
    left, right = [], []
    for line in lines:
        b = line["bbox"]
        center = (b[0] + b[2]) / 2
        (left if center < width * 0.52 else right).append(line)
    if len(left) >= 5 and len(right) >= 5:
        return sorted(left, key=yx) + sorted(right, key=yx)
    return sorted(lines, key=yx)


def run_windows_ocr(png_dir: Path, output: Path) -> dict[int, dict[str, Any]]:
    if not OCR_SCRIPT.exists():
        raise RuntimeError(f"OCR helper missing: {OCR_SCRIPT}")
    cmd = [
        "powershell.exe", "-NoProfile", "-ExecutionPolicy", "Bypass",
        "-File", str(OCR_SCRIPT), "-InputDir", str(png_dir),
        "-OutputFile", str(output),
    ]
    proc = subprocess.run(cmd, capture_output=True, text=True, timeout=1800)
    if proc.returncode != 0 or not output.exists():
        raise RuntimeError(f"Windows OCR failed: {proc.returncode} {proc.stderr[-400:]}")
    return _load_ocr(output)


def extract_ocr_pdf(path: Path, pages: tuple[int, int], digest: str,
                    ocr_json: Path | None = None,
                    allow_windows_ocr: bool = False,
                    language: str = "zh") -> tuple[list[UnitDraft], dict[str, Any]]:
    import pymupdf

    origin = "ocr:windows_media_ocr"
    if ocr_json is not None and ocr_json.is_file():
        meta = ocr_engine_metadata(ocr_json)
        if meta.get("engine") == "PaddleOCR-VL":
            origin = "ocr:paddleocr-vl"
        pages_map = _load_ocr(ocr_json)
    elif allow_windows_ocr:
        # Diagnostic-only path. Never eligible for trusted admission.
        workdir = (ROOT / "Knowledge Intelligence" / "runs" / "p2_ingest" / "ocr"
                   / f"{digest[:8]}-p{pages[0]:03d}-p{pages[1]:03d}")
        workdir.mkdir(parents=True, exist_ok=True)
        _render_pages(path, pages, workdir)
        pages_map = run_windows_ocr(workdir, workdir / "ocr.json")
    else:
        raise RuntimeError(
            "PaddleOCR-VL OCR JSON is required for scanned ingestion; "
            "Windows OCR is a diagnostic tool and cannot be used as a fallback."
        )
    ocr = pages_map
    units: list[UnitDraft] = []
    chapter: str | None = None
    section: str | None = None
    total_chars = 0
    for pno in sorted(ocr):
        page = ocr[pno] or {}
        ordered = _order_ocr_lines(list(page.get("lines") or []), page.get("width"))
        raw_lines = [ln["text"] for ln in ordered]
        raw = "\n".join(raw_lines)
        pua = len(_PUA.findall(raw))
        text = normalize_text(raw)
        total_chars += len(text)
        lines = _merge_vertical(_drop_chrome([x.strip() for x in text.splitlines() if x.strip()]))
        if not lines:
            continue
        for line in lines:
            if _CHAPTER.match(line):
                chapter = line[:80]
            elif _SECTION.match(line) or _SECTION2.match(line):
                section = line[:80]
        printed = _printed_page(lines)
        for idx, (head, block) in enumerate(_split_page(lines, fine=True)):
            body = "\n".join(block).strip()
            utype = _unit_type(block)
            assessment = ocr_quality.assess(body, unit_type=utype, language=language)
            uid = f"tmu-{digest[8:16]}-p{pno:03d}-u{idx:02d}"
            units.append(UnitDraft(
                unit_id=uid, page=pno, unit_type=utype,
                title=_title(head, pno), text=body,
                chapter=chapter, section=section, printed_page=printed,
                quality_status=assessment.status, quality_reason=assessment.reason,
                text_origin=origin,
                metadata={"ocr_lines": len(raw_lines), "pua": pua,
                          "ocr_quality": assessment.features},
            ))
    doc = pymupdf.open(path)
    total_pages = doc.page_count
    doc.close()
    return units, {"page_count": total_pages,
                   "processed_pages": list(pages) if pages else [1, total_pages],
                   "ocr_chars": total_chars, "pages_ocr": len(ocr)}


def _short(text: str) -> str:
    return text[:8]


def ensure_p2_schema() -> None:
    material_library.ensure_schema()
    with material_library.connect() as c:
        with c.cursor() as cur:
            cur.execute(f"ALTER TABLE {SCHEMA}.material ADD COLUMN IF NOT EXISTS version_group TEXT")
            cur.execute(f"ALTER TABLE {SCHEMA}.material ADD COLUMN IF NOT EXISTS version_label TEXT")
            cur.execute(f"ALTER TABLE {SCHEMA}.material_unit ADD COLUMN IF NOT EXISTS quality_status TEXT")
            cur.execute(f"ALTER TABLE {SCHEMA}.material_unit ADD COLUMN IF NOT EXISTS quality_reason TEXT")
            cur.execute(f"ALTER TABLE {SCHEMA}.material_unit ADD COLUMN IF NOT EXISTS text_origin TEXT")
            cur.execute(f"ALTER TABLE {SCHEMA}.material_unit ADD COLUMN IF NOT EXISTS ocr_run_id TEXT")
            cur.execute(f"""
                CREATE TABLE IF NOT EXISTS {SCHEMA}.material_ocr_run (
                    run_id TEXT PRIMARY KEY,
                    material_id TEXT NOT NULL REFERENCES {SCHEMA}.material(material_id),
                    engine TEXT NOT NULL,
                    pipeline_version TEXT NOT NULL,
                    transport TEXT,
                    endpoint TEXT,
                    model_dir TEXT,
                    layout_model_dir TEXT,
                    device TEXT,
                    artifact_sha256 TEXT,
                    page_count INTEGER,
                    unit_count INTEGER,
                    status TEXT NOT NULL DEFAULT 'completed',
                    manifest JSONB,
                    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
                )
            """)
            for col, ddl in (
                ("transport", "TEXT"), ("endpoint", "TEXT"), ("unit_count", "INTEGER"),
            ):
                cur.execute(
                    f"ALTER TABLE {SCHEMA}.material_ocr_run ADD COLUMN IF NOT EXISTS {col} {ddl}"
                )
            cur.execute(f"""
                CREATE TABLE IF NOT EXISTS {SCHEMA}.material_relation (
                  relation_id TEXT PRIMARY KEY,
                  from_material_id TEXT NOT NULL REFERENCES {SCHEMA}.material(material_id) ON DELETE CASCADE,
                  to_material_id TEXT NOT NULL REFERENCES {SCHEMA}.material(material_id) ON DELETE CASCADE,
                  relation_type TEXT NOT NULL,
                  note TEXT,
                  created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
                )
            """)
            cur.execute(f"""
                CREATE TABLE IF NOT EXISTS {SCHEMA}.material_kfc_link (
                  link_id TEXT PRIMARY KEY,
                  material_id TEXT NOT NULL REFERENCES {SCHEMA}.material(material_id) ON DELETE CASCADE,
                  unit_id TEXT NOT NULL,
                  node_id TEXT NOT NULL,
                  node_name TEXT,
                  status TEXT NOT NULL,
                  mapping_source TEXT NOT NULL,
                  confidence TEXT,
                  rulebook_version TEXT,
                  metadata JSONB NOT NULL DEFAULT '{{}}'::jsonb,
                  created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
                )
            """)
            # Backfill P1 units: preserve the P1 accepted/needs_review decision.
            cur.execute(f"""
                UPDATE {SCHEMA}.material_unit
                SET quality_status = CASE WHEN binding_status='accepted' THEN 'accepted'
                                          ELSE 'needs_review' END,
                    quality_reason = CASE WHEN binding_status='accepted' THEN 'p1_accepted'
                                          ELSE 'p1_needs_review' END
                WHERE quality_status IS NULL
            """)
            cur.execute(f"""
                UPDATE {SCHEMA}.material_unit
                SET text_origin = COALESCE(metadata->>'text_origin', 'ocr:windows_media_ocr')
                WHERE text_origin IS NULL
            """)
        c.commit()


def _sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for block in iter(lambda: f.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest()


def _insert_paddle_variant(material_id: str, digest: str, units: list[UnitDraft],
                           *, ocr_run_id: str, meta: dict[str, Any],
                           pages: tuple[int, int] | None) -> dict[str, Any]:
    """Add a versioned PaddleOCR-VL unit set without touching older units.

    The same PDF material can therefore carry a Windows OCR history and a new
    PaddleOCR-VL run side by side.  Only this run's rows are replaced on retry.
    """
    run_tag = "pvl16"
    rewritten: list[UnitDraft] = []
    for u in units:
        u.unit_id = u.unit_id.replace("tmu-", f"tmu-{run_tag}-", 1)
        rewritten.append(u)
    with material_library.connect() as c:
        with c.cursor() as cur:
            cur.execute(f"SELECT 1 FROM {SCHEMA}.material WHERE material_id=%s", (material_id,))
            if not cur.fetchone():
                raise RuntimeError(f"variant material does not exist: {material_id}")
            cur.execute(f"""
                DELETE FROM {SCHEMA}.material_chunk
                WHERE unit_id IN (SELECT unit_id FROM {SCHEMA}.material_unit WHERE ocr_run_id=%s)
            """, (ocr_run_id,))
            cur.execute(f"DELETE FROM {SCHEMA}.material_unit WHERE ocr_run_id=%s", (ocr_run_id,))
            page_count = len({u.page for u in rewritten})
            unit_count = len(rewritten)
            is_api = meta.get("transport") == "aistudio_api"
            page_start = pages[0] if pages else min(u.page for u in rewritten)
            page_end = pages[1] if pages else max(u.page for u in rewritten)
            manifest = dict(meta)
            manifest.update({
                "page_count": page_count,
                "unit_count": unit_count,
                "pdf_page_start": page_start,
                "pdf_page_end": page_end,
            })
            cur.execute(f"""
                INSERT INTO {SCHEMA}.material_ocr_run
                  (run_id,material_id,engine,pipeline_version,transport,endpoint,
                   model_dir,layout_model_dir,device,artifact_sha256,page_count,
                   unit_count,status,manifest)
                VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,'completed',%s)
                ON CONFLICT (run_id) DO UPDATE SET
                  transport=EXCLUDED.transport, endpoint=EXCLUDED.endpoint,
                  model_dir=EXCLUDED.model_dir, layout_model_dir=EXCLUDED.layout_model_dir,
                  device=EXCLUDED.device, artifact_sha256=EXCLUDED.artifact_sha256,
                  page_count=EXCLUDED.page_count, unit_count=EXCLUDED.unit_count,
                  manifest=EXCLUDED.manifest, status='completed'
            """, (ocr_run_id, material_id, meta.get("engine"), meta.get("pipeline_version"),
                  meta.get("transport"), meta.get("endpoint"),
                  None if is_api else meta.get("model_dir"),
                  None if is_api else meta.get("layout_model_dir"),
                  None if is_api else meta.get("device"),
                  meta.get("sha256"), page_count, unit_count,
                  json.dumps(manifest, ensure_ascii=False)))
            for u in rewritten:
                cur.execute(f"""
                    INSERT INTO {SCHEMA}.material_unit
                      (unit_id,material_id,chapter,section,unit_type,title,text,
                       pdf_page_start,pdf_page_end,printed_page_start,printed_page_end,
                       source_hash,line_refs,binding_status,eligible,metadata,
                       quality_status,quality_reason,text_origin,quality_evidence,ocr_run_id)
                    VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)
                """, (
                    u.unit_id, material_id, u.chapter or "", u.section or "",
                    u.unit_type, u.title, u.text, u.page, u.page,
                    u.printed_page, u.printed_page, digest, "[]", "not_bound",
                    ocr_quality.eligible(u.quality_status),
                    json.dumps(u.metadata, ensure_ascii=False),
                    u.quality_status, u.quality_reason, u.text_origin,
                    json.dumps(u.metadata.get("ocr_quality") or {}, ensure_ascii=False),
                    ocr_run_id,
                ))
                for ci, (_, ctext) in enumerate(_chunks(u.text)):
                    cur.execute(f"""
                        INSERT INTO {SCHEMA}.material_chunk
                          (chunk_id,unit_id,material_id,chunk_index,text,pdf_page_start,
                           pdf_page_end,source_hash,metadata)
                        VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s)
                    """, (
                        f"{u.unit_id}#c{ci}", u.unit_id, material_id, ci, ctext,
                        u.page, u.page, digest,
                        json.dumps({"source_document_id": f"p2-src-{digest[:16]}",
                                    "ocr_run_id": ocr_run_id}, ensure_ascii=False),
                    ))
        c.commit()
    return {
        "material_id": material_id, "ocr_run_id": ocr_run_id,
        "engine": meta.get("engine"), "pipeline_version": meta.get("pipeline_version"),
        "units": len(rewritten),
        "trusted": sum(1 for u in rewritten if ocr_quality.eligible(u.quality_status)),
        "chunks": sum(len(_chunks(u.text)) for u in rewritten),
        "pages": pages, "status": "completed",
    }


def ingest(pdf: Path, *, title: str, material_type: str, subject: str,
           grade: str | None = None, edition: str | None = None,
           chapter: str | None = None, pages: tuple[int, int] | None = None,
           use_ocr: bool = False, ocr_json: Path | None = None,
           version_group: str | None = None,
           version_label: str | None = None,
           related_material_id: str | None = None,
           relation_type: str | None = None,
           allow_windows_ocr: bool = False,
           dry_run: bool = False,
           ocr_run_id: str | None = None,
           ocr_run_meta: dict[str, Any] | None = None,
           allow_local_paddle: bool = False) -> dict[str, Any]:
    if not pdf.is_file():
        raise FileNotFoundError(pdf)
    if use_ocr and not allow_windows_ocr:
        if ocr_json is None or not ocr_json.is_file():
            raise RuntimeError("PaddleOCR-VL OCR JSON is required; Windows OCR fallback is disabled")
        meta = ocr_engine_metadata(ocr_json)
        if meta.get("engine") != "PaddleOCR-VL" or not str(meta.get("pipeline_version", "")).startswith("v1.6"):
            raise RuntimeError(
                "OCR artifact is not a PaddleOCR-VL v1.6 run; "
                f"engine={meta.get('engine')!r} version={meta.get('pipeline_version')!r}"
            )
        if meta.get("transport") != "aistudio_api" and not allow_local_paddle:
            raise RuntimeError(
                "PaddleOCR-VL must come from the Preprocessing AIStudio API "
                "(transport='aistudio_api'); local Paddle deployment is diagnostic only."
            )
    ensure_p2_schema()
    digest = _sha256(pdf)
    material_id = f"lm-{digest[:16]}"
    if version_group is None:
        version_group = digest[:16]
    with material_library.connect() as c:
        with c.cursor() as cur:
            cur.execute(
                f"SELECT material_id, processing_status FROM {SCHEMA}.material WHERE file_hash=%s",
                (digest,),
            )
            row = cur.fetchone()
            if row and row[0] != material_id:
                raise RuntimeError(
                    f"file_hash already belongs to {row[0]} but id would be {material_id}"
                )
    units, stats = (
        extract_ocr_pdf(pdf, pages, digest, ocr_json, allow_windows_ocr=allow_windows_ocr,
                        language="en" if subject == "英语" else "zh")
        if use_ocr
        else extract_text_pdf(pdf, pages, digest)
    )
    if not units:
        raise RuntimeError("no units extracted")
    if dry_run:
        return {
            "dry_run": True,
            "material_id": material_id,
            "ocr_engine": ocr_engine_metadata(ocr_json) if use_ocr else {"engine": "pdf_text"},
            "units": len(units),
            "chunks": sum(len(_chunks(u.text)) for u in units),
            "trusted": sum(1 for u in units if u.quality_status in ocr_quality.TRUSTED_STATUSES),
            "status_counts": {
                s: sum(1 for u in units if u.quality_status == s)
                for s in sorted({u.quality_status for u in units})
            },
            "stats": stats,
            "sample_titles": [u.title for u in units[:5]],
        }
    if ocr_run_id:
        meta = dict(ocr_engine_metadata(ocr_json) if use_ocr else {})
        meta.update(ocr_run_meta or {})
        meta.setdefault("engine", "PaddleOCR-VL")
        meta.setdefault("pipeline_version", "v1.6")
        meta.setdefault("transport", "aistudio_api")
        if meta.get("transport") == "aistudio_api":
            meta.setdefault("endpoint", AISTUDIO_OCR_ENDPOINT)
            meta["device"] = None
            meta["model_dir"] = None
            meta["layout_model_dir"] = None
        else:
            meta.setdefault("model_dir", "runs/paddlex_cache/official_models/PaddleOCR-VL-1.6")
            meta.setdefault("layout_model_dir", "runs/paddlex_cache/official_models/PP-DocLayoutV3")
            meta.setdefault("device", "gpu")
        return _insert_paddle_variant(
            material_id, digest, units, ocr_run_id=ocr_run_id, meta=meta, pages=pages)
    object_key = f"materials/{material_id}/original.pdf"
    s3 = material_library._minio()
    size = pdf.stat().st_size
    need_upload = True
    try:
        head = s3.head_object(Bucket=BUCKET, Key=object_key)
        need_upload = int(head.get("ContentLength") or 0) != size
    except Exception:
        need_upload = True
    if need_upload:
        with pdf.open("rb") as f:
            s3.upload_fileobj(
                f, BUCKET, object_key,
                ExtraArgs={
                    "ContentType": "application/pdf",
                    "Metadata": {
                        "sha256": digest,
                        "material-id": material_id,
                        "original-filename": "~" + hashlib.sha256(pdf.name.encode()).hexdigest()[:32],
                    },
                },
            )
    printed_pages = [u.printed_page for u in units if u.printed_page is not None]
    page_total = stats.get("page_count") or (max(u.page for u in units))
    with material_library.connect() as c:
        with c.cursor() as cur:
            cur.execute(f"""
                INSERT INTO {SCHEMA}.material
                  (material_id,title,material_type,subject,grade,edition,source_file_id,
                   file_hash,visibility,processing_status,bucket,object_key,page_count,
                   pdf_page_start,pdf_page_end,printed_page_start,printed_page_end,chapter,
                   version_group,version_label)
                VALUES (%s,%s,%s,%s,%s,%s,%s,%s,'private','processed',%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)
                ON CONFLICT (material_id) DO UPDATE SET
                  title=EXCLUDED.title, material_type=EXCLUDED.material_type,
                  subject=EXCLUDED.subject, grade=EXCLUDED.grade, edition=EXCLUDED.edition,
                  page_count=EXCLUDED.page_count, pdf_page_start=EXCLUDED.pdf_page_start,
                  pdf_page_end=EXCLUDED.pdf_page_end, printed_page_start=EXCLUDED.printed_page_start,
                  printed_page_end=EXCLUDED.printed_page_end, chapter=EXCLUDED.chapter,
                  version_group=EXCLUDED.version_group, version_label=EXCLUDED.version_label,
                  updated_at=NOW()
            """, (
                material_id, title, material_type, subject, grade or "", edition or "",
                f"p2-src-{digest[:16]}", digest, BUCKET, object_key, page_total,
                pages[0] if pages else 1, pages[1] if pages else page_total,
                min(printed_pages) if printed_pages else None,
                max(printed_pages) if printed_pages else None,
                chapter or (units[0].chapter or ""), version_group, version_label or "",
            ))
            # Rebuild derived units/chunks for this material only.
            cur.execute(f"DELETE FROM {SCHEMA}.material_chunk WHERE material_id=%s", (material_id,))
            cur.execute(f"DELETE FROM {SCHEMA}.material_unit WHERE material_id=%s", (material_id,))
            for u in units:
                cur.execute(f"""
                    INSERT INTO {SCHEMA}.material_unit
                      (unit_id,material_id,chapter,section,unit_type,title,text,
                       pdf_page_start,pdf_page_end,printed_page_start,printed_page_end,
                       source_hash,line_refs,binding_status,eligible,metadata,
                       quality_status,quality_reason,text_origin,quality_evidence)
                    VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)
                """, (
                    u.unit_id, material_id, u.chapter or chapter or "", u.section or "",
                    u.unit_type, u.title, u.text, u.page, u.page,
                    u.printed_page, u.printed_page, digest, "[]", "not_bound",
                    ocr_quality.eligible(u.quality_status),
                    json.dumps(u.metadata, ensure_ascii=False),
                    u.quality_status, u.quality_reason, u.text_origin,
                    json.dumps(u.metadata.get("ocr_quality") or {}, ensure_ascii=False),
                ))
                for ci, (cstart, ctext) in enumerate(_chunks(u.text)):
                    cur.execute(f"""
                        INSERT INTO {SCHEMA}.material_chunk
                          (chunk_id,unit_id,material_id,chunk_index,text,pdf_page_start,
                           pdf_page_end,source_hash,metadata)
                        VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s)
                    """, (
                        f"{u.unit_id}#c{ci}", u.unit_id, material_id, ci, ctext,
                        u.page, u.page, digest,
                        json.dumps({"source_document_id": f"p2-src-{digest[:16]}"}, ensure_ascii=False),
                    ))
            if related_material_id and relation_type:
                rel_id = f"lmrel-{material_id}-{related_material_id}-{relation_type}"[:120]
                cur.execute(f"""
                    INSERT INTO {SCHEMA}.material_relation
                      (relation_id,from_material_id,to_material_id,relation_type,note)
                    VALUES (%s,%s,%s,%s,%s)
                    ON CONFLICT (relation_id) DO UPDATE SET note=EXCLUDED.note
                """, (rel_id, material_id, related_material_id, relation_type,
                      f"edition link: {version_label or ''}"))
        c.commit()
    accepted = sum(1 for u in units if u.quality_status == "accepted")
    return {
        "material_id": material_id, "file_hash": digest, "bucket": BUCKET,
        "object_key": object_key, "title": title, "material_type": material_type,
        "subject": subject, "page_count": page_total,
        "pdf_pages": stats.get("processed_pages"),
        "units": len(units), "accepted": accepted,
        "needs_review": len(units) - accepted,
        "uploaded": need_upload, "size": size,
        "stats": stats,
    }


def _chunks(text: str, size: int = 700) -> list[tuple[int, str]]:
    text = text.strip()
    if len(text) <= size:
        return [(0, text)]
    parts: list[str] = []
    start = 0
    while start < len(text):
        end = min(len(text), start + size)
        if end < len(text):
            cut = max(text.rfind(x, start, end) for x in "。！？；\n")
            if cut > start + size // 2:
                end = cut + 1
        parts.append(text[start:end].strip())
        start = end
    return [(i, p) for i, p in enumerate(parts) if p]


def link_kfc_from_tm(material_id: str) -> dict[str, int]:
    """Materialize the existing TM-0.1 bindings as read-only KFC links.

    No node is created, promoted or modified; this only records the already
    accepted/needs_review bindings in PostgreSQL.
    """
    tm = ROOT / "Knowledge Intelligence" / "Teaching Materials" / "v0.1"
    rows = []
    p = tm / "bindings.jsonl"
    if p.exists():
        rows = [json.loads(x) for x in p.read_text(encoding="utf-8").splitlines() if x.strip()]
    counts = {"accepted": 0, "needs_review": 0}
    with material_library.connect() as c:
        with c.cursor() as cur:
            cur.execute(f"DELETE FROM {SCHEMA}.material_kfc_link WHERE material_id=%s", (material_id,))
            for row in rows:
                names = {x.get("node_id"): x.get("canonical_name") for x in row.get("candidates") or []}
                status = row.get("status") or "needs_review"
                counts[status] = counts.get(status, 0) + 1
                for node_id in row.get("node_ids") or [None]:
                    link_id = f"kfcl-{row.get('binding_id')}-{node_id}"[:160]
                    cur.execute(f"""
                        INSERT INTO {SCHEMA}.material_kfc_link
                          (link_id,material_id,unit_id,node_id,node_name,status,
                           mapping_source,confidence,rulebook_version,metadata)
                        VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)
                        ON CONFLICT (link_id) DO NOTHING
                    """, (
                        link_id, material_id, row.get("unit_id"), node_id or "",
                        names.get(node_id) or "", status,
                        "TM-0.1 bindings.jsonl", row.get("confidence_level"),
                        row.get("rulebook_version"),
                        json.dumps({"reason": row.get("reason")}, ensure_ascii=False),
                    ))
        c.commit()
    return counts


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--pdf", type=Path, required=True)
    ap.add_argument("--title", required=True)
    ap.add_argument("--type", dest="material_type", required=True)
    ap.add_argument("--subject", required=True)
    ap.add_argument("--grade", default=None)
    ap.add_argument("--edition", default=None)
    ap.add_argument("--chapter", default=None)
    ap.add_argument("--pages", default=None, help="1-based start-end")
    ap.add_argument("--ocr", action="store_true")
    ap.add_argument("--ocr-json", type=Path, default=None)
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--ocr-run-id", default=None,
                    help="attach Paddle units as a versioned OCR run (does not delete older units)")
    ap.add_argument("--allow-windows-ocr-diagnostic", action="store_true",
                    help="diagnostic only; never trusted")
    ap.add_argument("--allow-local-paddle-diagnostic", action="store_true",
                    help="diagnostic only; production requires the AIStudio API transport")
    ap.add_argument("--version-group", default=None)
    ap.add_argument("--version-label", default=None)
    ap.add_argument("--related-material", default=None)
    ap.add_argument("--relation", default=None)
    args = ap.parse_args()
    pages = None
    if args.pages:
        a, b = args.pages.split("-", 1)
        pages = (int(a), int(b))
    result = ingest(
        args.pdf, title=args.title, material_type=args.material_type,
        subject=args.subject, grade=args.grade, edition=args.edition,
        chapter=args.chapter, pages=pages, use_ocr=args.ocr,
        ocr_json=args.ocr_json,
        version_group=args.version_group, version_label=args.version_label,
        related_material_id=args.related_material, relation_type=args.relation,
        allow_windows_ocr=args.allow_windows_ocr_diagnostic,
        dry_run=args.dry_run,
        ocr_run_id=args.ocr_run_id,
        allow_local_paddle=args.allow_local_paddle_diagnostic,
    )
    print(json.dumps(result, ensure_ascii=False, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
