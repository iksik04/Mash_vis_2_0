
from uuid import uuid4

import pytest

from mas_vis.domain.validation_protocol import (
    CheckRule,
    FilterInstance,
    ImageSource,
    ROIRuleSet,
    ValidationProtocol,
)


def create_filter() -> FilterInstance:
    return FilterInstance(type_id="test_filter")


def create_rule() -> CheckRule:
    return CheckRule(type_id="test_rule")


def create_roi_rule_set(roi_id=None) -> ROIRuleSet:
    return ROIRuleSet(
        roi_id=roi_id if roi_id is not None else uuid4(),
        image_source=ImageSource.RAW_MAIN_IMAGE,
    )


def test_validation_protocol_creates_empty_collections() -> None:
    protocol = ValidationProtocol()

    assert protocol.main_image_pipeline == ()
    assert protocol.main_image_rules == ()
    assert protocol.roi_rules == ()


def test_validation_protocol_accepts_initial_collections() -> None:
    filter_instance = create_filter()
    rule = create_rule()
    roi_rule_set = create_roi_rule_set()

    protocol = ValidationProtocol(
        main_image_pipeline=[filter_instance],
        main_image_rules=[rule],
        roi_rules=[roi_rule_set],
    )

    assert protocol.main_image_pipeline == (filter_instance,)
    assert protocol.main_image_rules == (rule,)
    assert protocol.roi_rules == (roi_rule_set,)


def test_validation_protocol_rejects_invalid_pipeline_item() -> None:
    with pytest.raises(ValueError):
        ValidationProtocol(main_image_pipeline=["invalid"])  # type: ignore[list-item]


def test_validation_protocol_rejects_duplicate_filter_ids() -> None:
    filter_instance = create_filter()

    with pytest.raises(ValueError):
        ValidationProtocol(
            main_image_pipeline=[filter_instance, filter_instance]
        )


def test_validation_protocol_rejects_invalid_rule_item() -> None:
    with pytest.raises(ValueError):
        ValidationProtocol(main_image_rules=["invalid"])  # type: ignore[list-item]


def test_validation_protocol_rejects_duplicate_main_rule_ids() -> None:
    rule = create_rule()

    with pytest.raises(ValueError):
        ValidationProtocol(main_image_rules=[rule, rule])


def test_validation_protocol_rejects_invalid_roi_rule_set_item() -> None:
    with pytest.raises(ValueError):
        ValidationProtocol(roi_rules=["invalid"])  # type: ignore[list-item]


def test_validation_protocol_rejects_duplicate_roi_ids() -> None:
    roi_id = uuid4()

    with pytest.raises(ValueError):
        ValidationProtocol(
            roi_rules=[
                create_roi_rule_set(roi_id),
                create_roi_rule_set(roi_id),
            ]
        )


def test_validation_protocol_adds_and_gets_main_image_filter() -> None:
    protocol = ValidationProtocol()
    filter_instance = create_filter()

    protocol.add_main_image_filter(filter_instance)

    assert protocol.get_main_image_filter(filter_instance.instance_id) is filter_instance


def test_validation_protocol_rejects_duplicate_main_image_filter_on_add() -> None:
    protocol = ValidationProtocol()
    filter_instance = create_filter()
    protocol.add_main_image_filter(filter_instance)

    with pytest.raises(ValueError):
        protocol.add_main_image_filter(filter_instance)


def test_validation_protocol_removes_main_image_filter() -> None:
    protocol = ValidationProtocol()
    filter_instance = create_filter()
    protocol.add_main_image_filter(filter_instance)

    removed = protocol.remove_main_image_filter(filter_instance.instance_id)

    assert removed is filter_instance
    assert protocol.main_image_pipeline == ()


def test_validation_protocol_get_main_image_filter_rejects_unknown_id() -> None:
    protocol = ValidationProtocol()

    with pytest.raises(ValueError):
        protocol.get_main_image_filter(uuid4())


def test_validation_protocol_adds_and_gets_main_image_rule() -> None:
    protocol = ValidationProtocol()
    rule = create_rule()

    protocol.add_main_image_rule(rule)

    assert protocol.get_main_image_rule(rule.rule_id) is rule


def test_validation_protocol_rejects_duplicate_main_image_rule_on_add() -> None:
    protocol = ValidationProtocol()
    rule = create_rule()
    protocol.add_main_image_rule(rule)

    with pytest.raises(ValueError):
        protocol.add_main_image_rule(rule)


def test_validation_protocol_removes_main_image_rule() -> None:
    protocol = ValidationProtocol()
    rule = create_rule()
    protocol.add_main_image_rule(rule)

    removed = protocol.remove_main_image_rule(rule.rule_id)

    assert removed is rule
    assert protocol.main_image_rules == ()


def test_validation_protocol_get_main_image_rule_rejects_unknown_id() -> None:
    protocol = ValidationProtocol()

    with pytest.raises(ValueError):
        protocol.get_main_image_rule(uuid4())


def test_validation_protocol_adds_and_gets_roi_rule_set() -> None:
    protocol = ValidationProtocol()
    rule_set = create_roi_rule_set()

    protocol.add_roi_rule_set(rule_set)

    assert protocol.get_roi_rule_set(rule_set.roi_id) is rule_set


def test_validation_protocol_rejects_duplicate_roi_rule_set_on_add() -> None:
    protocol = ValidationProtocol()
    rule_set = create_roi_rule_set()
    protocol.add_roi_rule_set(rule_set)

    with pytest.raises(ValueError):
        protocol.add_roi_rule_set(rule_set)


def test_validation_protocol_removes_roi_rule_set() -> None:
    protocol = ValidationProtocol()
    rule_set = create_roi_rule_set()
    protocol.add_roi_rule_set(rule_set)

    removed = protocol.remove_roi_rule_set(rule_set.roi_id)

    assert removed is rule_set
    assert protocol.roi_rules == ()


def test_validation_protocol_get_roi_rule_set_rejects_unknown_id() -> None:
    protocol = ValidationProtocol()

    with pytest.raises(ValueError):
        protocol.get_roi_rule_set(uuid4())


def test_validation_protocol_returns_immutable_collection_views() -> None:
    protocol = ValidationProtocol()
    filter_instance = create_filter()
    rule = create_rule()
    rule_set = create_roi_rule_set()

    protocol.add_main_image_filter(filter_instance)
    protocol.add_main_image_rule(rule)
    protocol.add_roi_rule_set(rule_set)

    assert isinstance(protocol.main_image_pipeline, tuple)
    assert isinstance(protocol.main_image_rules, tuple)
    assert isinstance(protocol.roi_rules, tuple)
