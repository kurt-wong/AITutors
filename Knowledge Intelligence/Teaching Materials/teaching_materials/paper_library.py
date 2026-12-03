"""Minimal Paper Library for teaching materials.

The original PDF is the source of truth. This layer stores only its identity,
hash and page locators, plus explicitly derived page render assets. It does not
copy or rewrite the source PDF and never writes QCore.
"""

from __future__ import annotations

import hashlib
from dataclasses import asdict, dataclass
from pathlib import Path

import pymupdf


@dataclass(frozen=True)
class SourceDocument:
    source_document_id: str
    title: str
    subject: str
    source_type: str
    edition: str
    original_filename: str
    source_path: str
    pdf_sha256: str
    size_bytes: int
    page_count: int
    pdf_page_start: int
    pdf_page_end: int
    printed_page_start: int
    printed_page_end: int
    chapter: str
    source_truth: str = "original_pdf"

    def as_dict(self) -> dict:
        return asdict(self)


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1 << 20), b""):
            digest.update(chunk)
    return digest.hexdigest()


def register_pdf(
    path: Path,
    *,
    title: str,
    subject: str,
    edition: str,
    pdf_page_start: int,
    pdf_page_end: int,
    printed_page_start: int,
    printed_page_end: int,
    chapter: str,
    source_type: str = "teaching_material",
) -> SourceDocument:
    path = path.resolve()
    if not path.is_file():
        raise FileNotFoundError(path)
    with path.open("rb") as handle:
        if handle.read(5) != b"%PDF-":
            raise ValueError("not a PDF")
    digest = sha256_file(path)
    with pymupdf.open(path) as document:
        page_count = document.page_count
    if not (1 <= pdf_page_start <= pdf_page_end <= page_count):
        raise ValueError("selected page range is outside the PDF")
    if pdf_page_end - pdf_page_start != printed_page_end - printed_page_start:
        raise ValueError("printed and PDF page ranges must have the same length")
    return SourceDocument(
        source_document_id=f"tm-src-{digest[:16]}",
        title=title,
        subject=subject,
        source_type=source_type,
        edition=edition,
        original_filename=path.name,
        source_path=str(path),
        pdf_sha256=digest,
        size_bytes=path.stat().st_size,
        page_count=page_count,
        pdf_page_start=pdf_page_start,
        pdf_page_end=pdf_page_end,
        printed_page_start=printed_page_start,
        printed_page_end=printed_page_end,
        chapter=chapter,
    )


def render_page_asset(
    pdf_path: Path,
    *,
    pdf_page: int,
    output_path: Path,
    dpi: int = 150,
) -> dict:
    """Render a derived page image asset; the original PDF remains untouched."""
    pdf_path = pdf_path.resolve()
    with pymupdf.open(pdf_path) as document:
        if not (1 <= pdf_page <= document.page_count):
            raise ValueError("page outside PDF")
        page = document[pdf_page - 1]
        pixmap = page.get_pixmap(dpi=dpi, colorspace=pymupdf.csRGB)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    pixmap.save(output_path)
    return {
        "kind": "page_scan",
        "pdf_page": pdf_page,
        "path": str(output_path),
        "sha256": sha256_file(output_path),
        "width": pixmap.width,
        "height": pixmap.height,
        "render_dpi": dpi,
        "derived": True,
    }


def page_locator(source: SourceDocument, pdf_page: int) -> dict:
    if not (source.pdf_page_start <= pdf_page <= source.pdf_page_end):
        raise ValueError("page outside selected source range")
    printed = source.printed_page_start + (pdf_page - source.pdf_page_start)
    return {
        "pdf_page": pdf_page,
        "printed_page": printed,
        "source_document_id": source.source_document_id,
        "pdf_sha256": source.pdf_sha256,
    }
