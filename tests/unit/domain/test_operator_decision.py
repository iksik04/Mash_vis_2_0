
from datetime import UTC, datetime, timedelta, timezone

import pytest

from mas_vis.domain.inspection_run import (
    OperatorDecision,
    OperatorDecisionStatus,
)


def test_creates_accepted_decision() -> None:
    decided_at = datetime(2026, 1, 1, 12, tzinfo=UTC)

    decision = OperatorDecision(
        decision=OperatorDecisionStatus.ACCEPTED,
        decided_at=decided_at,
    )

    assert decision.decision is OperatorDecisionStatus.ACCEPTED
    assert decision.decided_at == decided_at


def test_creates_rejected_decision() -> None:
    decided_at = datetime(2026, 1, 1, 12, tzinfo=UTC)

    decision = OperatorDecision(
        decision=OperatorDecisionStatus.REJECTED,
        decided_at=decided_at,
    )

    assert decision.decision is OperatorDecisionStatus.REJECTED


def test_normalizes_decided_at_to_utc() -> None:
    source_timezone = timezone(timedelta(hours=3))
    decided_at = datetime(2026, 1, 1, 15, tzinfo=source_timezone)

    decision = OperatorDecision(
        decision=OperatorDecisionStatus.ACCEPTED,
        decided_at=decided_at,
    )

    assert decision.decided_at == datetime(
        2026, 1, 1, 12, tzinfo=UTC
    )
    assert decision.decided_at.tzinfo is UTC


def test_rejects_invalid_decision() -> None:
    with pytest.raises(ValueError, match="decision"):
        OperatorDecision(
            decision="ACCEPTED",  # type: ignore[arg-type]
            decided_at=datetime(2026, 1, 1, tzinfo=UTC),
        )


def test_rejects_naive_datetime() -> None:
    with pytest.raises(ValueError, match="timezone-aware"):
        OperatorDecision(
            decision=OperatorDecisionStatus.ACCEPTED,
            decided_at=datetime(2026, 1, 1),
        )


def test_rejects_non_datetime_value() -> None:
    with pytest.raises(ValueError, match="datetime"):
        OperatorDecision(
            decision=OperatorDecisionStatus.ACCEPTED,
            decided_at="2026-01-01",  # type: ignore[arg-type]
        )
