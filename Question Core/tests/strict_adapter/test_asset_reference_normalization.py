"""Asset reference provenance normalization and mixed-answer guard."""

from __future__ import annotations

import sys
from pathlib import Path

QCORE_ROOT = Path(__file__).resolve().parents[2]
if str(QCORE_ROOT) not in sys.path:
    sys.path.insert(0, str(QCORE_ROOT))

from strict_adapter.mapper import _asset_id_candidates  # noqa: E402


def test_duplicated_image_infix_is_resolved_exactly():
    assert _asset_id_candidates("img_in_image_chart_box_568_1174_967_1438") == [
        "img_in_image_chart_box_568_1174_967_1438",
        "img_in_chart_box_568_1174_967_1438",
    ]


def test_no_unrelated_asset_id_rewrite():
    assert _asset_id_candidates("img_in_image_box_1_2_3_4") == [
        "img_in_image_box_1_2_3_4",
        "img_in_box_1_2_3_4",
    ]
    assert _asset_id_candidates("img_in_chart_box_1_2_3_4") == [
        "img_in_chart_box_1_2_3_4"
    ]
