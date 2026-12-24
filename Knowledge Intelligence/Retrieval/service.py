"""Unified retrieval API for AITutors P4.

Runs on the derived SQLite FTS index.  It has no write path to QCore, Teaching
Materials or KFC; a hit carries its source identity and status so the caller can
decide whether it may enter generation.
"""
from __future__ import annotations

import json
import re
import sqlite3
from typing import Any

from .contracts import Intent, RetrievalHit, RetrievalRequest, RetrievalResponse
from .indexer import DB_PATH, connect

STOP_TERMS = frozenset({
    "什么", "怎么", "如何", "为什么", "哪些", "一下", "请", "知识", "内容",
    "高中", "初中", "化学", "物理", "数学", "生物", "语文", "英语", "历史",
    "地理", "政治", "中化", "学中", "中如", "何应",
})


INTENT_RULES: list[tuple[Intent, tuple[str, ...]]] = [
    ("source_lookup", ("来源", "哪本书", "哪一页", "出处", "引用")),
    ("answer_explanation", ("答案", "解析", "怎么做", "解题", "为什么")),
    ("example_learning", ("例题", "例子", "示例", "讲解例题")),
    ("summary", ("总结", "归纳", "知识结构", "章节", "梳理")),
    ("question_search", ("题目", "练习题", "找几道", "找题", "真题")),
    ("comprehensive", ("综合", "应用", "高考", "跨", "联系")),
]

ROUTE: dict[Intent, tuple[str, ...]] = {
    "knowledge_explanation": ("knowledge_node", "teaching_material"),
    "example_learning": ("teaching_material", "qcore_question"),
    "question_search": ("qcore_question",),
    "answer_explanation": ("qcore_question",),
    "summary": ("knowledge_node", "teaching_material"),
    "comprehensive": ("knowledge_node", "teaching_material", "qcore_question"),
    "source_lookup": ("teaching_material", "knowledge_node", "qcore_question"),
}


def classify_intent(query: str) -> Intent:
    for intent, words in INTENT_RULES:
        if any(w in query for w in words):
            return intent
    return "knowledge_explanation"


def _terms2(query: str) -> list[str]:
    """Two-character shingles used as a relevance gate.

    Trigram FTS OR-matching is high-recall but can return documents that share
    only a generic fragment (e.g. ``体的``), which makes negative questions look
    like they have evidence.  Coverage of the query's 2-gram shingles is a cheap
    deterministic check that the document actually discusses the query.
    """
    runs = re.findall(r"[\u4e00-\u9fffA-Za-z0-9]{2,}", query)
    out: list[str] = []
    for run in runs:
        for i in range(len(run) - 1):
            t = run[i:i + 2]
            if t in STOP_TERMS or t in out:
                continue
            out.append(t)
    return out


def _coverage(query: str, text: str) -> tuple[float, int, int]:
    terms = _terms2(query)
    if not terms:
        return 0.0, 0, 0
    present = sum(1 for t in terms if t in text)
    return present / len(terms), present, len(terms)


def _passes_coverage(query: str, text: str) -> bool:
    ratio, present, total = _coverage(query, text)
    if total == 0:
        return True
    if total >= 5:
        return ratio >= 0.5 or present >= 3
    if total >= 2:
        return present >= 2 or ratio >= 0.5
    return present >= 1


def _fts_query(query: str) -> str | None:
    runs = re.findall(r"[\u4e00-\u9fffA-Za-z0-9]{2,}", query)
    grams: list[str] = []
    for run in runs:
        if len(run) <= 3:
            grams.append(run)
        else:
            grams.extend(run[i : i + 3] for i in range(0, len(run) - 2))
    # dedupe, preserve order; quote each phrase for FTS5
    out: list[str] = []
    for g in grams:
        if g not in STOP_TERMS and g not in out:
            out.append(g)
    return " OR ".join(f'"{g}"' for g in out) if out else None


def _like_terms(query: str) -> list[str]:
    """Chinese-safe fallback terms: FTS5 trigram cannot match 1-2 chars.

    Keep two-character chunks so a query such as ``数列通项`` can match a
    source that contains ``数列`` and ``通项`` separately.
    """
    runs = re.findall(r"[\u4e00-\u9fffA-Za-z0-9]{2,}", query)
    terms: list[str] = []
    for run in runs:
        # Any 2-char shingle can be a useful Chinese fallback; do not require
        # the entire user phrase to occur contiguously in a source.
        terms.extend(run[i : i + 2] for i in range(0, len(run) - 1))
    out: list[str] = []
    for t in terms:
        if t not in STOP_TERMS and t not in out:
            out.append(t)
    return out[:16]


def _hit(row: sqlite3.Row, score: float) -> RetrievalHit:
    return RetrievalHit(
        content=row["text"],
        source_type=row["source_type"],
        source_id=row["source_id"],
        source_revision=row["source_revision"],
        content_type=row["content_type"],
        subject=row["subject"],
        chapter=row["chapter"],
        evidence_refs=json.loads(row["evidence_refs"] or "[]"),
        relevance_score=round(score, 6),
        trust_level=row["trust_level"],
        eligible_for_generation=bool(row["eligible"]),
        exclusion_reason=None if row["eligible"] else f"source status: {row['source_status']}",
        metadata=json.loads(row["metadata"] or "{}"),
    )


def _filter_sql(req: RetrievalRequest, alias: str = "d") -> tuple[str, list[Any]]:
    clauses: list[str] = []
    args: list[Any] = []
    if req.subject:
        clauses.append(f"{alias}.subject = ?")
        args.append(req.subject)
    if req.source_types:
        marks = ",".join("?" for _ in req.source_types)
        clauses.append(f"{alias}.source_type in ({marks})")
        args.extend(req.source_types)
    if not req.allow_auxiliary:
        clauses.append(f"{alias}.eligible = 1")
    return (" AND ".join(clauses), args)


def _expand_related(conn: sqlite3.Connection, hits: list[RetrievalHit],
                    limit_per_hit: int = 2) -> list[RetrievalHit]:
    """Append accepted cross-page answer/explanation units to their question.

    Raw pages stay separate; the answer hit carries its own page and a
    ``related_via`` marker so the Evidence Assembler can show both pages.
    """
    out: list[RetrievalHit] = []
    seen: set[str] = set()
    for h in hits:
        out.append(h)
        seen.add(h.source_id)
        for rel in (h.metadata.get("related_units") or [])[:limit_per_hit]:
            uid = rel.get("unit_id")
            if not uid or uid in seen:
                continue
            row = conn.execute(
                "select * from documents where doc_id=?", (f"teaching_material:{uid}",)
            ).fetchone()
            if row is None:
                continue
            rh = _hit(row, max(0.0, h.relevance_score * 0.97))
            rh.metadata["related_via"] = {
                "unit_id": h.source_id,
                "relation_type": rel.get("relation_type"),
                "question_number": rel.get("question_number"),
                "question_page": rel.get("question_page"),
                "answer_page": rel.get("answer_page"),
            }
            out.append(rh)
            seen.add(uid)
    return out


def retrieve(req: RetrievalRequest) -> RetrievalResponse:
    if not req.query.strip():
        return RetrievalResponse(req.query, req.intent or "knowledge_explanation", [], {"error": "empty query"})
    intent = req.intent or classify_intent(req.query)
    source_types = req.source_types
    if source_types is None:
        # The routed set is a ranking preference, not a security boundary:
        # all source types are allowed, status gates still apply.
        source_types = ROUTE[intent]
    routed = RetrievalRequest(
        query=req.query,
        subject=req.subject,
        intent=intent,
        source_types=source_types,
        top_k=req.top_k,
        allow_auxiliary=req.allow_auxiliary,
    )
    conn = connect()
    try:
        where, args = _filter_sql(routed)
        rows: list[sqlite3.Row] = []
        rank_by_id: dict[str, float] = {}
        fts = _fts_query(req.query)
        if fts:
            sql = (
                "select d.*, bm25(docs_fts) as rank from docs_fts "
                "join documents d on d.rowid = docs_fts.rowid "
                f"where docs_fts match ?" + (f" and {where}" if where else "") +
                " order by rank limit ?"
            )
            try:
                rows = conn.execute(sql, (fts, *args, max(req.top_k * 8, 24))).fetchall()
                rank_by_id = {r["doc_id"]: abs(float(r["rank"] or 0)) for r in rows}
            except sqlite3.OperationalError:
                rows = []
        if not rows:
            terms = _like_terms(req.query)
            if terms:
                like_clauses = ["(d.text like ? or d.source_id like ?)" for _ in terms]
                sql = (
                    "select d.* from documents d where ("
                    + " or ".join(like_clauses)
                    + ")"
                    + (f" and {where}" if where else "")
                    + " limit ?"
                )
                like_args: list[Any] = []
                for t in terms:
                    like_args.extend([f"%{t}%", f"%{t}%"])
                rows = conn.execute(sql, (*like_args, *args, max(req.top_k * 8, 24))).fetchall()
        def _score_rows(relaxed: bool = False) -> list[RetrievalHit]:
            out: list[RetrievalHit] = []
            for r in rows:
                text = r["text"] or ""
                coverage, present, total = _coverage(req.query, text)
                if relaxed:
                    # Recovery pass for real content that the strict gate drops
                    # (common for long Chinese questions).  Subject/eligible
                    # clauses are already applied in SQL.
                    if total and coverage < 0.3 and present < 2:
                        continue
                elif not _passes_coverage(req.query, text):
                    continue
                rank = rank_by_id.get(r["doc_id"])
                if rank is None:
                    terms = _like_terms(req.query)
                    overlap = sum(1 for t in terms if t in text)
                    lexical = overlap / max(1, len(terms))
                else:
                    lexical = 1.0 / (1.0 + rank)
                score = 0.65 * coverage + 0.35 * lexical
                # A page that actually carries an example/solution should win when
                # the student asks for an example, instead of a later exercise page.
                ctype = r["content_type"] or ""
                if intent == "example_learning" and ctype == "example":
                    score += 0.08
                elif intent in ("knowledge_explanation", "summary") and ctype == "explanation":
                    score += 0.03
                # Exact source title/name is a stronger signal than a generic
                # trigram overlap (especially when KFC has many sibling nodes).
                meta = json.loads(r["metadata"] or "{}")
                name = str(meta.get("canonical_name") or meta.get("title") or "")
                if name and req.query.strip() and req.query.strip() in name:
                    score += 0.25
                elif name:
                    title_cov, _, _ = _coverage(req.query, name)
                    score += 0.15 * title_cov
                out.append(_hit(r, score))
            return out

        hits = _score_rows()
        if not hits and rows:
            hits = _score_rows(relaxed=True)
        # deterministic source alternation: relevance first, then source identity
        hits.sort(key=lambda h: (-h.relevance_score, h.source_type, h.source_id))
        # route preference gets a small boost, never bypasses status filters
        pref = {s: i for i, s in enumerate(source_types)}
        hits.sort(key=lambda h: (-round(h.relevance_score + (0.02 / (1 + pref.get(h.source_type, 9))), 6), h.source_id))
        expanded = _expand_related(conn, hits)
        diagnostics = {
            "index": str(DB_PATH),
            "candidate_rows": len(rows),
            "routed_sources": list(source_types),
            "auxiliary_allowed": req.allow_auxiliary,
            "status_gate": "qcore published only; teaching quality_status=accepted only; KFC candidate only",
        }
        return RetrievalResponse(req.query, intent, expanded[: req.top_k + 2], diagnostics)
    finally:
        conn.close()


def app():  # pragma: no cover - integration entry
    from fastapi import Body, FastAPI

    application = FastAPI(title="aitutors-unified-retrieval", version="0.1.0")

    @application.get("/health")
    def health() -> dict:
        conn = connect()
        try:
            n = conn.execute("select count(*) from documents").fetchone()[0]
        finally:
            conn.close()
        return {"status": "ok", "documents": n}

    @application.post("/retrieve")
    def retrieve_endpoint(body: dict = Body(...)) -> dict:
        if not isinstance(body, dict) or not str(body.get("query") or "").strip():
            from fastapi import HTTPException

            raise HTTPException(status_code=422, detail="query is required")
        req = RetrievalRequest(
            query=str(body["query"]),
            subject=body.get("subject"),
            intent=body.get("intent"),  # type: ignore[arg-type]
            source_types=tuple(body["source_types"]) if body.get("source_types") else None,  # type: ignore[arg-type]
            top_k=max(1, min(30, int(body.get("top_k", 8)))),
            allow_auxiliary=bool(body.get("allow_auxiliary", False)),
        )
        res = retrieve(req)
        return {
            "query": res.query,
            "intent": res.intent,
            "diagnostics": res.diagnostics,
            "chunks": [h.__dict__ for h in res.hits],
        }

    return application


if __name__ == "__main__":  # pragma: no cover
    import os

    import uvicorn

    uvicorn.run(
        app(),
        host=os.environ.get("AITUTORS_RETRIEVAL_HOST", "127.0.0.1"),
        port=int(os.environ.get("AITUTORS_RETRIEVAL_PORT", "8810")),
    )
