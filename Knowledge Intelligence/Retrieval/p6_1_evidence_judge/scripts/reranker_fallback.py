"""Offline reranker failure fallback (experiment only; never production)."""
from __future__ import annotations


def fallback_order(rrf_ids: list[str], scores: dict[str, float],
                   failed: set[str], top_k: int | None = None) -> dict:
    """Order candidates when some reranker calls failed.

    Successful candidates are ranked by reranker score.  Failed candidates keep
    their original RRF order and are appended as degraded candidates; they are
    never assigned a 0 score that would sort them against real scores.
    If every candidate failed, the RRF order is returned unchanged.
    """
    ok = [x for x in rrf_ids if x not in failed and x in scores]
    bad = [x for x in rrf_ids if x in failed or x not in scores]
    if not ok:
        ordered = list(rrf_ids)
        mode = "ALL_FAILED_FALLBACK_RRF"
    else:
        ok.sort(key=lambda x: (-scores[x], rrf_ids.index(x)))
        ordered = ok + bad
        mode = "PARTIAL_SUCCESS" if bad else "ALL_SUCCESS"
    if top_k is not None:
        ordered = ordered[:top_k]
    return {"order": ordered, "mode": mode,
            "succeeded": len(ok), "failed": len(bad)}
