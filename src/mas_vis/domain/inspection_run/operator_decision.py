
"""Operator decision domain model."""

from datetime import datetime
from enum import StrEnum

from mas_vis.domain.common import as_utc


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

        if not isinstance(decided_at, datetime):
            raise ValueError("decided_at must be a datetime.")

        self._decision = decision
        self._decided_at = as_utc(decided_at)

    @property
    def decision(self) -> OperatorDecisionStatus:
        return self._decision

    @property
    def decided_at(self) -> datetime:
        return self._decided_at
