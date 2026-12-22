"""D9-aware persistence for one mapped unit.

Replaces the historical "lookup candidate key, else create everything":
the candidate key no longer carries processing hashes, and identity is
resolved from the source anchor, so re-processing a paper reuses the existing
Question and appends a Revision instead of minting a duplicate Question.

Decision table (D9, Owner 2026-11-23):

* no Question for the anchor            -> create Question + Revision(1)
* Question found, content hash equal     -> skipped_duplicate
* Question found, content hash differs   -> append Revision(n+1),
                                            not_ready / unpublished
* anchor ambiguous in the paper          -> AmbiguousIdentityError (fail closed)

The candidate row stays an ingestion audit record: it is inserted when its
``qk2_`` key is new and skipped when the same key has already been ingested.
Traceability of the new content's processing artifacts lives in the
revision's ``change_note`` (manifest / md / pdf hashes + run id).
"""

from __future__ import annotations

import json
from typing import Any
from uuid import UUID, uuid4

from sqlalchemy.exc import IntegrityError

from question_core.contracts.v1 import (
    Completeness,
    IdentityAnchor,
    QuestionInstance,
    Revision,
    StateSnapshot,
    canonical_question_fingerprint,
    occurrence_fingerprint,
    withdraw_publication,
)
from question_core.persistence.exceptions import (
    DuplicateQuestionError,
    NotFoundError,
)
from question_core.persistence.identity_resolve import resolve_identity

from . import ADAPTER_VERSION


def _content_equivalent_ignoring_asset_provenance(latest, new_revision) -> bool:
    """Compare revision facts while ignoring asset provenance-only fields.

    ``QuestionContent.assets[].source_id`` / ``storage_path`` / ``note``
    describe where an image was read from; they are not question content.
    Re-copying the same OCR markdown under a new filename must not mint a new
    Revision when the image bytes (``content_hash``), text, answers and
    explanation are unchanged.  Identity and the canonical content hash stay
    untouched; this is only the C1 duplicate decision.
    """
    def normalized(revision) -> str:
        content = revision.content.model_dump(mode="json")
        for asset in content.get("assets") or []:
            for key in ("source_id", "storage_path", "note"):
                asset.pop(key, None)
        payload = {
            "content": content,
            "answers": [answer.model_dump(mode="json") for answer in revision.answers],
            "explanation_blocks": [
                block.model_dump(mode="json") for block in revision.explanation_blocks
            ],
        }
        return json.dumps(payload, sort_keys=True, separators=(",", ":"), ensure_ascii=False)

    return normalized(latest) == normalized(new_revision)


def _candidate_exists(repo, key: str) -> bool:
    try:
        repo.get_candidate_by_key(key, ADAPTER_VERSION)
        return True
    except NotFoundError:
        return False


def _ingestion_note(candidate) -> str:
    ing = candidate.core.ingestion
    return json.dumps(
        {
            "manifest_hash": ing.input_hashes.manifest_hash,
            "source_md_hash": ing.input_hashes.source_md_hash,
            "source_pdf_hash": ing.input_hashes.source_pdf_hash,
            "ingestion_run_id": str(ing.ingestion_run_id),
            "adapter_version": ing.adapter_version,
        },
        sort_keys=True,
        ensure_ascii=False,
    )


def persist_mapping(repo, mapping, admission, *, paper_id: str) -> dict[str, Any]:
    """Persist one unit, reusing an existing Question when the anchor matches.

    ``mapping`` is a ``strict_adapter.mapper.UnitMapping``; ``admission`` is
    its ``AdmissionResult`` (aggregate with a fresh Question/Revision).
    Returns a per-unit record for the persistence log.
    """
    candidate = mapping.candidate
    key = candidate.core.ingestion.candidate_idempotency_key
    anchor_dict = dict(mapping.identity_anchor or {})
    record: dict[str, Any] = {
        "unit_id": mapping.unit_id,
        "identity_key": key,
        "identity_anchor": anchor_dict,
        "persist": "begun",
    }
    if not anchor_dict:
        raise ValueError(
            f"{mapping.unit_id}: mapping carries no identity_anchor — refusing "
            "to persist (D9 importer requires a source anchor)"
        )
    anchor = IdentityAnchor(
        paper_segment_id=anchor_dict["paper_segment_id"],
        section_id=anchor_dict["section_id"],
        question_numbers=tuple(anchor_dict["question_numbers"]),
        source_hash=anchor_dict["source_hash"],
    ).validate()

    aggregate = admission.aggregate
    new_revision = aggregate.revisions[0]
    provisional_instance = aggregate.instances[0]
    question_fingerprint = canonical_question_fingerprint(new_revision.content)
    record["question_fingerprint"] = question_fingerprint

    slots = repo.list_instance_slots(paper_id, anchor.paper_segment_id)
    resolved = resolve_identity(
        slots,
        paper_segment_id=anchor.paper_segment_id,
        section_id=anchor.section_id,
        question_numbers=anchor.question_numbers,
    )
    record["matched_by"] = resolved.matched_by
    record["section_drift"] = resolved.section_drift

    # ---- Stage 1: Question Identity (source-independent) -----------------
    # The source anchor remains a compatibility fallback for historical qk2
    # Questions, but it is no longer the primary identity across sources.
    question_id: UUID | None = None
    identity_source = "created"
    if question_fingerprint:
        question_id = repo.find_question_id_by_content_fingerprint(
            question_fingerprint
        )
        if question_id is not None:
            identity_source = "content_fingerprint"
        else:
            group = repo.find_identity_group_by_fingerprint(question_fingerprint)
            if group is not None:
                _, question_id = group
                identity_source = "identity_group_canonical"
    if question_id is None and resolved.question_id is not None:
        question_id = resolved.question_id
        identity_source = "legacy_source_anchor"
    if question_id is None:
        # Historical qk2 rows predate content fingerprints. Exact revision
        # content is the only safe compatibility fallback, and it is limited
        # to a different Source Document: a same-document segment boundary
        # must still fail closed (D9 C2).
        candidate_qid = repo.find_question_id_by_content_hash(
            new_revision.content_hash
        )
        if candidate_qid is not None:
            candidate_instances = repo.list_instances(candidate_qid)
            if all(
                instance.source_document_id != paper_id
                for instance in candidate_instances
            ):
                question_id = candidate_qid
                identity_source = "legacy_content_hash"
    record["question_identity"] = identity_source

    if question_id is None:
        # First logical occurrence of this Question. The savepoint makes a
        # concurrent winner recoverable: on a fingerprint conflict we roll
        # back only this insert, re-read the winning Question, and continue
        # with the occurrence path under the same outer transaction.
        created = False
        for attempt in range(2):
            try:
                with repo.session.begin_nested():
                    repo.save_candidate_with_question(candidate, aggregate)
                created = True
                break
            except (DuplicateQuestionError, IntegrityError):
                winner = (
                    repo.find_question_id_by_content_fingerprint(question_fingerprint)
                    if question_fingerprint
                    else None
                )
                if winner is not None:
                    question_id = winner
                    identity_source = "concurrent_winner"
                    record["question_identity"] = identity_source
                    break
                if attempt == 1:
                    raise
        if created:
            record.update(
                persist="committed_new",
                question_id=str(admission.question_id),
                instance_id=str(provisional_instance.instance_id),
                revision_id=str(new_revision.revision_id),
                question_identity="created",
                occurrence_identity="created",
            )
            return record

    if question_id is None:
        raise RuntimeError("Question identity resolution failed without a winner")

    question_id = question_id
    existing = repo.get_question_aggregate(question_id)
    latest = max(existing.revisions, key=lambda r: r.revision_number)
    record["question_id"] = str(question_id)

    chosen_revision = latest
    revision_created = False
    existing_match = None
    for _rev in existing.revisions:
        if (
            _rev.content_hash == new_revision.content_hash
            or _content_equivalent_ignoring_asset_provenance(_rev, new_revision)
        ):
            existing_match = _rev
            break
    if existing_match is not None:
        chosen_revision = existing_match
    else:
        revision_id = uuid4()
        new_state = new_revision.state
        complete = (
            new_state is not None
            and new_state.completeness == Completeness.COMPLETE
        )
        snapshot = StateSnapshot(
            revision_id=revision_id,
            content_hash=new_revision.content_hash,
            completeness=Completeness.COMPLETE if complete else Completeness.INCOMPLETE,
            review="pending_review" if complete else "not_ready",
            publication="unpublished",
        )
        appended = Revision.create(
            question_id=question_id,
            revision_id=revision_id,
            revision_number=latest.revision_number + 1,
            question_type=new_revision.question_type,
            content=new_revision.content,
            answers=new_revision.answers,
            explanation_blocks=new_revision.explanation_blocks,
            evidence=new_revision.evidence,
            answer_visibility=new_revision.answer_visibility,
            explanation_visibility=new_revision.explanation_visibility,
            answer_status=new_revision.answer_status,
            explanation_status=new_revision.explanation_status,
            created_by=new_revision.created_by,
            change_note=(
                "D9 re-import: same question identity, different content. "
                f"previous_revision={latest.revision_id}; "
                f"ingestion={_ingestion_note(candidate)}"
            ),
            state=snapshot,
        )

        # ---- D9 C1: the superseded revision must lose its published status --
        # Revisions are immutable (DB trigger), so the current lifecycle lives
        # in the append-only state history. Publishing state moves published ->
        # withdrawn with a PublicationRecord bound to revision + content hash;
        # the withdrawn revision is *not* rejected, it is simply no longer
        # current.
        retired_revision_id = None
        published = existing.published_revision()
        if published is not None:
            latest_snapshots = {}
            for snap in existing.state_history:
                latest_snapshots[snap.revision_id] = snap
            published_snapshot = latest_snapshots.get(
                published.revision_id, published.state
            )
            if published_snapshot is not None:
                withdrawn = withdraw_publication(
                    published_snapshot,
                    acted_by="qcore-d9-reimport",
                    content_hash=published_snapshot.content_hash,
                    note=(
                        "superseded by revision "
                        f"{appended.revision_number} ({appended.revision_id}); "
                        "content replaced by a newer revision"
                    ),
                )
                repo.append_state_snapshot(question_id, withdrawn)
                retired_revision_id = str(published.revision_id)
                record["retired_revision_id"] = retired_revision_id

        # Candidate persistence happens once, after occurrence resolution.
        repo.add_revision(appended)
        repo.append_state_snapshot(question_id, snapshot)
        chosen_revision = appended
        revision_created = True
        record["previous_revision_id"] = str(latest.revision_id)

    # ---- Stage 2: Occurrence Identity (source-dependent) -----------------
    occurrence_key = occurrence_fingerprint(
        question_id=question_id,
        source_document_id=paper_id,
        paper_segment_id=anchor.paper_segment_id,
        section=provisional_instance.section,
        question_numbers=provisional_instance.question_numbers or anchor.question_numbers,
        ordinal=provisional_instance.ordinal,
    )
    existing_instance = repo.find_instance_by_occurrence_fingerprint(
        occurrence_key
    )
    if existing_instance is None:
        existing_instance = repo.find_instance_by_slot(
            question_id, paper_id, provisional_instance.ordinal
        )
    occurrence_reused = existing_instance is not None
    occurrence_instance_id = (
        existing_instance.instance_id if existing_instance is not None else None
    )
    if not occurrence_reused and resolved.question_id == question_id:
        # Compatibility for instances created before occurrence fingerprints
        # existed; the source resolver is already scoped to this document.
        occurrence_reused = True
    if not occurrence_reused:
        candidate_instance = QuestionInstance(
            question_id=question_id,
            revision_id=chosen_revision.revision_id,
            source_document_id=paper_id,
            paper_segment_id=anchor.paper_segment_id,
            printed_number=provisional_instance.printed_number,
            question_numbers=(
                provisional_instance.question_numbers or anchor.question_numbers
            ),
            section=provisional_instance.section,
            line_start=provisional_instance.line_start,
            line_end=provisional_instance.line_end,
            ordinal=provisional_instance.ordinal,
            occurrence_fingerprint=occurrence_key,
            note=provisional_instance.note,
        )
        occurrence_instance_id = repo.ensure_instance_id(candidate_instance)
        if occurrence_instance_id is None:
            # A conflict that cannot be resolved must not be recorded as a
            # successful occurrence.
            raise RuntimeError(
                "occurrence conflict could not be resolved to an existing Instance"
            )
        occurrence_reused = occurrence_instance_id != candidate_instance.instance_id

    if not _candidate_exists(repo, key):
        repo.save_candidate(candidate)

    record.update(
        instance_id=str(occurrence_instance_id) if occurrence_instance_id else "",
        revision_id=str(chosen_revision.revision_id),
        revision_number=chosen_revision.revision_number,
        occurrence_identity="created" if not occurrence_reused else "reused",
        content_equivalent_ignoring_asset_provenance=(
            not revision_created and latest.content_hash != new_revision.content_hash
        ),
    )
    if revision_created:
        record["persist"] = "revision_added"
    elif not occurrence_reused:
        record["persist"] = "reused_question_instance_added"
    else:
        record["persist"] = "skipped_duplicate"
    return record


__all__ = ["persist_mapping"]
