
"""Tests for ValidationResult domain model."""

from uuid import uuid4

import pytest

from mas_vis.domain.inspection_run import (
    AttemptError,
    AttemptResult,
    AttemptResultStatus,
    RuleResult,
    RuleResultStatus,
    ValidationResult,
    ValidationResultStatus,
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


def make_rule_result(status: RuleResultStatus) -> RuleResult:
    attempt_status = (
        AttemptResultStatus.FAIL
        if status is RuleResultStatus.FAIL
        else AttemptResultStatus.SKIP
    )

    return RuleResult(
        rule_id=uuid4(),
        status=status,
        attempts=[make_attempt(attempt_status)],
    )


def test_creates_ok_result() -> None:
    result = ValidationResult(
        overall_status=ValidationResultStatus.OK,
        rule_results=[],
    )

    assert result.overall_status is ValidationResultStatus.OK
    assert result.rule_results == ()


def test_creates_ng_result_with_fail_rule() -> None:
    rule_results = [
        make_rule_result(RuleResultStatus.FAIL),
        make_rule_result(RuleResultStatus.SKIP),
    ]

    result = ValidationResult(
        overall_status=ValidationResultStatus.NG,
        rule_results=rule_results,
    )

    assert result.overall_status is ValidationResultStatus.NG
    assert result.rule_results == tuple(rule_results)


def test_creates_indeterminate_result_with_skip_rule() -> None:
    rule_results = [
        make_rule_result(RuleResultStatus.SKIP),
        make_rule_result(RuleResultStatus.SKIP),
    ]

    result = ValidationResult(
        overall_status=ValidationResultStatus.INDETERMINATE,
        rule_results=rule_results,
    )

    assert result.overall_status is ValidationResultStatus.INDETERMINATE
    assert result.rule_results == tuple(rule_results)


def test_rejects_invalid_overall_status() -> None:
    with pytest.raises(ValueError, match="ValidationResultStatus"):
        ValidationResult(
            overall_status="OK",  # type: ignore[arg-type]
            rule_results=[],
        )


def test_rejects_non_list_rule_results() -> None:
    with pytest.raises(ValueError, match="must be a list"):
        ValidationResult(
            overall_status=ValidationResultStatus.OK,
            rule_results=(),  # type: ignore[arg-type]
        )


def test_rejects_invalid_rule_result_type() -> None:
    with pytest.raises(ValueError, match="RuleResult instances"):
        ValidationResult(
            overall_status=ValidationResultStatus.NG,
            rule_results=["invalid"],  # type: ignore[list-item]
        )


def test_rejects_duplicate_rule_ids() -> None:
    rule_result = make_rule_result(RuleResultStatus.FAIL)

    with pytest.raises(ValueError, match="duplicate rule_id"):
        ValidationResult(
            overall_status=ValidationResultStatus.NG,
            rule_results=[rule_result, rule_result],
        )


def test_ok_requires_empty_rule_results() -> None:
    with pytest.raises(ValueError, match="empty rule_results"):
        ValidationResult(
            overall_status=ValidationResultStatus.OK,
            rule_results=[make_rule_result(RuleResultStatus.FAIL)],
        )


def test_ng_requires_at_least_one_fail_rule() -> None:
    with pytest.raises(ValueError, match="at least one FAIL"):
        ValidationResult(
            overall_status=ValidationResultStatus.NG,
            rule_results=[make_rule_result(RuleResultStatus.SKIP)],
        )


def test_indeterminate_requires_skip_and_no_fail() -> None:
    with pytest.raises(ValueError, match="SKIP rules and no FAIL"):
        ValidationResult(
            overall_status=ValidationResultStatus.INDETERMINATE,
            rule_results=[make_rule_result(RuleResultStatus.FAIL)],
        )


def test_indeterminate_requires_non_empty_rule_results() -> None:
    with pytest.raises(ValueError, match="SKIP rules and no FAIL"):
        ValidationResult(
            overall_status=ValidationResultStatus.INDETERMINATE,
            rule_results=[],
        )


def test_rule_results_are_copied_on_creation() -> None:
    rule_results = [make_rule_result(RuleResultStatus.FAIL)]

    result = ValidationResult(
        overall_status=ValidationResultStatus.NG,
        rule_results=rule_results,
    )

    rule_results.clear()

    assert len(result.rule_results) == 1


def test_rule_results_property_returns_immutable_tuple() -> None:
    result = ValidationResult(
        overall_status=ValidationResultStatus.NG,
        rule_results=[make_rule_result(RuleResultStatus.FAIL)],
    )

    assert isinstance(result.rule_results, tuple)


def test_validation_result_is_immutable() -> None:
    result = ValidationResult(
        overall_status=ValidationResultStatus.OK,
        rule_results=[],
    )

    with pytest.raises(AttributeError):
        result.overall_status = ValidationResultStatus.NG  # type: ignore[misc]
