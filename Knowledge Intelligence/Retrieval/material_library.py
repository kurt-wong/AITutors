"""Learning Material Library P1: PDF in MinIO, metadata/units/chunks in PostgreSQL.

This is deliberately separate from QCore:
  * QCore facts stay in QCore and are never written here.
  * The original PDF is uploaded read-only to MinIO.
  * Units/chunks are derived records pointing back to material_id, PDF pages,
    source hash and the TM-0.1 unit id.

The default database is the isolated `qcore_dev_test` database, not the
production QCore database. Credentials are supplied through environment
variables; no secret is committed.
"""
from __future__ import annotations

import hashlib
import json
import os
from pathlib import Path
from typing import Any, Iterator

ROOT = Path(__file__).resolve().parents[2]
SCHEMA = "learning_materials"
BUCKET = os.environ.get("LEARNING_MATERIAL_BUCKET", "aitutors-learning-materials")
TM = ROOT / "Knowledge Intelligence" / "Teaching Materials" / "v0.1"
PDF = ROOT / "Knowledge Intelligence" / "tests" / "教辅书" / "26版 化学 必刷题 狂K重点 （必修一）(1).pdf"


def _db_url() -> str:
    url = os.environ.get("LEARNING_MATERIAL_DB_URL", "").strip()
    if not url:
        # Local default; password is supplied by the process environment.
        raise RuntimeError("LEARNING_MATERIAL_DB_URL is not configured")
    return url.replace("postgresql+psycopg2://", "postgresql://", 1)


def connect():
    import psycopg2

    return psycopg2.connect(_db_url())


def _minio():
    import boto3

    endpoint = os.environ.get("MINIO_ENDPOINT", "http://127.0.0.1:59000")
    access = os.environ.get("MINIO_ROOT_USER") or os.environ.get("MINIO_ACCESS_KEY")
    secret = os.environ.get("MINIO_ROOT_PASSWORD") or os.environ.get("MINIO_SECRET_KEY")
    if not access or not secret:
        raise RuntimeError("MinIO credentials are not configured")
    client = boto3.client(
        "s3", endpoint_url=endpoint,
        aws_access_key_id=access, aws_secret_access_key=secret,
        region_name="us-east-1",
    )
    try:
        client.head_bucket(Bucket=BUCKET)
    except Exception:
        client.create_bucket(Bucket=BUCKET)
    return client


def available() -> bool:
    try:
        with connect() as c:
            with c.cursor() as cur:
                cur.execute(
                    "select count(*) from information_schema.tables "
                    "where table_schema=%s and table_name='material'", (SCHEMA,)
                )
                return bool(cur.fetchone()[0])
    except Exception:
        return False


def ensure_schema() -> None:
    with connect() as c:
        with c.cursor() as cur:
            cur.execute(f"CREATE SCHEMA IF NOT EXISTS {SCHEMA}")
            cur.execute(f"""
                CREATE TABLE IF NOT EXISTS {SCHEMA}.material (
                  material_id TEXT PRIMARY KEY,
                  title TEXT NOT NULL,
                  material_type TEXT NOT NULL,
                  subject TEXT NOT NULL,
                  grade TEXT,
                  edition TEXT,
                  source_file_id TEXT NOT NULL,
                  file_hash TEXT NOT NULL UNIQUE,
                  visibility TEXT NOT NULL DEFAULT 'private',
                  processing_status TEXT NOT NULL DEFAULT 'processed',
                  bucket TEXT NOT NULL,
                  object_key TEXT NOT NULL,
                  page_count INTEGER,
                  pdf_page_start INTEGER,
                  pdf_page_end INTEGER,
                  printed_page_start INTEGER,
                  printed_page_end INTEGER,
                  chapter TEXT,
                  created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
                  updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
                )
            """)
            cur.execute(f"""
                CREATE TABLE IF NOT EXISTS {SCHEMA}.material_unit (
                  unit_id TEXT PRIMARY KEY,
                  material_id TEXT NOT NULL REFERENCES {SCHEMA}.material(material_id) ON DELETE CASCADE,
                  chapter TEXT,
                  section TEXT,
                  unit_type TEXT NOT NULL,
                  title TEXT,
                  text TEXT NOT NULL,
                  pdf_page_start INTEGER,
                  pdf_page_end INTEGER,
                  printed_page_start INTEGER,
                  printed_page_end INTEGER,
                  source_hash TEXT NOT NULL,
                  line_refs JSONB NOT NULL DEFAULT '[]'::jsonb,
                  binding_status TEXT,
                  eligible BOOLEAN NOT NULL DEFAULT FALSE,
                  metadata JSONB NOT NULL DEFAULT '{{}}'::jsonb,
                  created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
                )
            """)
            cur.execute(f"""
                CREATE TABLE IF NOT EXISTS {SCHEMA}.material_chunk (
                  chunk_id TEXT PRIMARY KEY,
                  unit_id TEXT NOT NULL REFERENCES {SCHEMA}.material_unit(unit_id) ON DELETE CASCADE,
                  material_id TEXT NOT NULL REFERENCES {SCHEMA}.material(material_id) ON DELETE CASCADE,
                  chunk_index INTEGER NOT NULL,
                  text TEXT NOT NULL,
                  pdf_page_start INTEGER,
                  pdf_page_end INTEGER,
                  source_hash TEXT NOT NULL,
                  metadata JSONB NOT NULL DEFAULT '{{}}'::jsonb,
                  created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
                )
            """)
            # P2 additive columns; P1 rows keep their original decision.
            cur.execute(f"ALTER TABLE {SCHEMA}.material ADD COLUMN IF NOT EXISTS version_group TEXT")
            cur.execute(f"ALTER TABLE {SCHEMA}.material ADD COLUMN IF NOT EXISTS version_label TEXT")
            cur.execute(f"ALTER TABLE {SCHEMA}.material_unit ADD COLUMN IF NOT EXISTS quality_status TEXT")
            cur.execute(f"ALTER TABLE {SCHEMA}.material_unit ADD COLUMN IF NOT EXISTS quality_reason TEXT")
            cur.execute(f"ALTER TABLE {SCHEMA}.material_unit ADD COLUMN IF NOT EXISTS text_origin TEXT")
            cur.execute(f"ALTER TABLE {SCHEMA}.material_unit ADD COLUMN IF NOT EXISTS quality_evidence JSONB")
            cur.execute(f"ALTER TABLE {SCHEMA}.material_unit ADD COLUMN IF NOT EXISTS verification_method TEXT")
            cur.execute(f"ALTER TABLE {SCHEMA}.material_unit ADD COLUMN IF NOT EXISTS verification_scope TEXT")
            cur.execute(f"ALTER TABLE {SCHEMA}.material_unit ADD COLUMN IF NOT EXISTS verified_at TIMESTAMPTZ")
            cur.execute(f"ALTER TABLE {SCHEMA}.material_unit ADD COLUMN IF NOT EXISTS ocr_run_id TEXT")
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


def _sha(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for block in iter(lambda: f.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest()


def _binding_status() -> dict[str, str]:
    out: dict[str, str] = {}
    p = TM / "bindings.jsonl"
    if p.exists():
        for line in p.read_text(encoding="utf-8").splitlines():
            if line.strip():
                row = json.loads(line)
                out[str(row.get("unit_id"))] = str(row.get("status") or "needs_review")
    return out


def ingest_sample() -> dict[str, Any]:
    """Upload the real teaching PDF and materialize TM-0.1 units/chunks."""
    if not PDF.is_file():
        raise FileNotFoundError(PDF)
    ensure_schema()
    digest = _sha(PDF)
    material_id = f"lm-{digest[:16]}"
    source = json.loads((TM / "source.json").read_text(encoding="utf-8"))
    units = [json.loads(x) for x in (TM / "units.jsonl").read_text(encoding="utf-8").splitlines() if x.strip()]
    binding = _binding_status()
    object_key = f"materials/{material_id}/original.pdf"
    s3 = _minio()
    # Idempotent object put; local MinIO accepts a 159 MB single PUT.
    s3.put_object(
        Bucket=BUCKET, Key=object_key, Body=PDF.read_bytes(),
        ContentType="application/pdf",
        Metadata={"sha256": digest, "material-id": material_id,
                  # S3 user metadata must be ASCII; keep the display name in
                  # PostgreSQL, not in an invalid header.
                  "original-filename": "~" + hashlib.sha256(PDF.name.encode()).hexdigest()[:32]},
    )
    with connect() as c:
        with c.cursor() as cur:
            cur.execute(f"""
                INSERT INTO {SCHEMA}.material
                  (material_id,title,material_type,subject,grade,edition,source_file_id,
                   file_hash,visibility,processing_status,bucket,object_key,page_count,
                   pdf_page_start,pdf_page_end,printed_page_start,printed_page_end,chapter)
                VALUES (%s,%s,%s,%s,%s,%s,%s,%s,'private','processed',%s,%s,%s,%s,%s,%s,%s,%s)
                ON CONFLICT (material_id) DO UPDATE SET
                  title=EXCLUDED.title, material_type=EXCLUDED.material_type,
                  subject=EXCLUDED.subject, file_hash=EXCLUDED.file_hash,
                  object_key=EXCLUDED.object_key, page_count=EXCLUDED.page_count,
                  pdf_page_start=EXCLUDED.pdf_page_start, pdf_page_end=EXCLUDED.pdf_page_end,
                  printed_page_start=EXCLUDED.printed_page_start, printed_page_end=EXCLUDED.printed_page_end,
                  chapter=EXCLUDED.chapter, updated_at=NOW()
            """, (
                material_id, source.get("title") or PDF.stem, "solution_book",
                source.get("subject") or "化学", "高一", source.get("edition") or "",
                source.get("source_document_id") or f"tm-src-{digest[:16]}", digest,
                BUCKET, object_key, source.get("page_count"),
                source.get("pdf_page_start"), source.get("pdf_page_end"),
                source.get("printed_page_start"), source.get("printed_page_end"),
                source.get("chapter") or "",
            ))
            for u in units:
                uid = str(u.get("unit_id"))
                status = binding.get(uid, "needs_review")
                cur.execute(f"""
                    INSERT INTO {SCHEMA}.material_unit
                      (unit_id,material_id,chapter,section,unit_type,title,text,
                       pdf_page_start,pdf_page_end,printed_page_start,printed_page_end,
                       source_hash,line_refs,binding_status,eligible,metadata,
                       quality_status,quality_reason,text_origin)
                    VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)
                    ON CONFLICT (unit_id) DO UPDATE SET
                      text=EXCLUDED.text, pdf_page_start=EXCLUDED.pdf_page_start,
                      pdf_page_end=EXCLUDED.pdf_page_end, line_refs=EXCLUDED.line_refs,
                      binding_status=EXCLUDED.binding_status, eligible=EXCLUDED.eligible,
                      metadata=EXCLUDED.metadata, quality_status=EXCLUDED.quality_status,
                      quality_reason=EXCLUDED.quality_reason, text_origin=EXCLUDED.text_origin
                """, (
                    uid, material_id, source.get("chapter") or "", u.get("title") or "",
                    u.get("material_type") or "material", u.get("title") or "",
                    u.get("text") or "", u.get("pdf_page_start"), u.get("pdf_page_end"),
                    u.get("printed_page_start"), u.get("printed_page_end"), digest,
                    json.dumps(u.get("line_refs") or [], ensure_ascii=False), status,
                    status == "accepted",
                    json.dumps({"source_document_id": u.get("source_document_id"),
                                "title": u.get("title"), "text_origin": u.get("text_origin"),
                                "material_type": u.get("material_type")}, ensure_ascii=False),
                    status,
                    "p1_accepted" if status == "accepted" else "p1_needs_review",
                    u.get("text_origin") or "ocr:windows_media_ocr",
                ))
                cur.execute(f"""
                    INSERT INTO {SCHEMA}.material_chunk
                      (chunk_id,unit_id,material_id,chunk_index,text,pdf_page_start,
                       pdf_page_end,source_hash,metadata)
                    VALUES (%s,%s,%s,0,%s,%s,%s,%s,%s)
                    ON CONFLICT (chunk_id) DO UPDATE SET
                      text=EXCLUDED.text, pdf_page_start=EXCLUDED.pdf_page_start,
                      pdf_page_end=EXCLUDED.pdf_page_end, metadata=EXCLUDED.metadata
                """, (
                    f"{uid}#c0", uid, material_id, u.get("text") or "",
                    u.get("pdf_page_start"), u.get("pdf_page_end"), digest,
                    json.dumps({"source_document_id": u.get("source_document_id")}, ensure_ascii=False),
                ))
        c.commit()
    return {
        "material_id": material_id, "file_hash": digest, "bucket": BUCKET,
        "object_key": object_key, "units": len(units),
        "accepted": sum(1 for u in units if binding.get(str(u.get("unit_id"))) == "accepted"),
        "needs_review": sum(1 for u in units if binding.get(str(u.get("unit_id"))) != "accepted"),
    }


def iter_units() -> Iterator[dict[str, Any]]:
    ensure_schema()
    with connect() as c:
        with c.cursor() as cur:
            cur.execute(f"""
                SELECT u.unit_id,u.material_id,u.chapter,u.section,u.unit_type,u.title,
                       u.text,u.pdf_page_start,u.pdf_page_end,u.printed_page_start,
                       u.printed_page_end,u.source_hash,u.line_refs,u.binding_status,
                       u.eligible,u.metadata,u.quality_status,u.quality_reason,u.text_origin,
                       u.quality_evidence,u.verification_method,u.verification_scope,u.verified_at,
                       u.ocr_run_id,
                       m.title AS material_title,
                       m.material_type,m.subject,m.file_hash,m.page_count
                FROM {SCHEMA}.material_unit u
                JOIN {SCHEMA}.material m USING (material_id)
                ORDER BY u.unit_id
            """)
            cols = [d[0] for d in cur.description]
            for row in cur.fetchall():
                d = dict(zip(cols, row))
                yield d


def material(material_id: str) -> dict[str, Any] | None:
    ensure_schema()
    with connect() as c:
        with c.cursor() as cur:
            cur.execute(f"SELECT * FROM {SCHEMA}.material WHERE material_id=%s", (material_id,))
            cols = [d[0] for d in cur.description]
            row = cur.fetchone()
            return dict(zip(cols, row)) if row else None
