"""Question->knowledge lexical mapping: evidence and no-match behavior."""
from strict_adapter.knowledge_map import map_question


def test_maps_primary_with_real_evidence():
    nodes = [{
        "node_id": "kfch:test:1",
        "subject": "化学",
        "structure_id": "cs:test",
        "canonical_name": "氧化还原反应",
        "names": ["氧化还原反应"],
        "description": "",
    }]
    rows = map_question("该反应属于氧化还原反应，硅元素化合价变化。", nodes)
    assert rows and rows[0]["role"] == "primary"
    assert rows[0]["node_id"] == "kfch:test:1"
    assert "氧化还原反应" in rows[0]["evidence_quote"]


def test_no_keyword_returns_no_mapping():
    nodes = [{
        "node_id": "kfch:test:2",
        "subject": "化学",
        "structure_id": "cs:test",
        "canonical_name": "氧化还原反应",
        "names": ["氧化还原反应"],
        "description": "",
    }]
    assert map_question("这是一道与化学无关的题目。", nodes) == []
