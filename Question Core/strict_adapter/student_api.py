"""Student-facing read API.

Rules:

* Unpublished questions are not visible.
* Published questions return content.
* Answers, explanations and knowledge mappings are teaching content and are
  returned for every published revision. Consumers decide presentation timing;
  ``review_only`` is not a student-access gate anymore.
* Responses omit ingestion/idempotency/content_hash/internal notes/evidence
  locators.
"""

from __future__ import annotations

import hashlib
import hmac
import os
import re
import secrets
import time
from typing import Callable

from fastapi import FastAPI, Header, HTTPException, Query
from fastapi.responses import JSONResponse

from .source_document_projection import (
    SUMMARY_SCHEMA_VERSION,
    SummaryProjectionError,
)

VISIBILITY_RANK = {"review_only": 0, "student_after_submit": 1, "public": 2}


def submission_token_valid(
    token: str | None, question_id: str, revision_id: str
) -> bool:
    """Verify a short-lived server-issued proof that the caller submitted.

    The token is minted by the trusted practice backend (which checks the
    caller's own submission record) and authenticated with a shared secret.
    The client ``submitted`` boolean is never accepted as proof.
    """
    secret = os.environ.get("QCORE_SUBMISSION_SECRET", "")
    if not secret or not token:
        return False
    parts = token.split(".")
    if len(parts) != 3 or parts[0] != "v1":
        return False
    try:
        expires_at = int(parts[1])
    except ValueError:
        return False
    if expires_at < int(time.time()):
        return False
    payload = f"{question_id}|{revision_id}|{expires_at}"
    expected = hmac.new(
        secret.encode("utf-8"), payload.encode("utf-8"), hashlib.sha256
    ).hexdigest()
    return secrets.compare_digest(expected, parts[2])


def field_visible(visibility: str, submitted: bool) -> bool:
    """Legacy field-level visibility helper (not used by student detail).

    Kept for callers that still need the raw revision-policy semantics; the
    student view deliberately treats answers/explanations as teaching content.
    """
    rank = VISIBILITY_RANK.get(visibility, 0)
    if rank >= 2:
        return True
    if rank == 1:
        return bool(submitted)
    return False


def _block_public(block) -> dict:
    """内容块对学生可见形态（去内部 note）。"""
    kind = block.get("kind") if isinstance(block, dict) else block.kind
    if isinstance(block, dict):
        data = dict(block)
    else:
        data = block.model_dump(mode="json")
    if kind == "text":
        return {"kind": "text", "text": data["text"]}
    if kind == "image":
        return {"kind": "image", "asset_id": data["asset_id"], "alt_text": data.get("alt_text")}
    if kind == "table":
        return {
            "kind": "table",
            "n_rows": data["n_rows"],
            "n_cols": data["n_cols"],
            "cells": [
                {
                    "row_index": c["row_index"],
                    "col_index": c["col_index"],
                    "content": c["content"],
                }
                for c in data["cells"]
            ],
        }
    return {"kind": kind}


def _content_public(content, *, with_order_meta: bool = False) -> dict:
    data = content.model_dump(mode="json")
    # C-CLOSURE C1：学生端只暴露「学生可见内容块实际引用」的资产。
    # 答案区资产（target_path=/answers，不被任何内容块引用）绝不下发。
    referenced: set[str] = set()

    def collect_refs(blocks):
        for b in blocks:
            if isinstance(b, dict) and b.get("kind") == "image":
                referenced.add(b.get("asset_id"))

    for b in data["bodies"]:
        collect_refs(b["stem_blocks"])
        for o in b["options"]:
            collect_refs(o["blocks"])
    for m in data["materials"]:
        collect_refs(m["blocks"])

    # AF2-C 顺序元数据（仅验收通道启用；正式契约输出不变）：
    # 块级 line_start/line_end（图块回退 asset note 的 line_no）+ body.material_ids
    # + material 行区——渲染层据此按源行序合并 materials/bodies，修复 materials-first
    # 顺序错位（Q19/语文材料顺序）。
    line_by_asset: dict[str, int] = {}
    if with_order_meta:
        for a in data["assets"]:
            m = re.search(r"line_no=(\d+)", a.get("note") or "")
            if m:
                line_by_asset[str(a.get("asset_id"))] = int(m.group(1))

    def with_lines(b: dict) -> dict:
        out = _block_public(b)
        if with_order_meta:
            ls, le = b.get("line_start"), b.get("line_end")
            if out.get("kind") == "image":
                ls = ls if ls is not None else line_by_asset.get(str(b.get("asset_id")))
                le = le if le is not None else ls
            out["line_start"] = ls
            out["line_end"] = le
        return out

    def body_min_line(b: dict):
        vals = [
            y.get("line_start")
            for y in b["stem_blocks"]
            if isinstance(y, dict) and y.get("line_start") is not None
        ]
        if not vals:
            vals = [
                line_by_asset.get(str(y.get("asset_id")))
                for y in b["stem_blocks"]
                if isinstance(y, dict) and y.get("kind") == "image"
            ]
            vals = [v for v in vals if v is not None]
        return min(vals) if vals else None

    return {
        "bodies": [
            {
                "local_id": b["local_id"],
                "question_type": b["question_type"],
                "printed_number": b["printed_number"],
                "stem_blocks": [with_lines(x) for x in b["stem_blocks"]],
                "options": [
                    {
                        "label": o["label"],
                        "blocks": [with_lines(x) for x in o["blocks"]],
                    }
                    for o in b["options"]
                ],
                "parent_question_ref": b["parent_question_ref"],
                "sub_question_ids": b["sub_question_ids"],
                **(
                    {"material_ids": list(b.get("material_ids") or []),
                     "line_start": body_min_line(b)}
                    if with_order_meta else {}
                ),
            }
            for b in data["bodies"]
        ],
        "materials": [
            {
                "material_id": m["material_id"],
                "blocks": [with_lines(x) for x in m["blocks"]],
                **(
                    {"line_start": m.get("line_start"), "line_end": m.get("line_end")}
                    if with_order_meta else {}
                ),
            }
            for m in data["materials"]
        ],
        "assets": [
            {
                "asset_id": a["asset_id"],
                "storage_path": a["storage_path"],
                "mime_type": a["mime_type"],
            }
            for a in data["assets"]
            if a["asset_id"] in referenced
        ],
    }


def _answers_public(answers) -> list[dict]:
    out = []
    for a in answers:
        d = a.model_dump(mode="json")
        out.append(
            {
                "answer_type": d["answer_type"],
                "answer_value": d["answer_value"],
                "answer_display": d["answer_display"],
                "grading_rule": d["grading_rule"],
                "completeness": d["completeness"],
                "answer_conflict": d.get("answer_conflict"),
                "statements": [
                    {
                        "statement_id": s.get("statement_id"),
                        "value_text": s.get("value_text"),
                        "sub_label": s.get("sub_label"),
                        "slot_index": s.get("slot_index"),
                        "source_region": s.get("source_region"),
                        "note": s.get("note"),
                    }
                    for s in (d.get("statements") or [])
                ],
            }
        )
    return out


def _status_value(v) -> str:
    return v.value if hasattr(v, "value") else str(v)


def build_student_detail(aggregate, submitted: bool, include_teaching_content: bool = True) -> dict | None:
    """已发布 revision 的学生视图；未发布返回 None。

    Answers and explanations are teaching content, not a student security
    boundary. They are returned for every published revision; consumers such as
    DeepTutor decide *when* to reveal them. ``include_teaching_content`` is kept
    as a compatibility switch for older callers and tests.
    """
    rev = aggregate.published_revision()
    if rev is None:
        return None
    inst = _primary_instance(aggregate)
    answer_status = _status_value(getattr(rev, "answer_status", "available"))
    explanation_status = _status_value(
        getattr(rev, "explanation_status", "available")
    )
    qtype_value = rev.question_type.value if hasattr(rev.question_type, "value") else rev.question_type
    auto_gradable = answer_status == "available" and qtype_value != "essay"
    detail = {
        "question_id": str(aggregate.identity.question_id),
        "revision_id": str(rev.revision_id),
        "revision_number": rev.revision_number,
        "source_document_id": inst.source_document_id if inst else None,
        "subject": _subject_from_document(inst.source_document_id if inst else None),
        "question_type": qtype_value,
        # C-AF2-1（Owner 授权 2026 AF3）：下发行序元数据（block line_start/line_end、
        # body material_ids、material 行区）——可选字段，学生可见内容零变化；
        # DT 渲染器据以按源行序合并 materials/bodies（修复 Q19/语文材料顺序错位）。
        "content": _content_public(rev.content, with_order_meta=True),
        "answer_visible": answer_status == "available",
        "explanation_visible": explanation_status == "available",
        "teaching_content": True,
        # Owner rule 2026-12-08: body validity is independent of answer /
        # explanation availability.  Students must see the pending state and
        # no answer may be used for auto-grading when it is missing.
        "answer_status": answer_status,
        "explanation_status": explanation_status,
        "answer_pending": answer_status == "pending",
        "explanation_pending": explanation_status == "pending",
        "auto_gradable": auto_gradable,
    }
    if detail["answer_visible"]:
        detail["answers"] = _answers_public(rev.answers)
    else:
        detail["answers"] = []
        if answer_status == "pending":
            detail["answers_note"] = "answer pending: no reliable answer available yet"
        elif answer_status == "not_applicable":
            detail["answers_note"] = "answer not applicable for this question type"
        else:
            detail["answers_note"] = "answers hidden by visibility policy"
    if detail["explanation_visible"]:
        detail["explanation_blocks"] = [
            _block_public(b) for b in rev.explanation_blocks
        ]
    else:
        detail["explanation_blocks"] = []
        if explanation_status == "pending":
            detail["explanation_note"] = "explanation pending: no teacher explanation available yet"
        else:
            detail["explanation_note"] = "explanation hidden by visibility policy"
    return detail


_SUBJECTS = ("化学", "历史", "地理", "政治", "数学", "物理", "生物", "英语", "语文")
#: Source documents whose exam id carries a textbook volume instead of a
#: subject (学探诊 math volumes).  Display mapping only; QCore candidates
#: keep their stored source facts.
_BOOK_SUBJECT = {"必修第2册": "数学", "选择性必修第3册": "数学"}


def _subject_from_document(source_document_id: str | None) -> str | None:
    text = str(source_document_id or "")
    for token, subject in _BOOK_SUBJECT.items():
        if token in text:
            return subject
    for subject in _SUBJECTS:
        if subject in text:
            return subject
    return None


def _primary_instance(agg):
    """Deterministic primary occurrence; never depend on DB/JSON array order."""
    if not agg.instances:
        return None
    return sorted(
        agg.instances,
        key=lambda i: (
            str(i.source_document_id),
            str(i.paper_segment_id or ""),
            int(i.ordinal or 1),
            str(i.printed_number or ""),
            str(i.instance_id),
        ),
    )[0]


def build_student_list(aggregates) -> list[dict]:
    out = []
    for agg in aggregates:
        try:
            rev = agg.published_revision()
        except ValueError:
            # A malformed row with two current-published revisions must not
            # abort the whole student list. Keep the read API available; the
            # bad question is omitted until its QCore state is corrected.
            continue
        if rev is None:
            continue
        inst = _primary_instance(agg)
        out.append(
            {
                "question_id": str(agg.identity.question_id),
                "revision_id": str(rev.revision_id),
                "source_document_id": inst.source_document_id if inst else None,
                "subject": _subject_from_document(inst.source_document_id if inst else None),
                "printed_number": inst.printed_number if inst else None,
                "section": inst.section if inst else None,
                "question_type": rev.question_type.value
                if hasattr(rev.question_type, "value")
                else rev.question_type,
                "answer_status": _status_value(
                    getattr(rev, "answer_status", "available")
                ),
                "explanation_status": _status_value(
                    getattr(rev, "explanation_status", "available")
                ),
            }
        )
    return out


def build_published_bundle(aggregate) -> dict | None:
    """已发布 Revision 的**服务端**完整包（答案 + 解析 + 资产）。

    仅由 ``/internal/published/{question_id}``（令牌保护、服务端对服务端）使用；
    浏览器学生视图仍走 :func:`build_student_detail`，visibility 语义不变。
    """
    rev = aggregate.published_revision()
    if rev is None:
        return None
    inst = _primary_instance(aggregate)
    content = rev.content
    return {
        "question_id": str(aggregate.identity.question_id),
        "revision_id": str(rev.revision_id),
        "revision_number": rev.revision_number,
        "question_type": rev.question_type.value
        if hasattr(rev.question_type, "value")
        else rev.question_type,
        "source_document_id": inst.source_document_id if inst else None,
        "printed_number": inst.printed_number if inst else None,
        "content": _content_public(content, with_order_meta=True),
        # 服务端教学/练习需要标准答案与解析（不是学生视图）：显式全量下发。
        "answers": _answers_public(rev.answers),
        "explanation_blocks": [_block_public(b) for b in rev.explanation_blocks],
        "answer_status": _status_value(getattr(rev, "answer_status", "available")),
        "explanation_status": _status_value(
            getattr(rev, "explanation_status", "available")
        ),
        "answer_visibility": rev.answer_visibility.value
        if hasattr(rev.answer_visibility, "value")
        else rev.answer_visibility,
        "explanation_visibility": rev.explanation_visibility.value
        if hasattr(rev.explanation_visibility, "value")
        else rev.explanation_visibility,
        # 含答案区资产：仅服务端消费者（DT 后端/教学脚本）可用。
        "assets": [
            {
                "asset_id": a.asset_id,
                "storage_path": a.storage_path,
                "mime_type": a.mime_type,
            }
            for a in content.assets
        ],
    }


def create_student_app(
    reader: Callable[..., list],
    one_reader: Callable[[str], object] | None = None,
    knowledge_reader: Callable[[str], list] | None = None,
    identity_reader: Callable[[str], dict | None] | None = None,
    frequency_reader: Callable[[int], list] | None = None,
    knowledge_question_finder: Callable[[str], list[str]] | None = None,
    formal_mapping_reader: Callable[..., dict] | None = None,
    summary_reader: Callable[[], dict] | None = None,
) -> FastAPI:
    """reader(limit, offset) → page of aggregates; one_reader(id) → one aggregate."""
    app = FastAPI(title="qcore-student-api", version="0.1.0")

    @app.get("/student/questions")
    def list_questions(
        limit: int = Query(default=50, ge=1, le=100),
        offset: int = Query(default=0, ge=0),
    ) -> dict:
        try:
            aggs = reader(limit, offset)
        except TypeError:
            # Backward-compatible test double that accepts no arguments.
            aggs = reader()
        items = build_student_list(aggs)
        return {"count": len(items), "limit": limit, "offset": offset, "questions": items}

    @app.get("/student/questions/{question_id}")
    def get_question(
        question_id: str,
        submission_token: str | None = Header(
            default=None, alias="X-QCore-Submission-Token"
        ),
        teaching_content: str | None = Header(
            default=None, alias="X-QCore-Teaching-Content"
        ),
    ) -> dict:
        include_teaching = (teaching_content or "").strip().lower() == "true"
        if one_reader is not None:
            try:
                agg = one_reader(question_id)
            except Exception:  # noqa: BLE001 — not-found/invalid id become 404
                agg = None
            aggs = [agg] if agg is not None else []
        else:
            aggs = reader()
        for agg in aggs:
            if str(agg.identity.question_id) == question_id:
                published = agg.published_revision()
                submitted = bool(
                    published is not None
                    and submission_token_valid(
                        submission_token,
                        question_id,
                        str(published.revision_id),
                    )
                )
                detail = build_student_detail(
                    agg, submitted, include_teaching_content=include_teaching
                )
                if detail is None:
                    # 未发布：不得泄漏存在性之外的任何内容
                    raise HTTPException(
                        status_code=404,
                        detail="question not available",
                    )
                if knowledge_reader is not None:
                    detail["knowledge_mappings"] = knowledge_reader(question_id)
                if formal_mapping_reader is not None:
                    try:
                        formal = formal_mapping_reader(
                            question_id,
                            revision_id=str(published.revision_id),
                            include_candidates=False,
                        )
                    except Exception:  # noqa: BLE001
                        formal = None
                    if formal and formal.get("available"):
                        from strict_adapter.knowledge_mapping_store import KnowledgeMappingStore
                        projection = KnowledgeMappingStore.student_projection(formal)
                        detail["knowledge_mappings"] = projection.get("nodes") or []
                        detail["knowledge_mapping_version"] = projection.get("mapping_version")
                        detail["knowledge_mapping_status"] = projection.get("status")
                return detail
        raise HTTPException(status_code=404, detail="question not available")

    @app.get("/student/questions/{question_id}/knowledge-mappings")
    def get_formal_knowledge_mappings(
        question_id: str,
        revision_id: str | None = None,
        mapping_version: str | None = None,
    ) -> dict:
        """QCore-owned formal mapping read path (pilot implementation).

        Returns accepted results only for the current published revision.
        Candidate/review results are not exposed through this learner route.
        """
        if formal_mapping_reader is None:
            raise HTTPException(status_code=503, detail="formal mapping reader is not configured")
        if one_reader is None:
            raise HTTPException(status_code=503, detail="publication reader is not configured")
        try:
            aggregate = one_reader(question_id)
        except Exception:  # noqa: BLE001
            aggregate = None
        if aggregate is None:
            raise HTTPException(status_code=404, detail="question not available")
        published = aggregate.published_revision() if hasattr(aggregate, "published_revision") else None
        if published is None:
            raise HTTPException(status_code=404, detail="question not published")
        published_revision_id = str(published.revision_id)
        if revision_id and str(revision_id) != published_revision_id:
            raise HTTPException(status_code=404, detail="revision is not the current published revision")
        revision_id = published_revision_id
        result = formal_mapping_reader(
            question_id,
            revision_id=revision_id,
            include_candidates=False,
            mapping_version=mapping_version,
        )
        if not result.get("available"):
            raise HTTPException(status_code=404, detail="formal knowledge mapping not available")
        from strict_adapter.knowledge_mapping_store import KnowledgeMappingStore
        return KnowledgeMappingStore.student_projection(result)

    @app.get("/student/knowledge/{node_id}/questions")
    def questions_by_knowledge_node(
        node_id: str,
        limit: int = Query(default=20, ge=1, le=100),
        offset: int = Query(default=0, ge=0),
    ) -> dict:
        if knowledge_question_finder is None:
            raise HTTPException(
                status_code=503,
                detail="knowledge question finder is not configured",
            )
        qids = knowledge_question_finder(node_id)
        aggregates = []
        for qid in qids:
            aggregate = one_reader(qid) if one_reader is not None else None
            if aggregate is not None:
                aggregates.append(aggregate)
        all_items = build_student_list(aggregates)
        page_items = all_items[offset:offset + limit]
        return {
            "node_id": node_id,
            "count": len(page_items),
            "total": len(all_items),
            "questions": page_items,
        }

    @app.get("/student/identity/high-frequency")
    def high_frequency(limit: int = Query(default=20, ge=1, le=100)) -> dict:
        if frequency_reader is None:
            raise HTTPException(status_code=503, detail="frequency query disabled")
        return {"count": limit, "questions": frequency_reader(limit)}

    @app.get("/student/questions/{question_id}/identity")
    def get_question_identity(question_id: str) -> dict:
        if identity_reader is None:
            raise HTTPException(status_code=503, detail="identity query disabled")
        try:
            view = identity_reader(question_id)
        except Exception:  # noqa: BLE001
            view = None
        if view is None:
            raise HTTPException(status_code=404, detail="identity not found")
        return view

    @app.get("/internal/published/{question_id}")
    def get_published_bundle(
        question_id: str,
        x_qcore_internal_token: str | None = Header(default=None),
    ) -> dict:
        """服务端到服务端的已发布题包（答案/解析/资产）。

        环境变量 ``QCORE_INTERNAL_TOKEN`` 未配置 → 503（fail-closed，通道关闭）；
        配置后必须携带 ``X-QCore-Internal-Token`` 且一致 → 否则 401。
        只服务当前已发布 Revision；未发布/不存在一律 404。
        """
        expected = os.environ.get("QCORE_INTERNAL_TOKEN", "").strip()
        if not expected:
            raise HTTPException(
                status_code=503, detail="internal channel disabled"
            )
        if not x_qcore_internal_token or not secrets.compare_digest(
            x_qcore_internal_token, expected
        ):
            raise HTTPException(status_code=401, detail="invalid internal token")
        aggs = reader()
        for agg in aggs:
            if str(agg.identity.question_id) == question_id:
                bundle = build_published_bundle(agg)
                if bundle is None:
                    raise HTTPException(
                        status_code=404, detail="question not published"
                    )
                return bundle
        raise HTTPException(status_code=404, detail="question not published")

    @app.get("/student/summary")
    def student_summary():
        """QCore-owned read-only aggregate of currently published questions.

        Reads the validated Source Document projection plus a cheap QCore state-history
        watermark check; never scans runs/source.md or Question rows per request.
        """
        if summary_reader is None:
            return JSONResponse(
                status_code=503,
                content={"detail": "projection unavailable", "code": "projection_unavailable"},
                headers={"Cache-Control": "no-store"},
            )
        try:
            return JSONResponse(
                content=summary_reader(),
                headers={"Cache-Control": "no-store"},
            )
        except SummaryProjectionError as exc:
            status = 503
            return JSONResponse(
                status_code=status,
                content={"detail": exc.detail, "code": exc.code},
                headers={"Cache-Control": "no-store"},
            )
        except Exception:
            return JSONResponse(
                status_code=500,
                content={"detail": "summary unavailable"},
                headers={"Cache-Control": "no-store"},
            )

    return app
