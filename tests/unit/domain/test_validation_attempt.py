from uuid import uuid4

import pytest

from mas_vis.domain.validation_protocol.additional_filter import AdditionalFilter
from mas_vis.domain.validation_protocol.filter_instance import FilterInstance
from mas_vis.domain.validation_protocol.filter_override import FilterOverride
from mas_vis.domain.validation_protocol.validation_attempt import ValidationAttempt


def test_creates_attempt_with_defaults() -> None:
    attempt = ValidationAttempt()

    assert attempt.attempt_id is not None
    assert attempt.check_parameter_overrides is None
    assert attempt.filter_overrides == ()
    assert attempt.additional_filters == ()


def test_accepts_empty_parameter_overrides() -> None:
    attempt = ValidationAttempt(check_parameter_overrides={})

    assert attempt.check_parameter_overrides == {}


def test_accepts_custom_attempt_id() -> None:
    attempt_id = uuid4()

    attempt = ValidationAttempt(attempt_id=attempt_id)

    assert attempt.attempt_id == attempt_id


def test_copies_check_parameter_overrides() -> None:
    parameters = {"threshold": 10, "nested": {"value": 20}}
    attempt = ValidationAttempt(check_parameter_overrides=parameters)

    parameters["threshold"] = 99
    parameters["nested"]["value"] = 99

    assert attempt.check_parameter_overrides == {
        "threshold": 10,
        "nested": {"value": 20},
    }


def test_returns_copy_of_check_parameter_overrides() -> None:
    attempt = ValidationAttempt(
        check_parameter_overrides={"threshold": 10}
    )

    parameters = attempt.check_parameter_overrides
    assert parameters is not None
    parameters["threshold"] = 99

    assert attempt.check_parameter_overrides == {"threshold": 10}


def test_can_update_check_parameter_overrides() -> None:
    attempt = ValidationAttempt(
        check_parameter_overrides={"threshold": 10}
    )

    attempt.set_check_parameter_overrides({"threshold": 20})

    assert attempt.check_parameter_overrides == {"threshold": 20}


def test_can_clear_check_parameter_overrides() -> None:
    attempt = ValidationAttempt(
        check_parameter_overrides={"threshold": 10}
    )

    attempt.set_check_parameter_overrides(None)

    assert attempt.check_parameter_overrides is None


def test_rejects_non_dictionary_parameter_overrides() -> None:
    with pytest.raises(ValueError):
        ValidationAttempt(check_parameter_overrides=[1, 2])  # type: ignore[arg-type]


def test_rejects_non_list_filter_overrides() -> None:
    with pytest.raises(ValueError):
        ValidationAttempt(filter_overrides=())  # type: ignore[arg-type]


def test_rejects_non_list_additional_filters() -> None:
    with pytest.raises(ValueError):
        ValidationAttempt(additional_filters=())  # type: ignore[arg-type]

def test_accepts_valid_filter_override() -> None:
    override = FilterOverride(filter_instance_id=uuid4())

    attempt = ValidationAttempt(filter_overrides=[override])

    assert attempt.filter_overrides == (override,)


def test_rejects_invalid_filter_override_type() -> None:
    with pytest.raises(ValueError):
        ValidationAttempt(
            filter_overrides=["invalid"],  # type: ignore[list-item]
        )


def test_rejects_duplicate_filter_overrides() -> None:
    filter_id = uuid4()
    overrides = [
        FilterOverride(filter_instance_id=filter_id),
        FilterOverride(filter_instance_id=filter_id),
    ]

    with pytest.raises(ValueError):
        ValidationAttempt(filter_overrides=overrides)


def test_accepts_valid_additional_filter() -> None:
    additional_filter = AdditionalFilter(
        filter_instance=FilterInstance(type_id="blur"),
        insert_position=0,
    )

    attempt = ValidationAttempt(additional_filters=[additional_filter])

    assert attempt.additional_filters == (additional_filter,)


def test_rejects_invalid_additional_filter_type() -> None:
    with pytest.raises(ValueError):
        ValidationAttempt(
            additional_filters=["invalid"],  # type: ignore[list-item]
        )


def test_rejects_duplicate_additional_filters() -> None:
    filter_instance = FilterInstance(type_id="blur")
    additional_filters = [
        AdditionalFilter(filter_instance, 0),
        AdditionalFilter(filter_instance, 1),
    ]

    with pytest.raises(ValueError):
        ValidationAttempt(additional_filters=additional_filters)


def test_can_add_and_remove_filter_override() -> None:
    attempt = ValidationAttempt()
    override = FilterOverride(filter_instance_id=uuid4())

    attempt.add_filter_override(override)
    assert attempt.get_filter_override(override.filter_instance_id) is override

    attempt.remove_filter_override(override.filter_instance_id)
    assert attempt.filter_overrides == ()


def test_can_add_and_remove_additional_filter() -> None:
    attempt = ValidationAttempt()
    additional_filter = AdditionalFilter(
        FilterInstance(type_id="blur"),
        0,
    )
    instance_id = additional_filter.filter_instance.instance_id

    attempt.add_additional_filter(additional_filter)
    assert attempt.get_additional_filter(instance_id) is additional_filter

    attempt.remove_additional_filter(instance_id)
    assert attempt.additional_filters == ()