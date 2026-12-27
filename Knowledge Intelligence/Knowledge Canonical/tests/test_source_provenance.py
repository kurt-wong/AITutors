"""Verifiable source provenance: real teaching-material source + resolver."""
from __future__ import annotations

from pathlib import Path

import pytest

from knowledge_canonical.evolution import (
    KnowledgeEvolutionError,
    KnowledgeEvolutionStore,
)
from knowledge_canonical.query import CanonicalStore
from knowledge_canonical.sources import MaterialSourceError, TeachingMaterialSource

TM_ROOT = Path(__file__).resolve().parents[2] / "Teaching Materials" / "v0.1"
UNIT_OXIDATION = "tmu-7ca5d9ee-p17-u017"  # 1 · 氧化还原反应的特征和本质 (p17)


@pytest.fixture(scope="module")
def source() -> TeachingMaterialSource:
    return TeachingMaterialSource(TM_ROOT)


def _reference(source: TeachingMaterialSource, unit_id: str = UNIT_OXIDATION) -> dict:
    return source.reference(unit_id)


def test_manifest_locked_source_identity_and_reference_resolution(source) -> None:
    identity = source.identity()
    assert identity["source_type"] == "teaching_material"
    assert identity["material_id"] == "lm-c0cc8bdd7ca5d9ee"
    assert identity["source_document_id"] == "tm-src-c0cc8bdd7ca5d9ee"
    assert identity["source_version"] == "TM-0.1"
    assert identity["pdf_sha256"] == (
        "c0cc8bdd7ca5d9ee90fafe76d0ee784cedb7d6809f88599f26c9282113b733da"
    )
    assert len(source.units) == 27
    assert len(source.pages) == 17
    reference = _reference(source)
    assert reference["source_type"] == "teaching_material"
    assert reference["material_id"] == identity["material_id"]
    assert reference["locator"]["unit_id"] == UNIT_OXIDATION
    assert reference["locator"]["pdf_page"] == 17
    assert reference["locator"]["printed_page"] == 11
    assert reference["locator"]["line_ids"]
    assert len(reference["segment_sha256"]) == 64
    resolved = source.resolve(reference)
    assert resolved["resolved"] is True
    assert resolved["material_id"] == identity["material_id"]
    assert resolved["segment_sha256"] == reference["segment_sha256"]
    assert resolved["segment_kind"] == "teaching_material_unit"


def test_resolves_page_line_locator_without_unit(source) -> None:
    reference = source.reference(UNIT_OXIDATION)
    page = reference["locator"]["pdf_page"]
    line_ids = reference["locator"]["line_ids"][:2]
    page_reference = {
        "source_type": "teaching_material",
        "material_id": source.material_id,
        "source_version": source.asset_version,
        "pdf_sha256": source.pdf_sha256,
        "locator": {"pdf_page": page, "line_ids": line_ids},
    }
    resolved = source.resolve(page_reference)
    assert resolved["segment_kind"] == "teaching_material_page_lines"
    assert len(resolved["segment_sha256"]) == 64


def test_unknown_material_and_unknown_version_are_rejected(source) -> None:
    reference = _reference(source)
    unknown_material = {**reference, "material_id": "lm-0000000000000000"}
    with pytest.raises(MaterialSourceError, match="unknown material_id"):
        source.resolve(unknown_material)
    unknown_document = {**reference, "source_document_id": "tm-src-unknown"}
    with pytest.raises(MaterialSourceError, match="unknown source_document_id"):
        source.resolve(unknown_document)
    wrong_version = {**reference, "source_version": "TM-9.9"}
    with pytest.raises(MaterialSourceError, match="source_version mismatch"):
        source.resolve(wrong_version)


def test_unknown_location_and_wrong_fingerprints_are_rejected(source) -> None:
    reference = _reference(source)
    unknown_unit = {
        **reference,
        "locator": {**reference["locator"], "unit_id": "tmu-does-not-exist"},
    }
    with pytest.raises(MaterialSourceError, match="unknown source location"):
        source.resolve(unknown_unit)
    wrong_page = {
        **reference,
        "locator": {**reference["locator"], "pdf_page": 99},
    }
    with pytest.raises(MaterialSourceError, match="outside unit"):
        source.resolve(wrong_page)
    unknown_lines = {
        **reference,
        "locator": {**reference["locator"], "line_ids": ["p99-l999"]},
    }
    with pytest.raises(MaterialSourceError, match="unknown line_ids"):
        source.resolve(unknown_lines)
    wrong_pdf = {**reference, "pdf_sha256": "0" * 64}
    with pytest.raises(MaterialSourceError, match="pdf_sha256 fingerprint mismatch"):
        source.resolve(wrong_pdf)
    wrong_segment = {**reference, "segment_sha256": "0" * 64}
    with pytest.raises(MaterialSourceError, match="segment content fingerprint mismatch"):
        source.resolve(wrong_segment)
    wrong_page_lines = {
        "source_type": "teaching_material",
        "material_id": source.material_id,
        "source_version": source.asset_version,
        "locator": {"pdf_page": 999, "line_ids": ["p999-l001"]},
    }
    with pytest.raises(MaterialSourceError, match="unknown source location: pdf_page"):
        source.resolve(wrong_page_lines)


def test_prose_or_incomplete_references_are_not_source_evidence(source) -> None:
    with pytest.raises(MaterialSourceError, match="non-empty object"):
        source.resolve("model-generated prose claiming this is confirmed")
    with pytest.raises(MaterialSourceError, match="source_type"):
        source.resolve({"material_id": source.material_id, "locator": {"unit_id": UNIT_OXIDATION}})
    with pytest.raises(MaterialSourceError, match="requires material_id or source_document_id"):
        source.resolve({"source_type": "teaching_material", "source_version": "TM-0.1"})
    with pytest.raises(MaterialSourceError, match="source location"):
        source.resolve({
            "source_type": "teaching_material",
            "material_id": source.material_id,
            "source_version": source.asset_version,
        })
    no_fingerprint = _reference(source)
    no_fingerprint.pop("source_version")
    no_fingerprint.pop("pdf_sha256")
    with pytest.raises(MaterialSourceError, match="requires source_version or content fingerprint"):
        source.resolve(no_fingerprint)


def test_model_prose_cannot_confirm_and_provenance_survives_readback(
    tmp_path: Path, source: TeachingMaterialSource
) -> None:
    store = KnowledgeEvolutionStore(
        canonical=CanonicalStore(),
        root=tmp_path / "evolution",
        source_resolver=source,
    )
    created = store.create_node_candidate(
        canonical_name="氧化还原反应的特征与本质",
        subject="化学",
        local_key="oxidation-reduction-feature-essence",
        source=source.reference(UNIT_OXIDATION),
        actor="material-ingestion-job",
    )
    node_id = created["node"]["node_id"]
    # 1) model prose alone is not source evidence
    with pytest.raises(KnowledgeEvolutionError, match="structured source reference"):
        store.set_status(
            node_id,
            "confirmed",
            actor="ingest-job",
            evidence={"decision": "approved", "source": "the model says this is correct"},
        )
    # 2) a structurally shaped but unknown reference is not resolvable
    with pytest.raises(KnowledgeEvolutionError, match="not resolvable"):
        store.set_status(
            node_id,
            "confirmed",
            actor="ingest-job",
            evidence={
                "decision": "approved",
                "source": {
                    "source_type": "teaching_material",
                    "material_id": "lm-0000000000000000",
                    "source_version": "TM-0.1",
                    "pdf_sha256": source.pdf_sha256,
                    "locator": {"unit_id": UNIT_OXIDATION},
                },
            },
        )
    # 3) a wrong segment fingerprint is rejected
    wrong = source.reference(UNIT_OXIDATION)
    wrong["segment_sha256"] = "0" * 64
    with pytest.raises(KnowledgeEvolutionError, match="not resolvable"):
        store.set_status(
            node_id,
            "confirmed",
            actor="ingest-job",
            evidence={"decision": "approved", "source": wrong},
        )
    assert store.get_node(node_id)["status"] == "candidate"
    assert not [e for e in store.list_events() if e["op"] == "node_status_changed"]
    # 4) a structurally valid + resolvable reference confirms; the resolved summary is kept
    valid = source.reference(UNIT_OXIDATION)
    event = store.set_status(
        node_id,
        "confirmed",
        actor="owner-review",
        evidence={"decision": "approved", "source": valid, "note": "isolated-test"},
    )
    assert event["evidence"]["source"] == valid
    validation = event["evidence"]["source_validation"][0]
    assert validation["resolved"] is True
    assert validation["material_id"] == source.material_id
    assert validation["segment_sha256"] == valid["segment_sha256"]
    # 5) provenance survives journal read-back from a fresh store instance
    reader = KnowledgeEvolutionStore(
        canonical=CanonicalStore(),
        root=tmp_path / "evolution",
        source_resolver=source,
    )
    assert reader.get_node(node_id)["status"] == "confirmed"
    events = [e for e in reader.list_events() if e["op"] == "node_status_changed"]
    assert len(events) == 1
    assert events[0]["evidence"]["source"] == valid
    assert reader.get_node(node_id)["source"] == valid
    resolved_again = source.resolve(events[0]["evidence"]["source"])
    assert resolved_again["segment_sha256"] == valid["segment_sha256"]
