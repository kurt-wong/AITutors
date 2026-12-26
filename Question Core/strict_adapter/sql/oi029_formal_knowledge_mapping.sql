-- OI-029-03 formal question-knowledge mapping schema (isolated PostgreSQL).
-- QCore-owned; apply only to an explicitly isolated QCore database.
CREATE TABLE IF NOT EXISTS qcore_formal_mapping_versions (
    question_id TEXT NOT NULL,
    revision_id TEXT NOT NULL,
    mapping_version TEXT NOT NULL,
    status TEXT NOT NULL,
    input_sha256 TEXT,
    contract_version TEXT,
    foundation_version TEXT,
    model_id TEXT,
    model_version TEXT,
    prompt_version TEXT,
    source_run_id TEXT,
    reason TEXT,
    created_at TEXT NOT NULL,
    confirmation_method TEXT,
    reviewed_at TEXT,
    reviewed_by TEXT,
    review_note TEXT,
    PRIMARY KEY (question_id, revision_id, mapping_version)
);
CREATE TABLE IF NOT EXISTS qcore_formal_mapping_nodes (
    question_id TEXT NOT NULL,
    revision_id TEXT NOT NULL,
    mapping_version TEXT NOT NULL,
    node_id TEXT NOT NULL,
    role TEXT NOT NULL,
    parent_primary_node_id TEXT,
    confidence DOUBLE PRECISION,
    confidence_level TEXT,
    confidence_source TEXT,
    evidence_quote TEXT NOT NULL,
    evidence_anchor_json TEXT,
    reason TEXT,
    rule_ids_json TEXT,
    created_at TEXT NOT NULL,
    PRIMARY KEY (question_id, revision_id, mapping_version, node_id, role)
);
CREATE INDEX IF NOT EXISTS ix_qcore_formal_mapping_node
    ON qcore_formal_mapping_nodes(node_id, role);
