
"""Operator decision domain model."""

from datetime import UTC, datetime
from enum import StrEnum


class OperatorDecisionStatus(StrEnum):
    """Possible operator decisions about product fitness."""

    ACCEPTED = "ACCEPTED"
    REJECTED = "REJECTED"


class OperatorDecision:
    """Immutable operator decision about product fitness."""

    __slots__ = ("_decision", "_decided_at")

    def __init__(
        self,
        *,
        decision: OperatorDecisionStatus,
        decided_at: datetime,
    ) -> None:
        if not isinstance(decision, OperatorDecisionStatus):
            raise ValueError("decision must be an OperatorDecisionStatus.")

        self._validate_datetime(decided_at)

        self._decision = decision
        self._decided_at = decided_at.astimezone(UTC)

    @property
    def decision(self) -> OperatorDecisionStatus:
        return self._decision

    @property
    def decided_at(self) -> datetime:
        return self._decided_at

    @staticmethod
    def _validate_datetime(value: datetime) -> None:
        if not isinstance(value, datetime):
            raise ValueError("decided_at must be a datetime.")

        if value.tzinfo is None or value.utcoffset() is None:
            raise ValueError("decided_at must be timezone-aware.")
