from uuid import uuid4

import pytest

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