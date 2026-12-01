"""学生 API 可见性控制测试（合成聚合，不连库）。"""

from __future__ import annotations

import sys
from pathlib import Path
from uuid import uuid4

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from question_core.contracts.v1 import (  # noqa: E402
    Completeness,
    PublicationState,
    QuestionAggregate,
    QuestionContent,
    QuestionBody,
    QuestionIdentity,
    QuestionInstance,
    Revision,
    SingleChoiceAnswer,
    StateSnapshot,
    TextBlock,
    Visibility,
    publish_revision,
    approve_revision,
)
from strict_adapter.student_api import (  # noqa: E402
    build_student_detail,
    build_student_list,
    create_student_app,
    field_visible,
)


def _aggregate(answer_vis: str, published: bool):
    qid, rid = uuid4(), uuid4()
    content = QuestionContent(
        bodies=(
            QuestionBody(
                local_id="q",
                question_type="single_choice",
                stem_blocks=(TextBlock(text="题干内容"),),
            ),
        )
    )
    ans = SingleChoiceAnswer(
        answer_value="A",
        answer_display="A",
        completeness="full",
        evidence_kind="answer_lines",
        visibility=answer_vis,
    )
    from question_core.contracts.v1 import canonical_content_hash

    expl = (TextBlock(text="解析内容"),)
    ch = canonical_content_hash(content, ans, *expl)
    snap = StateSnapshot(
        revision_id=rid,
        content_hash=ch,
        completeness=Completeness.COMPLETE,
        review="pending_review",
        publication="unpublished",
    )
    if published:
        snap = approve_revision(snap, approved_by="t", content_hash=ch)
        snap = publish_revision(snap, acted_by="t", content_hash=ch)
    rev = Revision.create(
        question_id=qid,
        revision_id=rid,
        revision_number=1,
        question_type="single_choice",
        content=content,
        answers=(ans,),
        explanation_blocks=expl,
        answer_visibility=answer_vis,
        explanation_visibility="review_only",
        state=snap,
    )
    inst = QuestionInstance(
        question_id=qid, revision_id=rid, source_document_id="paper", ordinal=1
    )
    return QuestionAggregate(
        identity=QuestionIdentity(question_id=qid),
        revisions=(rev,),
        instances=(inst,),
        state_history=(snap,),
    )


class TestFieldVisible:
    def test_matrix(self):
        assert field_visible("review_only", False) is False
        assert field_visible("review_only", True) is False
        assert field_visible("student_after_submit", False) is False
        assert field_visible("student_after_submit", True) is True
        assert field_visible("public", False) is True
        assert field_visible("public", True) is True


class TestStudentViews:
    def test_unpublished_invisible(self):
        agg = _aggregate("review_only", published=False)
        assert build_student_detail(agg, submitted=False) is None
        assert build_student_list([agg]) == []

    def test_published_review_only_returns_answers_as_teaching_content(self):
        agg = _aggregate("review_only", published=True)
        detail = build_student_detail(agg, submitted=False)
        assert detail is not None
        assert detail["content"]["bodies"][0]["stem_blocks"][0]["text"] == "题干内容"
        assert detail["answer_visible"] is True
        assert detail["answers"][0]["answer_value"] == "A"
        assert detail["explanation_blocks"] != []
        assert detail["explanation_visible"] is True

    def test_answers_are_available_before_and_after_submit(self):
        agg = _aggregate("student_after_submit", published=True)
        before = build_student_detail(agg, submitted=False)
        after = build_student_detail(agg, submitted=True)
        assert before["answer_visible"] is True
        assert before["answers"][0]["answer_value"] == "A"
        assert after["answer_visible"] is True
        assert after["answers"][0]["answer_value"] == "A"

    def test_public_answer_visible_immediately(self):
        agg = _aggregate("public", published=True)
        detail = build_student_detail(agg, submitted=False)
        assert detail["answer_visible"] is True
        assert detail["answers"][0]["answer_value"] == "A"

    def test_no_internal_fields_in_detail(self):
        agg = _aggregate("public", published=True)
        detail = build_student_detail(agg, submitted=True)
        blob = str(detail)
        for token in ("idempotency", "ingestion", "raw_value", "identity_fingerprint"):
            assert token not in blob


class TestStudentApp:
    def test_list_and_detail_routes(self):
        from fastapi.testclient import TestClient

        pub = _aggregate("review_only", published=True)
        unpub = _aggregate("review_only", published=False)
        app = create_student_app(lambda: [pub, unpub])
        client = TestClient(app)

        r = client.get("/student/questions")
        assert r.status_code == 200
        body = r.json()
        assert body["count"] == 1

        pid = body["questions"][0]["question_id"]
        r = client.get(f"/student/questions/{pid}")
        assert r.status_code == 200
        assert r.json()["answers"] != []

        uid = str(unpub.identity.question_id)
        r = client.get(f"/student/questions/{uid}")
        assert r.status_code == 404

        r = client.get(f"/student/questions/{pid}?submitted=true")
        assert r.status_code == 200
        assert r.json()["answers"] != []

    def test_client_submitted_flag_does_not_change_teaching_content(self, monkeypatch):
        import hashlib
        import hmac
        import time

        from fastapi.testclient import TestClient

        monkeypatch.setenv("QCORE_SUBMISSION_SECRET", "test-secret")
        agg = _aggregate("student_after_submit", published=True)
        client = TestClient(create_student_app(lambda: [agg]))
        qid = str(agg.identity.question_id)
        rid = str(agg.published_revision().revision_id)

        r = client.get(f"/student/questions/{qid}")
        assert r.status_code == 200
        assert r.json()["answers"] != []

        r = client.get(f"/student/questions/{qid}?submitted=true")
        assert r.status_code == 200
        assert r.json()["answers"] != []

        expires_at = int(time.time()) + 60
        payload = f"{qid}|{rid}|{expires_at}"
        signature = hmac.new(
            b"test-secret", payload.encode("utf-8"), hashlib.sha256
        ).hexdigest()
        r = client.get(
            f"/student/questions/{qid}",
            headers={"X-QCore-Submission-Token": f"v1.{expires_at}.{signature}"},
        )
        assert r.status_code == 200
        assert r.json()["answers"] != []

    def test_teaching_content_header_returns_answers(self):
        from fastapi.testclient import TestClient

        agg = _aggregate("review_only", published=True)
        client = TestClient(
            create_student_app(
                lambda: [agg],
                knowledge_reader=lambda qid: [
                    {"node_id": "kfch:test", "role": "primary", "confidence": 0.8}
                ],
            )
        )
        qid = str(agg.identity.question_id)
        r = client.get(
            f"/student/questions/{qid}",
            headers={"X-QCore-Teaching-Content": "true"},
        )
        assert r.status_code == 200
        body = r.json()
        assert body["teaching_content"] is True
        assert body["answer_visible"] is True
        assert body["answers"] != []
        assert body["explanation_blocks"] != []
        assert body["knowledge_mappings"][0]["node_id"] == "kfch:test"

    def test_list_paginates_and_passes_bounds(self):
        from fastapi.testclient import TestClient

        agg = _aggregate("review_only", published=True)
        seen: list[tuple[int, int]] = []

        def reader(limit: int, offset: int):
            seen.append((limit, offset))
            return [agg]

        client = TestClient(create_student_app(reader))
        r = client.get("/student/questions?limit=7&offset=3")
        assert r.status_code == 200
        assert seen == [(7, 3)]
        assert r.json()["limit"] == 7
        assert r.json()["offset"] == 3

    def test_detail_uses_one_reader(self):
        from fastapi.testclient import TestClient

        agg = _aggregate("review_only", published=True)
        seen: list[str] = []

        def one_reader(question_id: str):
            seen.append(question_id)
            return agg

        client = TestClient(create_student_app(lambda: [agg], one_reader))
        r = client.get(f"/student/questions/{agg.identity.question_id}")
        assert r.status_code == 200
        assert seen == [str(agg.identity.question_id)]

    def test_primary_instance_is_deterministic(self):
        from question_core.contracts.v1 import QuestionInstance

        agg = _aggregate("public", published=True)
        base = agg.instances[0]
        first = QuestionInstance(
            question_id=agg.identity.question_id,
            revision_id=base.revision_id,
            source_document_id="paper",
            printed_number="1",
            ordinal=1,
        )
        second = QuestionInstance(
            question_id=agg.identity.question_id,
            revision_id=base.revision_id,
            source_document_id="paper",
            printed_number="2",
            ordinal=2,
        )
        variants = [
            QuestionAggregate(
                identity=agg.identity,
                revisions=agg.revisions,
                instances=(first, second),
                state_history=agg.state_history,
            ),
            QuestionAggregate(
                identity=agg.identity,
                revisions=agg.revisions,
                instances=(second, first),
                state_history=agg.state_history,
            ),
        ]
        assert [build_student_list([v])[0]["printed_number"] for v in variants] == ["1", "1"]


class TestInternalPublishedBundle:
    """服务端答案通道：令牌保护、只发已发布 Revision。"""

    def test_channel_disabled_without_env(self, monkeypatch):
        from fastapi.testclient import TestClient

        monkeypatch.delenv("QCORE_INTERNAL_TOKEN", raising=False)
        agg = _aggregate("review_only", published=True)
        client = TestClient(create_student_app(lambda: [agg]))
        r = client.get(f"/internal/published/{agg.identity.question_id}")
        assert r.status_code == 503

    def test_token_required(self, monkeypatch):
        from fastapi.testclient import TestClient

        monkeypatch.setenv("QCORE_INTERNAL_TOKEN", "t" * 32)
        agg = _aggregate("review_only", published=True)
        client = TestClient(create_student_app(lambda: [agg]))
        r = client.get(f"/internal/published/{agg.identity.question_id}")
        assert r.status_code == 401
        r = client.get(
            f"/internal/published/{agg.identity.question_id}",
            headers={"X-QCore-Internal-Token": "wrong"},
        )
        assert r.status_code == 401

    def test_published_bundle_contains_answers_and_explanation(self, monkeypatch):
        from fastapi.testclient import TestClient

        monkeypatch.setenv("QCORE_INTERNAL_TOKEN", "t" * 32)
        agg = _aggregate("review_only", published=True)
        client = TestClient(create_student_app(lambda: [agg]))
        r = client.get(
            f"/internal/published/{agg.identity.question_id}",
            headers={"X-QCore-Internal-Token": "t" * 32},
        )
        assert r.status_code == 200
        body = r.json()
        assert body["question_id"] == str(agg.identity.question_id)
        assert body["revision_id"] == str(agg.published_revision().revision_id)
        assert body["answers"][0]["answer_value"] == "A"
        assert body["explanation_blocks"][0]["text"] == "解析内容"
        assert body["content"]["bodies"][0]["stem_blocks"][0]["text"] == "题干内容"

    def test_unpublished_is_404_even_with_token(self, monkeypatch):
        from fastapi.testclient import TestClient

        monkeypatch.setenv("QCORE_INTERNAL_TOKEN", "t" * 32)
        agg = _aggregate("review_only", published=False)
        client = TestClient(create_student_app(lambda: [agg]))
        r = client.get(
            f"/internal/published/{agg.identity.question_id}",
            headers={"X-QCore-Internal-Token": "t" * 32},
        )
        assert r.status_code == 404
