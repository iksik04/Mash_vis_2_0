
"""Rule result domain model."""

from enum import StrEnum
from uuid import UUID

from mas_vis.domain.inspection_run.attempt_result import (
    AttemptResult,
    AttemptResultStatus,
)


class RuleResultStatus(StrEnum):
    """Possible final statuses of a validation rule."""

    FAIL = "FAIL"
    SKIP = "SKIP"


class RuleResult:
    """Immutable result of a rule that did not pass."""

    __slots__ = (
        "_rule_id",
        "_status",
        "_attempts",
    )

    def __init__(
        self,
        *,
        rule_id: UUID,
        status: RuleResultStatus,
        attempts: list[AttemptResult],
    ) -> None:
        self._validate_rule_id(rule_id)
        self._validate_status(status)
        self._validate_attempts(attempts)
        self._validate_consistency(status=status, attempts=attempts)

        self._rule_id = rule_id
        self._status = status
        self._attempts = tuple(attempts)

    @property
    def rule_id(self) -> UUID:
        return self._rule_id

    @property
    def status(self) -> RuleResultStatus:
        return self._status

    @property
    def attempts(self) -> tuple[AttemptResult, ...]:
        return self._attempts

    @staticmethod
    def _validate_rule_id(rule_id: UUID) -> None:
        if not isinstance(rule_id, UUID):
            raise ValueError("rule_id must be a UUID.")

    @staticmethod
    def _validate_status(status: RuleResultStatus) -> None:
        if not isinstance(status, RuleResultStatus):
            raise ValueError("status must be a RuleResultStatus.")

    @staticmethod
    def _validate_attempts(attempts: list[AttemptResult]) -> None:
        if not isinstance(attempts, list) or not attempts:
            raise ValueError("attempts must be a non-empty list.")

        if any(not isinstance(attempt, AttemptResult) for attempt in attempts):
            raise ValueError("all attempts must be AttemptResult instances.")

        if any(
            attempt.status is AttemptResultStatus.PASS
            for attempt in attempts
        ):
            raise ValueError("attempts must not contain PASS results.")

    @staticmethod
    def _validate_consistency(
        *,
        status: RuleResultStatus,
        attempts: list[AttemptResult],
    ) -> None:
        has_skip = any(
            attempt.status is AttemptResultStatus.SKIP
            for attempt in attempts
        )

        if status is RuleResultStatus.FAIL and has_skip:
            raise ValueError("FAIL status requires all attempts to be FAIL.")

        if status is RuleResultStatus.SKIP and not has_skip:
            raise ValueError("SKIP status requires at least one SKIP attempt.")
