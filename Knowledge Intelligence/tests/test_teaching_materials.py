"""Teaching Materials TM-0.1 minimal real-sample tests."""

from __future__ import annotations

import copy
import hashlib
import json
import sys
from pathlib import Path

import pytest

KI = Path(__file__).resolve().parents[1]
TM = KI / "Teaching Materials"
for path in (KI, KI / "Knowledge Canonical", TM):
    if str(path) not in sys.path:
        sys.path.insert(0, str(path))

from teaching_materials.materials import (  # noqa: E402
    build_units,
    clean_ocr_text,
    load_pages,
    unit_hash,
)
from teaching_materials.validation import validate_catalog  # noqa: E402


def read_jsonl(path: Path) -> list[dict]:
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


def load_catalog():
    out = TM / "v0.1"
    source = json.loads((out / "source.json").read_text(encoding="utf-8"))
    pages = read_jsonl(out / "pages.jsonl")
    units = read_jsonl(out / "units.jsonl")
    assets = read_jsonl(out / "assets.jsonl")
    bindings = read_jsonl(out / "bindings.jsonl")
    nodes = {}
    for node_file in (KI / "Knowledge Canonical").glob("canonical_nodes.jsonl"):
        for line in node_file.read_text(encoding="utf-8").splitlines():
            if line.strip():
                node = json.loads(line)
                nodes[node["node_id"]] = node
    return source, pages, units, assets, bindings, nodes


def test_clean_ocr_text_removes_cjk_spacing():
    assert clean_ocr_text("物 质 及 其 变 化") == "物质及其变化"
    assert clean_ocr_text("（ 1 ） 任 何 物 质") == "（1）任何物质"


def test_build_units_tags_real_material_types():
    source = {
        "source_document_id": "tm-src-test",
        "subject": "化学",
        "pdf_page_start": 7,
        "pdf_page_end": 7,
        "printed_page_start": 1,
        "pdf_sha256": "x",
    }
    ocr = [
        {
            "page": 7,
            "width": 1000,
            "height": 1000,
            "lines": [
                {"text": "第 一 节 物 质 的 分 类", "bbox": [10, 50, 900, 80]},
                {"text": "1 · 元 素 与 物 质", "bbox": [10, 90, 900, 120]},
                {"text": "任 何 物 质 都 是 由 元 素 组 成 的 。", "bbox": [10, 130, 900, 160]},
                {"text": "例 题 1 下 列 说 法 正 确 的 是", "bbox": [10, 200, 900, 230]},
                {"text": "解 析 该 题 考 查 物 质 分 类", "bbox": [10, 240, 900, 270]},
                {"text": "答 案 A", "bbox": [10, 280, 900, 310]},
            ],
        }
    ]
    pages = load_pages(ocr, source)
    units = build_units(pages, {"source_document_id": "tm-src-test", "subject": "化学", "pdf_page_start": 7, "pdf_page_end": 7, "printed_page_start": 1, "pdf_sha256": "x"})
    types = {unit["material_type"] for unit in units}
    assert "explanation" in types
    assert "example" in types
    assert "solution" in types
    assert all(unit["line_refs"] for unit in units)


def test_v01_source_identity_and_page_coverage():
    source, pages, units, assets, bindings, nodes = load_catalog()
    assert source["pdf_sha256"] == "c0cc8bdd7ca5d9ee90fafe76d0ee784cedb7d6809f88599f26c9282113b733da"
    assert [page["pdf_page"] for page in pages] == list(range(7, 24))
    assert len(units) >= 20
    assert {unit["material_type"] for unit in units} >= {
        "explanation",
        "example",
        "solution",
        "summary",
        "image",
        "table",
    }


def test_v01_validation_passes_and_traceability_holds():
    source, pages, units, assets, bindings, nodes = load_catalog()
    result = validate_catalog(
        root=KI.parent,
        source=source,
        pages=pages,
        units=units,
        assets=assets,
        bindings=bindings,
        nodes=nodes,
    )
    assert result["ok"], result["errors"]
    assert len(assets) == 4
    for asset in assets:
        assert (KI.parent / asset["path"]).is_file()
    for unit in units:
        assert unit["source_document_id"] == source["source_document_id"]
        assert unit["line_refs"]
    for binding in bindings:
        if binding["status"] == "accepted":
            unit = next(row for row in units if row["unit_id"] == binding["unit_id"])
            assert binding["evidence"]["quote"] in unit["text"]
            assert binding["node_ids"]


def test_accepted_binding_without_evidence_is_rejected():
    source, pages, units, assets, bindings, nodes = load_catalog()
    bad = copy.deepcopy(bindings)
    accepted = next(binding for binding in bad if binding["status"] == "accepted")
    accepted["evidence"]["quote"] = "not present in unit"
    result = validate_catalog(
        root=KI.parent,
        source=source,
        pages=pages,
        units=units,
        assets=assets,
        bindings=bad,
        nodes=nodes,
    )
    assert not result["ok"]
    assert any("quote not in unit" in error for error in result["errors"])


def test_accepted_binding_without_node_is_rejected():
    source, pages, units, assets, bindings, nodes = load_catalog()
    bad = copy.deepcopy(bindings)
    accepted = next(binding for binding in bad if binding["status"] == "accepted")
    accepted["node_ids"] = []
    result = validate_catalog(
        root=KI.parent,
        source=source,
        pages=pages,
        units=units,
        assets=assets,
        bindings=bad,
        nodes=nodes,
    )
    assert not result["ok"]


def test_unit_page_outside_source_is_rejected():
    source, pages, units, assets, bindings, nodes = load_catalog()
    bad = copy.deepcopy(units)
    bad[0]["pdf_page_start"] = 999
    result = validate_catalog(
        root=KI.parent,
        source=source,
        pages=pages,
        units=bad,
        assets=assets,
        bindings=bindings,
        nodes=nodes,
    )
    assert not result["ok"]


def test_image_unit_without_asset_is_rejected():
    source, pages, units, assets, bindings, nodes = load_catalog()
    bad = copy.deepcopy(units)
    image = next(unit for unit in bad if unit["material_type"] == "image")
    image["asset_ids"] = []
    result = validate_catalog(
        root=KI.parent,
        source=source,
        pages=pages,
        units=bad,
        assets=assets,
        bindings=bindings,
        nodes=nodes,
    )
    assert not result["ok"]


def test_source_hash_mismatch_is_rejected():
    source, pages, units, assets, bindings, nodes = load_catalog()
    bad = dict(source)
    bad["pdf_sha256"] = "0" * 64
    result = validate_catalog(
        root=KI.parent,
        source=bad,
        pages=pages,
        units=units,
        assets=assets,
        bindings=bindings,
        nodes=nodes,
    )
    assert not result["ok"]


def test_kfc_manifest_hash_unchanged():
    digest = hashlib.sha256(
        (KI / "Knowledge Canonical" / "manifest.json").read_bytes()
    ).hexdigest()
    assert digest == "9cbc31c3d7a8f8ba47d1584e037c94a5124958b65f45311030b309cc5062c213"


def test_no_rag_or_qcore_dependency_in_package():
    package = TM / "teaching_materials"
    text = "\n".join(path.read_text(encoding="utf-8") for path in package.glob("*.py"))
    lowered = text.lower()
    assert "pgvector" not in lowered
    assert "embedding" not in lowered
    assert "import qcore" not in lowered
    assert "psycopg2" not in lowered
