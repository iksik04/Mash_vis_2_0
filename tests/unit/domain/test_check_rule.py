from uuid import uuid4

import pytest

from mas_vis.domain.validation_protocol import CheckRule


def test_check_rule_initializes_with_defaults() -> None:
    rule = CheckRule(type_id="object_presence")

    assert rule.type_id == "object_presence"
    assert rule.enabled is True
    assert rule.parameters == {}
    assert rule.attempts == ()


def test_check_rule_generates_id() -> None:
    rule = CheckRule(type_id="object_presence")

    assert rule.rule_id is not None


def test_check_rule_accepts_explicit_id() -> None:
    rule_id = uuid4()

    rule = CheckRule(type_id="object_presence", rule_id=rule_id)

    assert rule.rule_id == rule_id


def test_check_rule_normalizes_type_id() -> None:
    rule = CheckRule(type_id="  object_presence  ")

    assert rule.type_id == "object_presence"


@pytest.mark.parametrize("type_id", ["", " ", "\t"])
def test_check_rule_rejects_empty_type_id(type_id: str) -> None:
    with pytest.raises(ValueError):
        CheckRule(type_id=type_id)


def test_check_rule_rejects_non_string_type_id() -> None:
    with pytest.raises(ValueError):
        CheckRule(type_id=123)  # type: ignore[arg-type]


@pytest.mark.parametrize("enabled", [0, 1, None, "true"])
def test_check_rule_rejects_non_boolean_enabled(enabled: object) -> None:
    with pytest.raises(ValueError):
        CheckRule(type_id="object_presence", enabled=enabled)  # type: ignore[arg-type]


def test_check_rule_updates_enabled() -> None:
    rule = CheckRule(type_id="object_presence")

    rule.set_enabled(False)

    assert rule.enabled is False


def test_check_rule_rejects_invalid_enabled_update() -> None:
    rule = CheckRule(type_id="object_presence")

    with pytest.raises(ValueError):
        rule.set_enabled(1)  # type: ignore[arg-type]


def test_check_rule_copies_parameters() -> None:
    parameters = {"threshold": 10, "options": {"mode": "strict"}}
    rule = CheckRule(type_id="object_presence", parameters=parameters)

    parameters["options"]["mode"] = "changed"
    returned_parameters = rule.parameters
    returned_parameters["options"]["mode"] = "also_changed"

    assert rule.parameters == {
        "threshold": 10,
        "options": {"mode": "strict"},
    }


def test_check_rule_updates_parameters() -> None:
    rule = CheckRule(type_id="object_presence")

    rule.update_parameters({"threshold": 20})

    assert rule.parameters == {"threshold": 20}


def test_check_rule_rejects_non_dictionary_parameters() -> None:
    with pytest.raises(ValueError):
        CheckRule(
            type_id="object_presence",
            parameters=[],  # type: ignore[arg-type]
        )


def test_check_rule_accepts_empty_attempts() -> None:
    rule = CheckRule(type_id="object_presence", attempts=[])

    assert rule.attempts == ()


def test_check_rule_rejects_duplicate_attempt_ids() -> None:
    class FakeAttempt:
        def __init__(self, attempt_id: object) -> None:
            self.attempt_id = attempt_id

    attempt_id = uuid4()
    attempts = [
        FakeAttempt(attempt_id),
        FakeAttempt(attempt_id),
    ]

    with pytest.raises(ValueError):
        CheckRule(
            type_id="object_presence",
            attempts=attempts,  # type: ignore[arg-type]
        )


def test_check_rule_adds_attempt() -> None:
    class FakeAttempt:
        def __init__(self, attempt_id: object) -> None:
            self.attempt_id = attempt_id

    attempt = FakeAttempt(uuid4())
    rule = CheckRule(type_id="object_presence")

    rule.add_attempt(attempt)  # type: ignore[arg-type]

    assert rule.attempts == (attempt,)


def test_check_rule_rejects_duplicate_attempt_on_add() -> None:
    class FakeAttempt:
        def __init__(self, attempt_id: object) -> None:
            self.attempt_id = attempt_id

    attempt_id = uuid4()
    first = FakeAttempt(attempt_id)
    second = FakeAttempt(attempt_id)
    rule = CheckRule(
        type_id="object_presence",
        attempts=[first],  # type: ignore[arg-type]
    )

    with pytest.raises(ValueError):
        rule.add_attempt(second)  # type: ignore[arg-type]


def test_check_rule_removes_attempt() -> None:
    class FakeAttempt:
        def __init__(self, attempt_id: object) -> None:
            self.attempt_id = attempt_id

    attempt = FakeAttempt(uuid4())
    rule = CheckRule(
        type_id="object_presence",
        attempts=[attempt],  # type: ignore[arg-type]
    )

    rule.remove_attempt(attempt.attempt_id)

    assert rule.attempts == ()


def test_check_rule_raises_when_removing_missing_attempt() -> None:
    rule = CheckRule(type_id="object_presence")

    with pytest.raises(ValueError):
        rule.remove_attempt(uuid4())


def test_check_rule_gets_attempt() -> None:
    class FakeAttempt:
        def __init__(self, attempt_id: object) -> None:
            self.attempt_id = attempt_id

    attempt = FakeAttempt(uuid4())
    rule = CheckRule(
        type_id="object_presence",
        attempts=[attempt],  # type: ignore[arg-type]
    )

    assert rule.get_attempt(attempt.attempt_id) is attempt


def test_check_rule_raises_when_getting_missing_attempt() -> None:
    rule = CheckRule(type_id="object_presence")

    with pytest.raises(ValueError):
        rule.get_attempt(uuid4())