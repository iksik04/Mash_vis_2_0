
"""Validation result domain model."""

from enum import StrEnum

from mas_vis.domain.inspection_run.rule_result import (
    RuleResult,
    RuleResultStatus,
)


class ValidationResultStatus(StrEnum):
    """Possible overall statuses of a validation run."""

    OK = "OK"
    NG = "NG"
    INDETERMINATE = "INDETERMINATE"


class ValidationResult:
    """Immutable machine result of a completed validation run."""

    __slots__ = (
        "_overall_status",
        "_rule_results",
    )

    def __init__(
        self,
        *,
        overall_status: ValidationResultStatus,
        rule_results: list[RuleResult],
    ) -> None:
        self._validate_overall_status(overall_status)
        self._validate_rule_results(rule_results)
        self._validate_consistency(
            overall_status=overall_status,
            rule_results=rule_results,
        )

        self._overall_status = overall_status
        self._rule_results = tuple(rule_results)

    @property
    def overall_status(self) -> ValidationResultStatus:
        return self._overall_status

    @property
    def rule_results(self) -> tuple[RuleResult, ...]:
        return self._rule_results

    @staticmethod
    def _validate_overall_status(
        overall_status: ValidationResultStatus,
    ) -> None:
        if not isinstance(overall_status, ValidationResultStatus):
            raise ValueError(
                "overall_status must be a ValidationResultStatus."
            )

    @staticmethod
    def _validate_rule_results(rule_results: list[RuleResult]) -> None:
        if not isinstance(rule_results, list):
            raise ValueError("rule_results must be a list.")

        if any(not isinstance(result, RuleResult) for result in rule_results):
            raise ValueError("all rule_results must be RuleResult instances.")

        rule_ids = [result.rule_id for result in rule_results]
        if len(rule_ids) != len(set(rule_ids)):
            raise ValueError("rule_results must not contain duplicate rule_id values.")

    @staticmethod
    def _validate_consistency(
        *,
        overall_status: ValidationResultStatus,
        rule_results: list[RuleResult],
    ) -> None:
        has_fail = any(
            result.status is RuleResultStatus.FAIL
            for result in rule_results
        )
        has_skip = any(
            result.status is RuleResultStatus.SKIP
            for result in rule_results
        )

        if overall_status is ValidationResultStatus.OK:
            if rule_results:
                raise ValueError("OK status requires empty rule_results.")
            return

        if overall_status is ValidationResultStatus.NG and not has_fail:
            raise ValueError("NG status requires at least one FAIL rule.")

        if overall_status is ValidationResultStatus.INDETERMINATE:
            if has_fail or not has_skip:
                raise ValueError(
                    "INDETERMINATE status requires SKIP rules and no FAIL rules."
                )
