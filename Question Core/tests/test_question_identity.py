from __future__ import annotations

from question_core.contracts.v1 import (
    Asset,
    ImageBlock,
    OptionItem,
    QuestionBody,
    QuestionContent,
    QuestionType,
    TextBlock,
    canonical_question_fingerprint,
    occurrence_fingerprint,
)


def _content(text: str = "计算 c(NaOH)", option: str = "0.10") -> QuestionContent:
    return QuestionContent(
        bodies=(
            QuestionBody(
                local_id="q",
                question_type=QuestionType.NUMERIC,
                stem_blocks=(TextBlock(text=text),),
                options=(
                    OptionItem(
                        label="A",
                        blocks=(TextBlock(text=option),),
                    ),
                ),
            ),
        )
    )


def test_source_independent_question_fingerprint_is_stable():
    assert canonical_question_fingerprint(_content()) == canonical_question_fingerprint(
        _content()
    )


def test_question_fingerprint_ignores_printed_number_and_line_ranges():
    first = _content()
    second = _content()
    # Source location fields are not part of the Question identity.
    data = second.model_dump(mode="json")
    data["bodies"][0]["printed_number"] = "99"
    data["bodies"][0]["stem_blocks"][0]["line_start"] = 400
    second = QuestionContent.model_validate(data)
    assert canonical_question_fingerprint(first) == canonical_question_fingerprint(second)


def test_option_change_changes_question_fingerprint():
    assert canonical_question_fingerprint(_content(option="0.20")) != canonical_question_fingerprint(
        _content(option="0.10")
    )


def test_text_change_changes_question_fingerprint():
    assert canonical_question_fingerprint(_content(text="计算 c(HCl)")) != canonical_question_fingerprint(
        _content(text="计算 c(NaOH)")
    )


def test_image_hash_change_changes_question_fingerprint():
    def with_image(hash_value: str) -> QuestionContent:
        return QuestionContent(
            bodies=(
                QuestionBody(
                    local_id="q",
                    question_type=QuestionType.SINGLE_CHOICE,
                    stem_blocks=(
                        TextBlock(text="观察下图"),
                        ImageBlock(asset_id="img-1"),
                    ),
                ),
            ),
            assets=(
                Asset(
                    asset_id="img-1",
                    asset_role="figure",
                    storage_path="source-specific/a.png",
                    content_hash=hash_value,
                ),
            ),
        )

    a = canonical_question_fingerprint(with_image("a" * 64))
    b = canonical_question_fingerprint(with_image("b" * 64))
    assert a is not None and b is not None and a != b


def test_missing_image_hash_fails_closed():
    content = QuestionContent(
        bodies=(
            QuestionBody(
                local_id="q",
                question_type=QuestionType.SINGLE_CHOICE,
                stem_blocks=(ImageBlock(asset_id="img-1"),),
            ),
        ),
        assets=(
            Asset(
                asset_id="img-1",
                asset_role="figure",
                storage_path="source-specific/a.png",
            ),
        ),
    )
    assert canonical_question_fingerprint(content) is None


def test_occurrence_fingerprint_isolated_by_source_segment_and_position():
    kwargs = dict(
        question_id="00000000-0000-4000-8000-000000000001",
        source_document_id="paper-a",
        paper_segment_id="paper-a",
        section="第二部分",
        question_numbers=(12,),
        ordinal=1,
    )
    first = occurrence_fingerprint(**kwargs)
    assert first == occurrence_fingerprint(**kwargs)
    assert first != occurrence_fingerprint(**{**kwargs, "source_document_id": "paper-b"})
    assert first != occurrence_fingerprint(**{**kwargs, "paper_segment_id": "paper-b"})
    assert first != occurrence_fingerprint(**{**kwargs, "ordinal": 2})
