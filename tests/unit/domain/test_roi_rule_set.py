from uuid import uuid4

import pytest

from mas_vis.domain.validation_protocol import (
    CheckRule,
    FilterInstance,
    ImageSource,
    ROIRuleSet,
)


def create_rule() -> CheckRule:
    return CheckRule(type_id="test_rule")


def create_filter() -> FilterInstance:
    return FilterInstance(type_id="test_filter")


def test_roi_rule_set_creates_empty_collections() -> None:
    roi_id = uuid4()

    rule_set = ROIRuleSet(
        roi_id=roi_id,
        image_source=ImageSource.RAW_MAIN_IMAGE,
    )

    assert rule_set.roi_id == roi_id
    assert rule_set.image_source is ImageSource.RAW_MAIN_IMAGE
    assert rule_set.pipeline == ()
    assert rule_set.rules == ()


def test_roi_rule_set_accepts_initial_collections() -> None:
    filter_instance = create_filter()
    rule = create_rule()

    rule_set = ROIRuleSet(
        roi_id=uuid4(),
        image_source=ImageSource.PREPROCESSED_MAIN_IMAGE,
        pipeline=[filter_instance],
        rules=[rule],
    )

    assert rule_set.pipeline == (filter_instance,)
    assert rule_set.rules == (rule,)


def test_roi_rule_set_rejects_invalid_image_source() -> None:
    with pytest.raises(ValueError):
        ROIRuleSet(
            roi_id=uuid4(),
            image_source="raw_main_image",  # type: ignore[arg-type]
        )


def test_roi_rule_set_rejects_invalid_pipeline_item() -> None:
    with pytest.raises(ValueError):
        ROIRuleSet(
            roi_id=uuid4(),
            image_source=ImageSource.RAW_MAIN_IMAGE,
            pipeline=["invalid"],  # type: ignore[list-item]
        )


def test_roi_rule_set_rejects_duplicate_filter_ids() -> None:
    filter_instance = create_filter()

    with pytest.raises(ValueError):
        ROIRuleSet(
            roi_id=uuid4(),
            image_source=ImageSource.RAW_MAIN_IMAGE,
            pipeline=[filter_instance, filter_instance],
        )


def test_roi_rule_set_rejects_invalid_rule_item() -> None:
    with pytest.raises(ValueError):
        ROIRuleSet(
            roi_id=uuid4(),
            image_source=ImageSource.RAW_MAIN_IMAGE,
            rules=["invalid"],  # type: ignore[list-item]
        )


def test_roi_rule_set_rejects_duplicate_rule_ids() -> None:
    rule = create_rule()

    with pytest.raises(ValueError):
        ROIRuleSet(
            roi_id=uuid4(),
            image_source=ImageSource.RAW_MAIN_IMAGE,
            rules=[rule, rule],
        )


def test_roi_rule_set_adds_and_gets_filter() -> None:
    rule_set = ROIRuleSet(
        roi_id=uuid4(),
        image_source=ImageSource.RAW_MAIN_IMAGE,
    )
    filter_instance = create_filter()

    rule_set.add_filter(filter_instance)

    assert rule_set.get_filter(filter_instance.instance_id) is filter_instance


def test_roi_rule_set_rejects_duplicate_filter_on_add() -> None:
    rule_set = ROIRuleSet(
        roi_id=uuid4(),
        image_source=ImageSource.RAW_MAIN_IMAGE,
    )
    filter_instance = create_filter()

    rule_set.add_filter(filter_instance)

    with pytest.raises(ValueError):
        rule_set.add_filter(filter_instance)


def test_roi_rule_set_removes_filter() -> None:
    rule_set = ROIRuleSet(
        roi_id=uuid4(),
        image_source=ImageSource.RAW_MAIN_IMAGE,
    )
    filter_instance = create_filter()
    rule_set.add_filter(filter_instance)

    removed = rule_set.remove_filter(filter_instance.instance_id)

    assert removed is filter_instance
    assert rule_set.pipeline == ()


def test_roi_rule_set_get_filter_rejects_unknown_id() -> None:
    rule_set = ROIRuleSet(
        roi_id=uuid4(),
        image_source=ImageSource.RAW_MAIN_IMAGE,
    )

    with pytest.raises(ValueError):
        rule_set.get_filter(uuid4())


def test_roi_rule_set_adds_and_gets_rule() -> None:
    rule_set = ROIRuleSet(
        roi_id=uuid4(),
        image_source=ImageSource.RAW_MAIN_IMAGE,
    )
    rule = create_rule()

    rule_set.add_rule(rule)

    assert rule_set.get_rule(rule.rule_id) is rule


def test_roi_rule_set_rejects_duplicate_rule_on_add() -> None:
    rule_set = ROIRuleSet(
        roi_id=uuid4(),
        image_source=ImageSource.RAW_MAIN_IMAGE,
    )
    rule = create_rule()

    rule_set.add_rule(rule)

    with pytest.raises(ValueError):
        rule_set.add_rule(rule)


def test_roi_rule_set_removes_rule() -> None:
    rule_set = ROIRuleSet(
        roi_id=uuid4(),
        image_source=ImageSource.RAW_MAIN_IMAGE,
    )
    rule = create_rule()
    rule_set.add_rule(rule)

    removed = rule_set.remove_rule(rule.rule_id)

    assert removed is rule
    assert rule_set.rules == ()


def test_roi_rule_set_get_rule_rejects_unknown_id() -> None:
    rule_set = ROIRuleSet(
        roi_id=uuid4(),
        image_source=ImageSource.RAW_MAIN_IMAGE,
    )

    with pytest.raises(ValueError):
        rule_set.get_rule(uuid4())


def test_roi_rule_set_returns_immutable_collection_views() -> None:
    rule_set = ROIRuleSet(
        roi_id=uuid4(),
        image_source=ImageSource.RAW_MAIN_IMAGE,
    )
    filter_instance = create_filter()
    rule = create_rule()

    rule_set.add_filter(filter_instance)
    rule_set.add_rule(rule)

    assert isinstance(rule_set.pipeline, tuple)
    assert isinstance(rule_set.rules, tuple)