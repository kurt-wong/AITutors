"""Unit tests: contract ⇄ payload serialization (no database)."""

from __future__ import annotations

import json
from uuid import UUID

import pytest

from question_core.contracts.v1 import (
    MathBlock,
    TextBlock,
    canonical_content_hash,
    canonical_content_hash_pre_source_label,
    compute_schema_hash,
    build_json_schema,
)
from question_core.contracts.v1.question import Revision
from question_core.persistence.exceptions import ContractViolationError
from question_core.persistence.serialize import (
    dump_contract,
    restore_aggregate,
    restore_candidate,
    restore_instance,
    restore_revision,
)

from .synthetic import (
    make_all_answers,
    make_preprocessing_candidate,
    make_published_revision,
    make_rich_aggregate,
    make_rich_revision,
    make_single_answer_revision,
    make_student_upload_candidate,
    make_instance,
    make_identity,
)

QID = UUID("00000000-0000-4000-8000-000000000055")


def _json_roundtrip(payload: dict) -> dict:
    """Simulate JSONB storage: dumps to a JSON string and parses back."""
    return json.loads(json.dumps(payload, ensure_ascii=False))


class TestRevisionSerialization:
    def test_rich_revision_round_trip(self):
        rev = make_rich_revision(QID)
        restored = restore_revision(_json_roundtrip(dump_contract(rev)))
        assert restored == rev
        assert restored.content_hash == rev.content_hash
        # content hash binding re-verified by the contract validator:
        assert (
            canonical_content_hash(
                restored.content,
                *restored.answers,
                *restored.explanation_blocks,
            )
            == restored.content_hash
        )

    def test_explanation_blocks_rehydrated(self):
        rev = make_rich_revision(QID)
        restored = restore_revision(_json_roundtrip(dump_contract(rev)))
        for block in restored.explanation_blocks:
            assert not isinstance(block, dict), (
                "explanation_blocks items must be rebuilt as contract models"
            )
        assert isinstance(restored.explanation_blocks[0], TextBlock)
        assert isinstance(restored.explanation_blocks[1], MathBlock)

    def test_unknown_explanation_block_rejected(self):
        rev = make_rich_revision(QID)
        payload = _json_roundtrip(dump_contract(rev))
        payload["explanation_blocks"] = [{"no_discriminator": True}]
        with pytest.raises(ContractViolationError):
            restore_revision(payload)

    def test_all_typed_answers_round_trip(self):
        rev = make_single_answer_revision(QID, answer=make_all_answers())
        restored = restore_revision(_json_roundtrip(dump_contract(rev)))
        assert restored == rev
        assert [
            a.answer_type for a in restored.answers
        ] == [a.answer_type for a in rev.answers]

    @pytest.mark.parametrize(
        "kind",
        [
            "single_choice",
            "multi_choice",
            "fill_blank",
            "numeric",
            "expression",
            "chemical",
            "multi_step",
            "composite",
            "composite_sub",
        ],
    )
    def test_each_answer_kind_survives(self, kind):
        rev = make_single_answer_revision(QID)
        answers = tuple(
            a for a in make_all_answers() if a.answer_type == kind
        )
        rev2 = make_single_answer_revision(QID, answer=answers)
        restored = restore_revision(_json_roundtrip(dump_contract(rev2)))
        assert restored == rev2
        assert restored.answers[0].answer_type == kind

    def test_published_revision_state_round_trip(self):
        rev = make_published_revision(QID)
        restored = restore_revision(_json_roundtrip(dump_contract(rev)))
        assert restored == rev
        assert restored.state is not None
        assert restored.state.approval is not None
        assert restored.state.publication_record is not None

    def test_corrupt_payload_raises_contract_violation(self):
        rev = make_single_answer_revision(QID)
        payload = _json_roundtrip(dump_contract(rev))
        payload["revision_number"] = 0  # violates ge=1
        with pytest.raises(ContractViolationError):
            restore_revision(payload)


class TestCandidateSerialization:
    def test_preprocessing_candidate_round_trip(self):
        cand = make_preprocessing_candidate()
        restored = restore_candidate(_json_roundtrip(dump_contract(cand)))
        assert restored == cand
        assert restored.source_type == "preprocessing"

    def test_student_upload_candidate_round_trip(self):
        cand = make_student_upload_candidate()
        restored = restore_candidate(_json_roundtrip(dump_contract(cand)))
        assert restored == cand
        assert restored.source_type == "student_upload"

    def test_branch_differences_survive(self):
        pre = restore_candidate(
            _json_roundtrip(dump_contract(make_preprocessing_candidate()))
        )
        stu = restore_candidate(
            _json_roundtrip(dump_contract(make_student_upload_candidate()))
        )
        assert pre.source.owner_scope.value == "public_bank"
        assert stu.source.owner_scope.value == "student"
        assert stu.source.uploaded_by == "student-42"


class TestAggregateSerialization:
    def test_rich_aggregate_round_trip(self):
        from question_core.persistence.serialize import (
            restore_identity,
            restore_state_snapshot,
        )

        agg = make_rich_aggregate()
        parts = _json_roundtrip(
            {
                "identity": dump_contract(agg.identity),
                "revisions": [dump_contract(r) for r in agg.revisions],
                "instances": [dump_contract(i) for i in agg.instances],
                "state_history": [
                    dump_contract(s) for s in agg.state_history
                ],
            }
        )
        restored = restore_aggregate(
            identity=restore_identity(parts["identity"]),
            revisions=tuple(restore_revision(r) for r in parts["revisions"]),
            instances=tuple(restore_instance(i) for i in parts["instances"]),
            state_history=tuple(
                restore_state_snapshot(s) for s in parts["state_history"]
            ),
        )
        assert restored == agg
        # evidence / composite / asset info intact
        rich = restored.revisions[0]
        assert len(rich.evidence.records) == 2
        assert len(rich.evidence.conflicts) == 1
        assert rich.evidence.conflicts[0].is_critical is True
        assert any(b.local_id == "q1a" for b in rich.content.bodies)
        assert rich.content.materials[0].material_id == "mat-1"
        assert rich.content.assets[0].asset_id == "fig-1"
        # merged-cell table survives inside the material blocks
        table = rich.content.materials[0].blocks[1]
        assert table.n_rows == 2 and table.n_cols == 2
        assert table.cells[0].rowspan == 2


class TestPreSourceLabelCompatibility:
    """S02 R1 added OptionItem.source_label; pre-R1 rows were hashed without it.

    Reading those rows must keep working without weakening the binding: the
    legacy hash is only accepted when it verifies against the stripped
    serialization, and normal construction stays strict.
    """

    @staticmethod
    def _strip(obj):
        if isinstance(obj, list):
            return [TestPreSourceLabelCompatibility._strip(x) for x in obj]
        if isinstance(obj, dict):
            return {
                k: TestPreSourceLabelCompatibility._strip(v)
                for k, v in obj.items()
                if k != "source_label"
            }
        return obj

    def _legacy_payload(self):
        rev = make_rich_revision(QID)
        legacy_hash = canonical_content_hash_pre_source_label(
            rev.content, *rev.answers, *rev.explanation_blocks
        )
        payload = self._strip(_json_roundtrip(dump_contract(rev)))
        payload["content_hash"] = legacy_hash
        body_idx = next(
            i for i, b in enumerate(payload["content"]["bodies"]) if b.get("options")
        )
        return rev, payload, legacy_hash, body_idx

    def test_legacy_payload_restores_with_stripped_binding(self):
        rev, payload, legacy_hash, body_idx = self._legacy_payload()
        assert legacy_hash != canonical_content_hash(
            rev.content, *rev.answers, *rev.explanation_blocks
        ), "the fixture must exercise the pre-R1 serialization"
        restored = restore_revision(payload)
        assert restored.content_hash == legacy_hash
        # every substantive field survives; only the additive key is absent
        assert restored.content.bodies[body_idx].options[0].label == (
            rev.content.bodies[body_idx].options[0].label
        )
        assert restored.content.bodies[body_idx].options[0].source_label is None

    def test_legacy_payload_rejected_without_explicit_context(self):
        _, payload, _, _ = self._legacy_payload()
        from pydantic import ValidationError

        from question_core.persistence.serialize import _hydrate_explanation_block

        direct = dict(payload)
        direct["explanation_blocks"] = [
            _hydrate_explanation_block(b)
            for b in direct.get("explanation_blocks") or []
        ]
        with pytest.raises(ValidationError):
            Revision.model_validate(direct)

    def test_legacy_binding_does_not_hide_content_tampering(self):
        _, payload, _, body_idx = self._legacy_payload()
        # change an option text but keep the legacy hash
        payload["content"]["bodies"][body_idx]["options"][0]["blocks"][0][
            "text"
        ] = "被篡改的选项"
        with pytest.raises(ContractViolationError):
            restore_revision(payload)

    def test_current_hash_round_trip_unchanged(self):
        rev = make_rich_revision(QID)
        restored = restore_revision(_json_roundtrip(dump_contract(rev)))
        assert restored.content_hash == canonical_content_hash(
            rev.content, *rev.answers, *rev.explanation_blocks
        )


class TestSchemaBaselineUntouched:
    def test_schema_hash_unchanged(self):
        # 基线变更（QCORE-ANSWER-FIDELITY-03 Phase 3，Owner 授权的答案保真
        # 契约加性变更）：AnswerStatement/SlotBinding/AnswerAssetRef/AssetSlot
        # 四模型 + AnswerBase 五字段 + G-07/G-08/G-12 校验规则更新 → schema
        # 形状变化，经审查后重生成基线。旧冻结值依次为：
        #   0cba7f5a…（2026-11-07 起，R5 前）
        #   a09c051f…（R5 后、Phase 3 前，contract 1.0.0）
        #   b688da07…（Phase 3 后）
        # 2026-11-23 QCORE-D9-C1-C2-01：QuestionInstance 增加可选
        # paper_segment_id（D9 C2 身份隔离必需；加性、可空、无 DDL），
        # schema 形状变化，经 Owner 任务指令授权后重生成基线。
        # 2026-11-23 QCORE-S02-R1 Stage 3：OptionItem 增加可选
        # source_label（完形 `N. A.` 题号保真，Owner A2；加性、可空、无 DDL）。
        # 2026-12-08 NINE-SUBJECT-HISTORICAL-VALIDATION：CandidateCore /
        # Revision 增加可选 answer_status / explanation_status（Owner 强制
        # 产品契约：缺答案/缺详解不阻断题目本体入库与发布；加性、可空、无
        # DDL），schema 形状变化，经任务书授权后重生成基线。
        expected = (
            "7aca3646f811f278bec133cbcf0dc21a569462714892ba5ba933697f61e69306"
        )
        assert compute_schema_hash(build_json_schema()) == expected
