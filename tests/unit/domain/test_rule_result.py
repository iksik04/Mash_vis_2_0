
"""Tests for RuleResult domain model."""

from uuid import uuid4

import pytest

from mas_vis.domain.inspection_run import (
    AttemptError,
    AttemptResult,
    AttemptResultStatus,
    RuleResult,
    RuleResultStatus,
)


def make_attempt(status: AttemptResultStatus) -> AttemptResult:
    error = (
        AttemptError(
            error_code="PROCESSING_ERROR",
            error_description="Image processing failed.",
        )
        if status is AttemptResultStatus.SKIP
        else None
    )

    return AttemptResult(
        status=status,
        applied_parameters={},
        error=error,
    )


def test_creates_fail_result() -> None:
    attempts = [
        make_attempt(AttemptResultStatus.FAIL),
        make_attempt(AttemptResultStatus.FAIL),
    ]

    rule_id = uuid4()
    result = RuleResult(
        rule_id=rule_id,
        status=RuleResultStatus.FAIL,
        attempts=attempts,
    )

    assert result.rule_id == rule_id
    assert result.status is RuleResultStatus.FAIL
    assert result.attempts == tuple(attempts)


@pytest.mark.parametrize(
    "attempt_statuses",
    [
        [AttemptResultStatus.SKIP],
        [AttemptResultStatus.FAIL, AttemptResultStatus.SKIP],
        [AttemptResultStatus.SKIP, AttemptResultStatus.SKIP],
    ],
)
def test_creates_skip_result(
    attempt_statuses: list[AttemptResultStatus],
) -> None:
    attempts = [make_attempt(status) for status in attempt_statuses]

    result = RuleResult(
        rule_id=uuid4(),
        status=RuleResultStatus.SKIP,
        attempts=attempts,
    )

    assert result.status is RuleResultStatus.SKIP
    assert result.attempts == tuple(attempts)


def test_rejects_invalid_rule_id() -> None:
    with pytest.raises(ValueError, match="UUID"):
        RuleResult(
            rule_id="invalid",  # type: ignore[arg-type]
            status=RuleResultStatus.FAIL,
            attempts=[make_attempt(AttemptResultStatus.FAIL)],
        )


def test_rejects_invalid_status() -> None:
    with pytest.raises(ValueError, match="RuleResultStatus"):
        RuleResult(
            rule_id=uuid4(),
            status="FAIL",  # type: ignore[arg-type]
            attempts=[make_attempt(AttemptResultStatus.FAIL)],
        )


def test_rejects_empty_attempts() -> None:
    with pytest.raises(ValueError, match="non-empty"):
        RuleResult(
            rule_id=uuid4(),
            status=RuleResultStatus.FAIL,
            attempts=[],
        )


def test_rejects_non_list_attempts() -> None:
    with pytest.raises(ValueError, match="non-empty list"):
        RuleResult(
            rule_id=uuid4(),
            status=RuleResultStatus.FAIL,
            attempts=(),  # type: ignore[arg-type]
        )


def test_rejects_invalid_attempt_type() -> None:
    with pytest.raises(ValueError, match="AttemptResult"):
        RuleResult(
            rule_id=uuid4(),
            status=RuleResultStatus.FAIL,
            attempts=["invalid"],  # type: ignore[list-item]
        )


def test_rejects_pass_attempt() -> None:
    with pytest.raises(ValueError, match="PASS"):
        RuleResult(
            rule_id=uuid4(),
            status=RuleResultStatus.FAIL,
            attempts=[make_attempt(AttemptResultStatus.PASS)],
        )


def test_fail_status_requires_all_fail_attempts() -> None:
    with pytest.raises(ValueError, match="all attempts"):
        RuleResult(
            rule_id=uuid4(),
            status=RuleResultStatus.FAIL,
            attempts=[
                make_attempt(AttemptResultStatus.FAIL),
                make_attempt(AttemptResultStatus.SKIP),
            ],
        )


def test_skip_status_requires_at_least_one_skip_attempt() -> None:
    with pytest.raises(ValueError, match="at least one SKIP"):
        RuleResult(
            rule_id=uuid4(),
            status=RuleResultStatus.SKIP,
            attempts=[make_attempt(AttemptResultStatus.FAIL)],
        )


def test_attempts_are_copied_on_creation() -> None:
    attempts = [make_attempt(AttemptResultStatus.FAIL)]

    result = RuleResult(
        rule_id=uuid4(),
        status=RuleResultStatus.FAIL,
        attempts=attempts,
    )

    attempts.append(make_attempt(AttemptResultStatus.FAIL))

    assert len(result.attempts) == 1


def test_attempts_property_returns_immutable_tuple() -> None:
    result = RuleResult(
        rule_id=uuid4(),
        status=RuleResultStatus.FAIL,
        attempts=[make_attempt(AttemptResultStatus.FAIL)],
    )

    assert isinstance(result.attempts, tuple)


def test_rule_result_is_immutable() -> None:
    result = RuleResult(
        rule_id=uuid4(),
        status=RuleResultStatus.FAIL,
        attempts=[make_attempt(AttemptResultStatus.FAIL)],
    )

    with pytest.raises(AttributeError):
        result.status = RuleResultStatus.SKIP  # type: ignore[misc]
