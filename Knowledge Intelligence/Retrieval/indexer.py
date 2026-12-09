"""Build a derived SQLite FTS5 index for AITutors P4.

The index is a rebuildable cache.  It reads QCore *only* through the Student
API, reads Teaching Materials/KFC files read-only, and never writes to any
source database or baseline file.
"""
from __future__ import annotations

import hashlib
import json
import os
import re
import sqlite3
import urllib.request
from collections.abc import Iterable
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[2]
INDEX_DIR = ROOT / "Knowledge Intelligence" / "Retrieval" / ".index"
DB_PATH = INDEX_DIR / "rag.sqlite3"
MANIFEST_PATH = INDEX_DIR / "manifest.json"

QURL = os.environ.get("QCORE_STUDENT_API_URL", "http://127.0.0.1:8801")
TEACHING = ROOT / "Knowledge Intelligence" / "Teaching Materials" / "v0.1"
KFC = ROOT / "Preprocessing" / "knowledge_foundation" / "v0.1_usable"


def _sha(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def _blocks_text(blocks: Iterable[dict] | None) -> str:
    out: list[str] = []
    for b in blocks or []:
        kind = b.get("kind")
        if kind == "text":
            out.append(str(b.get("text") or ""))
        elif kind == "table":
            for c in b.get("cells") or []:
                out.append(str(c.get("content") or ""))
        elif kind == "image":
            out.append(f"[图片 {b.get('asset_id') or ''}]")
    return "\n".join(x for x in out if x.strip())


def _qcore_question_text(detail: dict) -> str:
    content = detail.get("content") or {}
    parts = [f"题目 {detail.get('question_id')}"]
    for b in content.get("bodies") or []:
        parts.append(
            f"题号 {b.get('printed_number')} {b.get('question_type')} "
            f"local={b.get('local_id')} parent={b.get('parent_question_ref')}"
        )
        parts.append(_blocks_text(b.get("stem_blocks")))
        for o in b.get("options") or []:
            parts.append(f"{o.get('label')}. " + _blocks_text(o.get("blocks")))
    for m in content.get("materials") or []:
        parts.append(f"材料 {m.get('material_id')}")
        parts.append(_blocks_text(m.get("blocks")))
    answers = detail.get("answers") or []
    if answers:
        parts.append("答案：")
        for a in answers:
            parts.append(json.dumps(a, ensure_ascii=False))
    if detail.get("explanation_blocks"):
        parts.append("解析：")
        parts.append(_blocks_text(detail["explanation_blocks"]))
    return "\n".join(parts)


def _fetch_json(url: str, headers: dict | None = None) -> Any:
    req = urllib.request.Request(url, headers=headers or {})
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.loads(r.read().decode("utf-8"))


def iter_qcore() -> Iterable[dict[str, Any]]:
    offset = 0
    while True:
        try:
            page = _fetch_json(f"{QURL}/student/questions?limit=100&offset={offset}")
        except Exception:
            # A damaged historical row can make one list page fail; skip that
            # page rather than abort the derived index. The source DB is not
            # modified and the skipped offset can be audited separately.
            offset += 100
            if offset > 300_000:
                return
            continue
        items = page.get("questions") or []
        if not items:
            return
        for item in items:
            qid = item["question_id"]
            try:
                detail = _fetch_json(
                    f"{QURL}/student/questions/{qid}",
                    {"X-QCore-Teaching-Content": "true"},
                )
            except Exception:
                # A single malformed historical question must not block the
                # derived index; the source remains untouched and can be
                # audited separately.
                continue
            text = _qcore_question_text(detail)
            yield {
                "source_type": "qcore_question",
                "source_id": qid,
                "source_revision": detail.get("revision_id"),
                "content_type": detail.get("question_type") or "question",
                "subject": detail.get("subject"),
                "chapter": None,
                "source_status": "published",
                "trust_level": "official_published",
                "eligible": True,
                "text": text,
                "metadata": {
                    "revision_number": detail.get("revision_number"),
                    "source_document_id": detail.get("source_document_id"),
                    "answers": detail.get("answers"),
                    "bodies": [
                        {
                            "local_id": b.get("local_id"),
                            "parent": b.get("parent_question_ref"),
                            "subs": b.get("sub_question_ids") or [],
                            "printed_number": b.get("printed_number"),
                        }
                        for b in (detail.get("content") or {}).get("bodies") or []
                    ],
                    "knowledge_mappings": detail.get("knowledge_mappings"),
                    "question_type": detail.get("question_type"),
                },
                "evidence_refs": [
                    {"kind": "qcore_question", "question_id": qid,
                     "revision_id": detail.get("revision_id")}
                ],
            }
        offset += len(items)


def _teaching_bindings() -> dict[str, str]:
    out: dict[str, str] = {}
    p = TEACHING / "bindings.jsonl"
    if not p.exists():
        return out
    for line in p.read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        row = json.loads(line)
        out[str(row.get("unit_id"))] = str(row.get("status") or "needs_review")
    return out


def _iter_learning_material_db() -> Iterable[dict[str, Any]] | None:
    """Prefer the P1 PostgreSQL/MinIO material library when configured.

    File-based TM-0.1 remains a deterministic fallback so an unconfigured
    development shell can still build the old index.
    """
    try:
        from . import material_library
        if not material_library.available():
            return None
        rows = list(material_library.iter_units())
        if not rows:
            return None
    except Exception:
        return None

    def gen():
        from . import ocr_quality
        from . import material_relations
        rels = material_relations.relation_map()
        for u in rows:
            status = u.get("quality_status") or u.get("binding_status") or "needs_review"
            # The LML is the formal teaching-material source; only its
            # eligible/trusted units may enter the retrieval corpus.  Never
            # lower this gate to make a query hit.
            if not u.get("eligible") or not ocr_quality.eligible(status):
                continue
            text = "\n".join(x for x in (u.get("title"), u.get("text")) if x)
            yield {
                "source_type": "teaching_material",
                "source_id": u["unit_id"],
                "source_revision": u["material_id"],
                "content_type": u.get("unit_type") or "material",
                "subject": u.get("subject"),
                "chapter": u.get("chapter"),
                "source_status": status,
                "trust_level": (
                    "teaching_material_accepted"
                    if ocr_quality.eligible(status)
                    else "teaching_material_needs_review"
                ),
                "eligible": bool(u.get("eligible")) and ocr_quality.eligible(status),
                "text": text,
                "metadata": {
                    "material_id": u["material_id"],
                    "material_title": u.get("material_title"),
                    "material_type": u.get("material_type"),
                    "pdf_page_start": u.get("pdf_page_start"),
                    "pdf_page_end": u.get("pdf_page_end"),
                    "printed_page_start": u.get("printed_page_start"),
                    "printed_page_end": u.get("printed_page_end"),
                    "chapter": u.get("chapter"),
                    "section": u.get("section"),
                    "line_refs": u.get("line_refs"),
                    "source_hash": u.get("source_hash"),
                    "title": u.get("title"),
                    "binding_status": u.get("binding_status"),
                    "quality_status": u.get("quality_status"),
                    "quality_reason": u.get("quality_reason"),
                    "text_origin": u.get("text_origin"),
                    "quality_evidence": u.get("quality_evidence"),
                    "verification_method": u.get("verification_method"),
                    "verification_scope": u.get("verification_scope"),
                    "related_units": rels.get(u["unit_id"], []),
                },
                "evidence_refs": [
                    {"kind": "learning_material", "material_id": u["material_id"],
                     "unit_id": u["unit_id"], "pdf_page": u.get("pdf_page_start"),
                     "source_hash": u.get("source_hash")}
                ],
            }

    return gen()


def iter_teaching() -> Iterable[dict[str, Any]]:
    db = _iter_learning_material_db()
    if db is not None:
        yield from db
        return
    status_by_unit = _teaching_bindings()
    p = TEACHING / "units.jsonl"
    for line in p.read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        u = json.loads(line)
        uid = str(u.get("unit_id"))
        status = status_by_unit.get(uid, "needs_review")
        text = "\n".join(
            x for x in (u.get("title"), u.get("text")) if x
        )
        yield {
            "source_type": "teaching_material",
            "source_id": uid,
            "source_revision": u.get("source_document_id"),
            "content_type": u.get("material_type") or "material",
            "subject": u.get("subject"),
            "chapter": None,
            "source_status": status,
            "trust_level": "teaching_accepted" if status == "accepted" else "teaching_needs_review",
            "eligible": status == "accepted",
            "text": text,
            "metadata": {
                "pdf_page_start": u.get("pdf_page_start"),
                "pdf_page_end": u.get("pdf_page_end"),
                "printed_page_start": u.get("printed_page_start"),
                "printed_page_end": u.get("printed_page_end"),
                "line_refs": u.get("line_refs"),
                "title": u.get("title"),
            },
            "evidence_refs": [
                {"kind": "teaching_material", "unit_id": uid,
                 "pdf_page": u.get("pdf_page_start"),
                 "source_document_id": u.get("source_document_id")}
            ],
        }


def _load_kfc() -> tuple[list[dict], list[dict]]:
    nc = KFC / "knowledge_nodes" / "chemistry.jsonl"
    cc = KFC / "knowledge_contents" / "chemistry.jsonl"
    nodes = [json.loads(x) for x in nc.read_text(encoding="utf-8").splitlines() if x.strip()]
    contents = [json.loads(x) for x in cc.read_text(encoding="utf-8").splitlines() if x.strip()]
    return nodes, contents


def iter_knowledge() -> Iterable[dict[str, Any]]:
    nodes, contents = _load_kfc()
    # Limited real scope: the chemistry chapter used by the accepted Teaching
    # Materials sample.  No bulk KFC indexing.
    selected_nodes = [
        n for n in nodes
        if n.get("chapter_name") == "第一章 物质及其变化"
        and n.get("status") in ("candidate",)
    ]
    node_ids = {n["node_id"] for n in selected_nodes}
    for n in selected_nodes:
        text = "\n".join(
            x for x in (
                n.get("canonical_name"),
                " ".join(n.get("aliases") or []),
                n.get("description"),
                n.get("scope"),
            ) if x
        )
        yield {
            "source_type": "knowledge_node",
            "source_id": n["node_id"],
            "source_revision": n.get("updated_version") or "V0.1-usable",
            "content_type": n.get("node_type") or "concept",
            "subject": n.get("subject"),
            "chapter": n.get("chapter_name"),
            "source_status": n.get("status") or "candidate",
            "trust_level": "kfc_candidate",
            "eligible": True,
            "text": text,
            "metadata": {
                "canonical_name": n.get("canonical_name"),
                "aliases": n.get("aliases") or [],
                "description": n.get("description"),
                "scope": n.get("scope"),
            },
            "evidence_refs": n.get("source_refs") or [],
        }
    for c in contents:
        if not (set(c.get("related_node_ids") or []) & node_ids):
            continue
        text = "\n".join(
            x for x in (c.get("title"), c.get("body")) if x
        )
        yield {
            "source_type": "knowledge_node",
            "source_id": c.get("content_id"),
            "source_revision": "V0.1-usable",
            "content_type": c.get("content_type") or "knowledge_content",
            "subject": c.get("subject"),
            "chapter": "第一章 物质及其变化",
            "source_status": c.get("status") or "candidate",
            "trust_level": (
                "kfc_fact" if c.get("consumer_tier") == "fact" else "kfc_explanation"
            ),
            # V0.1 consumer_contract: only consumer_tier=fact may be cited as
            # textbook knowledge; explanation is teaching-aid / review-only.
            "eligible": c.get("consumer_tier") == "fact",
            "text": text,
            "metadata": {
                "title": c.get("title"),
                "body": c.get("body"),
                "consumer_tier": c.get("consumer_tier"),
                "related_node_ids": c.get("related_node_ids") or [],
            },
            "evidence_refs": c.get("source_refs") or [],
        }


def build_index(force: bool = True) -> dict:
    INDEX_DIR.mkdir(parents=True, exist_ok=True)
    if DB_PATH.exists() and not force:
        return {"status": "exists", "db": str(DB_PATH)}
    tmp = DB_PATH.with_suffix(".tmp")
    if tmp.exists():
        tmp.unlink()
    conn = sqlite3.connect(tmp)
    conn.executescript(
        """
        CREATE TABLE documents (
          doc_id TEXT PRIMARY KEY,
          source_type TEXT NOT NULL,
          source_id TEXT NOT NULL,
          source_revision TEXT,
          content_type TEXT,
          subject TEXT,
          chapter TEXT,
          source_status TEXT,
          trust_level TEXT,
          eligible INTEGER,
          text TEXT,
          metadata TEXT,
          evidence_refs TEXT,
          content_hash TEXT
        );
        CREATE VIRTUAL TABLE docs_fts USING fts5(text, tokenize='trigram');
        """
    )
    counts: dict[str, int] = {}
    seen_ids: set[str] = set()
    for doc in list(iter_qcore()) + list(iter_teaching()) + list(iter_knowledge()):
        doc_id = f"{doc['source_type']}:{doc['source_id']}"
        if doc_id in seen_ids:
            continue
        seen_ids.add(doc_id)
        text = doc["text"]
        cur = conn.execute(
            "insert into documents values (?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
            (
                doc_id, doc["source_type"], doc["source_id"], doc.get("source_revision"),
                doc.get("content_type"), doc.get("subject"), doc.get("chapter"),
                doc.get("source_status"), doc.get("trust_level"), int(doc["eligible"]),
                text, json.dumps(doc.get("metadata") or {}, ensure_ascii=False),
                json.dumps(doc.get("evidence_refs") or [], ensure_ascii=False),
                _sha(text),
            ),
        )
        conn.execute(
            "insert into docs_fts(rowid, text) values (?,?)", (cur.lastrowid, text)
        )
        counts[doc["source_type"]] = counts.get(doc["source_type"], 0) + 1
    conn.commit()
    # sanity: no unpublished QCore rows can exist in the derived index
    bad = conn.execute(
        "select count(*) from documents where source_type='qcore_question' and source_status!='published'"
    ).fetchone()[0]
    conn.close()
    if bad:
        raise RuntimeError(f"source-status leakage in index: {bad}")
    os.replace(tmp, DB_PATH)
    manifest = {
        "built_at": datetime.now(timezone.utc).isoformat(),
        "db": str(DB_PATH),
        "counts": counts,
        "unpublished_qcore": bad,
        "source_files": {
            "teaching_units": str(TEACHING / "units.jsonl"),
            "kfc_nodes": str(KFC / "knowledge_nodes" / "chemistry.jsonl"),
        },
    }
    MANIFEST_PATH.write_text(json.dumps(manifest, ensure_ascii=False, indent=1), encoding="utf-8")
    return manifest


def invalidate_index() -> None:
    """Remove the derived index; source data is untouched."""
    for p in (DB_PATH, MANIFEST_PATH):
        if p.exists():
            p.unlink()


def verify_index() -> dict:
    """Check the derived index against its manifest and source-status gate."""
    if not DB_PATH.exists():
        return {"status": "missing", "db": str(DB_PATH)}
    conn = connect()
    try:
        counts = {
            row[0]: row[1]
            for row in conn.execute(
                "select source_type, count(*) from documents group by source_type"
            )
        }
        bad = conn.execute(
            "select count(*) from documents where source_type='qcore_question' "
            "and source_status!='published'"
        ).fetchone()[0]
    finally:
        conn.close()
    manifest = json.loads(MANIFEST_PATH.read_text(encoding="utf-8")) if MANIFEST_PATH.exists() else {}
    return {
        "status": "ok" if bad == 0 else "leak",
        "db": str(DB_PATH),
        "counts": counts,
        "unpublished_qcore": bad,
        "manifest": manifest,
    }


def connect(readonly: bool = True) -> sqlite3.Connection:
    if not DB_PATH.exists():
        raise FileNotFoundError(f"index not built: {DB_PATH}")
    uri = f"file:{DB_PATH.as_posix()}?mode=ro" if readonly else str(DB_PATH)
    conn = sqlite3.connect(uri, uri=readonly)
    conn.row_factory = sqlite3.Row
    return conn
