"""C1: asset provenance must not create a new revision by itself."""

from __future__ import annotations

import sys
from pathlib import Path
from types import SimpleNamespace

QCORE_ROOT = Path(__file__).resolve().parents[2]
if str(QCORE_ROOT) not in sys.path:
    sys.path.insert(0, str(QCORE_ROOT))

from strict_adapter.ingest import _content_equivalent_ignoring_asset_provenance  # noqa: E402


class _Dump:
    def __init__(self, data):
        self._data = data

    def model_dump(self, mode="json"):
        return dict(self._data)


def _revision(asset_source: str, *, text="same", image_hash="img-hash"):
    asset = {
        "asset_id": "img-1",
        "asset_role": "figure",
        "content_hash": image_hash,
        "source_id": asset_source,
        "storage_path": f"imgs/{asset_source}.jpg",
        "note": f"src={asset_source}.jpg",
    }
    content = {
        "assets": [asset],
        "bodies": [{"local_id": "q1", "stem_blocks": [{"kind": "text", "text": text}]}],
        "materials": [],
    }
    return SimpleNamespace(
        content=_Dump(content), answers=[], explanation_blocks=[]
    )


def test_only_asset_source_identity_changes_is_content_equivalent():
    assert _content_equivalent_ignoring_asset_provenance(
        _revision("paper-original.md"),
        _revision("paper-copy.md"),
    )


def test_real_text_change_is_not_equivalent():
    assert not _content_equivalent_ignoring_asset_provenance(
        _revision("paper.md", text="original"),
        _revision("paper.md", text="changed"),
    )


def test_image_content_hash_change_is_not_equivalent():
    assert not _content_equivalent_ignoring_asset_provenance(
        _revision("paper.md", image_hash="old"),
        _revision("paper.md", image_hash="new"),
    )
