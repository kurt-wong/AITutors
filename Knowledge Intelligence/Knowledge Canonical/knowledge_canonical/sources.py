"""Read-only material source resolution for verifiable source provenance.

The accepted teaching-material sample (TM-0.1, built from a real scanned
teaching-material PDF) is the first supported source. It is read-only: the
original PDF remains source truth; units/pages are derived OCR artifacts whose
file fingerprints are locked by the dataset manifest. Every reference is
checked against that manifest and the resolved segment content fingerprint.

No source identifiers or locations are invented: an unknown material, unit,
page or line, or an inconsistent fingerprint raises ``MaterialSourceError``.
"""
from __future__ import annotations

import hashlib
import json
import os
from pathlib import Path
from typing import Any

MATERIAL_SOURCE_ROOT_ENV = "AITUTORS_TEACHING_MATERIAL_DIR"
DEFAULT_TEACHING_MATERIAL_ROOT = (
    Path(__file__).resolve().parents[2] / "Teaching Materials" / "v0.1"
)
SOURCE_TYPE_TEACHING_MATERIAL = "teaching_material"


class MaterialSourceError(ValueError):
    """Material source unavailable, or a source reference cannot be resolved."""


def _sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _sha256_text(text: str) -> str:
    return _sha256_bytes(text.encode("utf-8"))


def _read_jsonl(path: Path) -> list[dict]:
    return [
        json.loads(line)
        for line in path.read_text(encoding="utf-8").splitlines()
        if line.strip()
    ]


class TeachingMaterialSource:
    """Read-only TM-0.1 teaching-material adapter with manifest verification."""

    source_type = SOURCE_TYPE_TEACHING_MATERIAL

    def __init__(self, root: Path | str | None = None) -> None:
        if root is None:
            root = os.environ.get(MATERIAL_SOURCE_ROOT_ENV) or DEFAULT_TEACHING_MATERIAL_ROOT
        self.root = Path(root)
        if not self.root.is_dir():
            raise MaterialSourceError(f"teaching material source root missing: {self.root}")
        manifest_path = self.root / "manifest.json"
        if not manifest_path.is_file():
            raise MaterialSourceError(f"teaching material manifest missing: {manifest_path}")
        manifest_bytes = manifest_path.read_bytes()
        self.manifest = json.loads(manifest_bytes.decode("utf-8"))
        self._verified_files: dict[str, str] = {}
        for name, meta in (self.manifest.get("files") or {}).items():
            relative = str(meta.get("path") or "")
            expected = str(meta.get("sha256") or "")
            path = self.root / relative
            if not path.is_file():
                raise MaterialSourceError(
                    f"teaching material artifact missing: {name} ({relative})"
                )
            actual = _sha256_bytes(path.read_bytes())
            if not expected or actual != expected:
                raise MaterialSourceError(
                    f"teaching material artifact fingerprint mismatch: {name} ({relative})"
                )
            self._verified_files[name] = actual
        self.manifest_sha256 = _sha256_bytes(manifest_bytes)
        self.source = json.loads((self.root / "source.json").read_text(encoding="utf-8"))
        self.pages = {
            int(row["pdf_page"]): row for row in _read_jsonl(self.root / "pages.jsonl")
        }
        self.units = {
            str(row["unit_id"]): row for row in _read_jsonl(self.root / "units.jsonl")
        }
        self.source_document_id = str(self.source["source_document_id"])
        self.pdf_sha256 = str(self.source["pdf_sha256"])
        # Same material identity convention as LML ingestion: lm-<pdf sha256[:16]>.
        self.material_id = "lm-" + self.pdf_sha256[:16]
        self.asset_version = str(self.manifest.get("asset_version") or "")

    def identity(self) -> dict:
        return {
            "source_type": self.source_type,
            "material_id": self.material_id,
            "source_document_id": self.source_document_id,
            "source_version": self.asset_version,
            "pdf_sha256": self.pdf_sha256,
            "manifest_sha256": self.manifest_sha256,
            "title": self.source.get("title"),
            "subject": self.source.get("subject"),
            "chapter": self.source.get("chapter"),
        }

    def unit_ids(self) -> list[str]:
        return sorted(
            self.units,
            key=lambda uid: (int(self.units[uid].get("pdf_page_start") or 0), uid),
        )

    def unit(self, unit_id: str) -> dict:
        unit = self.units.get(str(unit_id))
        if unit is None:
            raise MaterialSourceError(f"unknown teaching material unit: {unit_id}")
        return unit

    def reference(self, unit_id: str, *, run_id: str | None = None) -> dict:
        unit = self.unit(unit_id)
        locator: dict[str, Any] = {
            "unit_id": str(unit_id),
            "pdf_page": int(unit.get("pdf_page_start") or 0),
            "printed_page": int(unit.get("printed_page_start") or 0),
            "line_ids": [
                str(ref.get("line_id"))
                for ref in (unit.get("line_refs") or [])
                if ref.get("line_id")
            ],
        }
        if unit.get("bbox"):
            locator["bbox"] = unit.get("bbox")
        reference: dict[str, Any] = {
            "source_type": self.source_type,
            "material_id": self.material_id,
            "source_document_id": self.source_document_id,
            "source_version": self.asset_version,
            "pdf_sha256": self.pdf_sha256,
            "locator": locator,
            "segment_sha256": _sha256_text(str(unit.get("text") or "")),
        }
        if run_id:
            reference["run_id"] = str(run_id)
        return reference

    def resolve(self, reference: Any) -> dict:
        if not isinstance(reference, dict) or not reference:
            raise MaterialSourceError("source reference must be a non-empty object")
        if str(reference.get("source_type") or "") != self.source_type:
            raise MaterialSourceError("unsupported or missing source_type")
        material_id = str(reference.get("material_id") or "")
        source_document_id = str(reference.get("source_document_id") or "")
        if not material_id and not source_document_id:
            raise MaterialSourceError("source reference requires material_id or source_document_id")
        if material_id and material_id != self.material_id:
            raise MaterialSourceError(f"unknown material_id: {material_id}")
        if source_document_id and source_document_id != self.source_document_id:
            raise MaterialSourceError(f"unknown source_document_id: {source_document_id}")
        version = reference.get("source_version")
        if version is not None and str(version) != self.asset_version:
            raise MaterialSourceError(f"source_version mismatch: {version}")
        pdf_sha = reference.get("pdf_sha256")
        fingerprint = reference.get("fingerprint")
        if isinstance(fingerprint, dict) and fingerprint.get("pdf_sha256") is not None:
            if pdf_sha is not None and str(pdf_sha) != str(fingerprint["pdf_sha256"]):
                raise MaterialSourceError("conflicting pdf fingerprint fields")
            pdf_sha = fingerprint["pdf_sha256"]
        if pdf_sha is not None and str(pdf_sha) != self.pdf_sha256:
            raise MaterialSourceError("pdf_sha256 fingerprint mismatch")
        if version is None and pdf_sha is None:
            raise MaterialSourceError(
                "source reference requires source_version or content fingerprint"
            )
        locator = reference.get("locator")
        if not isinstance(locator, dict) or not locator:
            raise MaterialSourceError("source location (locator) is required")
        unit_id = locator.get("unit_id")
        if unit_id:
            unit = self.units.get(str(unit_id))
            if unit is None:
                raise MaterialSourceError(f"unknown source location: unit_id {unit_id}")
            pdf_page = locator.get("pdf_page")
            if pdf_page is not None:
                page = int(pdf_page)
                start = int(unit.get("pdf_page_start") or 0)
                end = int(unit.get("pdf_page_end") or start)
                if not (start <= page <= end):
                    raise MaterialSourceError(
                        f"page {page} is outside unit {unit_id} range {start}-{end}"
                    )
            printed = locator.get("printed_page")
            if printed is not None:
                start = int(unit.get("printed_page_start") or 0)
                end = int(unit.get("printed_page_end") or start)
                if not (start <= int(printed) <= end):
                    raise MaterialSourceError(
                        f"printed page {printed} is outside unit {unit_id} range"
                    )
            line_ids = locator.get("line_ids")
            if line_ids is not None:
                if not isinstance(line_ids, list):
                    raise MaterialSourceError("locator.line_ids must be a list")
                known = {
                    str(ref.get("line_id"))
                    for ref in (unit.get("line_refs") or [])
                    if ref.get("line_id")
                }
                missing = [str(item) for item in line_ids if str(item) not in known]
                if missing:
                    raise MaterialSourceError(
                        f"unknown line_ids for unit {unit_id}: {missing[:3]}"
                    )
            segment = str(unit.get("text") or "")
            segment_sha = _sha256_text(segment)
            segment_kind = "teaching_material_unit"
            title = str(unit.get("title") or "")
            material_type = str(unit.get("material_type") or "")
        else:
            page = locator.get("pdf_page")
            line_ids = locator.get("line_ids")
            if page is None or not isinstance(line_ids, list) or not line_ids:
                raise MaterialSourceError(
                    "locator requires unit_id or pdf_page + line_ids"
                )
            page_row = self.pages.get(int(page))
            if page_row is None:
                raise MaterialSourceError(f"unknown source location: pdf_page {page}")
            page_lines = {
                str(line.get("line_id")): line
                for line in (page_row.get("lines") or [])
                if line.get("line_id")
            }
            missing = [str(item) for item in line_ids if str(item) not in page_lines]
            if missing:
                raise MaterialSourceError(
                    f"unknown line_ids on page {page}: {missing[:3]}"
                )
            segment = "\n".join(
                str(page_lines[str(item)].get("text") or "") for item in line_ids
            )
            segment_sha = _sha256_text(segment)
            segment_kind = "teaching_material_page_lines"
            title = f"pdf page {page}"
            material_type = "lines"
        claimed = reference.get("segment_sha256")
        if claimed is not None and str(claimed) != segment_sha:
            raise MaterialSourceError("segment content fingerprint mismatch")
        return {
            "resolved": True,
            "source_type": self.source_type,
            "material_id": self.material_id,
            "source_document_id": self.source_document_id,
            "source_version": self.asset_version,
            "pdf_sha256": self.pdf_sha256,
            "manifest_sha256": self.manifest_sha256,
            "locator": dict(locator),
            "segment_kind": segment_kind,
            "segment_sha256": segment_sha,
            "title": title,
            "material_type": material_type,
        }
