
"""Tests for the InspectionRun domain model."""

from datetime import UTC, datetime, timedelta, timezone
from uuid import uuid4

import pytest

from mas_vis.domain.inspection_run import CapturedImage, InspectionRun, InspectionRunStatus
from mas_vis.domain.inspection_run import (
    OperatorDecision,
    OperatorDecisionStatus,
    ValidationResult,
    ValidationResultStatus,
    AttemptResult,
    AttemptResultStatus,
    RuleResult,
    RuleResultStatus,
)

def test_inspection_run_creation() -> None:
    version_id = uuid4()
    started_at = datetime(2026, 1, 1, tzinfo=UTC)

    run = InspectionRun(
        inspection_config_version_id=version_id,
        started_at=started_at,
    )

    assert run.id is not None
    assert run.inspection_config_version_id == version_id
    assert run.status == InspectionRunStatus.RUNNING
    assert run.captured_image is None
    assert run.validation_result is None
    assert run.operator_decision is None
    assert run.error_code is None
    assert run.error_description is None
    assert run.started_at == started_at
    assert run.completed_at is None


def test_inspection_run_preserves_explicit_id() -> None:
    run_id = uuid4()
    version_id = uuid4()

    run = InspectionRun(
        inspection_config_version_id=version_id,
        id=run_id,
    )

    assert run.id == run_id


def test_started_at_is_normalized_to_utc() -> None:
    started_at = datetime(
        2026, 1, 1, 12, 0, tzinfo=timezone(timedelta(hours=3))
    )

    run = InspectionRun(
        inspection_config_version_id=uuid4(),
        started_at=started_at,
    )

    assert run.started_at == started_at.astimezone(UTC)
    assert run.started_at.tzinfo == UTC


def test_inspection_run_rejects_naive_started_at() -> None:
    with pytest.raises(ValueError):
        InspectionRun(
            inspection_config_version_id=uuid4(),
            started_at=datetime(2026, 1, 1),
        )


def test_inspection_run_metadata_is_read_only() -> None:
    run = InspectionRun(inspection_config_version_id=uuid4())

    with pytest.raises(AttributeError):
        run.id = uuid4()  # type: ignore[misc]

    with pytest.raises(AttributeError):
        run.inspection_config_version_id = uuid4()  # type: ignore[misc]

    with pytest.raises(AttributeError):
        run.status = InspectionRunStatus.FAILED  # type: ignore[misc]

    with pytest.raises(AttributeError):
        run.started_at = datetime.now(UTC)  # type: ignore[misc]


def test_fail_transitions_run_to_failed() -> None:
    version_id = uuid4()
    started_at = datetime(2026, 1, 1, 0, 0, tzinfo=UTC)
    completed_at = datetime(2026, 1, 1, 0, 1, tzinfo=UTC)

    run = InspectionRun(
        inspection_config_version_id=version_id,
        started_at=started_at,
    )

    run.fail(
        "CAMERA_UNAVAILABLE",
        "Camera is not available.",
        completed_at=completed_at,
    )

    assert run.status == InspectionRunStatus.FAILED
    assert run.validation_result is None
    assert run.error_code == "CAMERA_UNAVAILABLE"
    assert run.error_description == "Camera is not available."
    assert run.completed_at == completed_at


def test_fail_strips_error_fields() -> None:
    run = InspectionRun(inspection_config_version_id=uuid4())

    run.fail(" CAMERA_ERROR ", " Camera failure ")

    assert run.error_code == "CAMERA_ERROR"
    assert run.error_description == "Camera failure"


@pytest.mark.parametrize(
    ("error_code", "error_description"),
    [
        ("", "Description"),
        ("   ", "Description"),
        ("ERROR", ""),
        ("ERROR", "   "),
    ],
)
def test_fail_rejects_empty_error_fields(
    error_code: str,
    error_description: str,
) -> None:
    run = InspectionRun(inspection_config_version_id=uuid4())

    with pytest.raises(ValueError):
        run.fail(error_code, error_description)


def test_failed_run_is_terminal() -> None:
    run = InspectionRun(inspection_config_version_id=uuid4())
    run.fail("ERROR", "Failure")

    with pytest.raises(ValueError):
        run.fail("ANOTHER_ERROR", "Another failure")


def test_completed_at_cannot_precede_started_at() -> None:
    started_at = datetime(2026, 1, 1, 0, 1, tzinfo=UTC)
    run = InspectionRun(
        inspection_config_version_id=uuid4(),
        started_at=started_at,
    )

    with pytest.raises(ValueError):
        run.fail(
            "ERROR",
            "Failure",
            completed_at=datetime(2026, 1, 1, tzinfo=UTC),
        )


def test_error_fields_are_empty_while_running() -> None:
    run = InspectionRun(inspection_config_version_id=uuid4())

    assert run.status == InspectionRunStatus.RUNNING
    assert run.error_code is None
    assert run.error_description is None

def test_set_captured_image() -> None:
    run = InspectionRun(inspection_config_version_id=uuid4())
    image = CapturedImage(
        width=640,
        height=480,
        channels=3,
        dtype="uint8",
        image_checksum="checksum",
        image_path="captured.npy",
    )

    run.set_captured_image(image)

    assert run.captured_image is image


def test_set_captured_image_only_once() -> None:
    run = InspectionRun(inspection_config_version_id=uuid4())
    image = CapturedImage(
        width=640,
        height=480,
        channels=3,
        dtype="uint8",
        image_checksum="checksum",
        image_path="captured.npy",
    )

    run.set_captured_image(image)

    with pytest.raises(ValueError):
        run.set_captured_image(image)


def test_set_captured_image_rejects_invalid_type() -> None:
    run = InspectionRun(inspection_config_version_id=uuid4())

    with pytest.raises(ValueError):
        run.set_captured_image(object())  # type: ignore[arg-type]

def _create_running_run() -> InspectionRun:
    run = InspectionRun(
        inspection_config_version_id=uuid4(),
    )
    run.set_captured_image(
        CapturedImage(
            width=640,
            height=480,
            channels=3,
            dtype="uint8",
            image_checksum="test-checksum",
            image_path="images/test.png",
            captured_at=datetime.now(UTC),
        )
    )
    return run

def _create_completed_run() -> InspectionRun:
    run = _create_running_run()
    attempt = AttemptResult(
        status=AttemptResultStatus.FAIL,
        applied_parameters={},
    )
    rule_result = RuleResult(
        rule_id=uuid4(),
        status=RuleResultStatus.FAIL,
        attempts=[attempt],
    )
    validation_result = ValidationResult(
        overall_status=ValidationResultStatus.NG,
        rule_results=[rule_result],
    )

    run.complete(validation_result)
    return run


def test_complete_rejects_invalid_validation_result() -> None:
    run = InspectionRun(inspection_config_version_id=uuid4())
    run.set_captured_image(
        CapturedImage(
            width=640,
            height=480,
            channels=3,
            dtype="uint8",
            image_checksum="checksum",
            image_path="captured.npy",
        )
    )

    with pytest.raises(ValueError, match="ValidationResult"):
        run.complete(object())  # type: ignore[arg-type]


def test_set_operator_decision_after_completion() -> None:
    run = _create_completed_run()
    decision = OperatorDecision(
        decision=OperatorDecisionStatus.ACCEPTED,
        decided_at=datetime(2026, 1, 1, tzinfo=UTC),
    )

    run.set_operator_decision(decision)

    assert run.operator_decision is decision


def test_operator_can_accept_machine_ng_result() -> None:
    run = _create_completed_run()
    assert run.validation_result is not None
    assert run.validation_result.overall_status is ValidationResultStatus.NG

    decision = OperatorDecision(
        decision=OperatorDecisionStatus.ACCEPTED,
        decided_at=datetime(2026, 1, 1, tzinfo=UTC),
    )
    run.set_operator_decision(decision)

    assert run.operator_decision is decision
    assert run.validation_result.overall_status is ValidationResultStatus.NG


def test_operator_decision_can_only_be_set_once() -> None:
    run = _create_completed_run()

    first = OperatorDecision(
        decision=OperatorDecisionStatus.ACCEPTED,
        decided_at=datetime(2026, 1, 1, tzinfo=UTC),
    )
    second = OperatorDecision(
        decision=OperatorDecisionStatus.REJECTED,
        decided_at=datetime(2026, 1, 1, 0, 1, tzinfo=UTC),
    )

    run.set_operator_decision(first)

    with pytest.raises(ValueError, match="already been set"):
        run.set_operator_decision(second)

    assert run.operator_decision is first


def test_operator_decision_cannot_be_set_while_running() -> None:
    run = InspectionRun(inspection_config_version_id=uuid4())
    decision = OperatorDecision(
        decision=OperatorDecisionStatus.ACCEPTED,
        decided_at=datetime(2026, 1, 1, tzinfo=UTC),
    )

    with pytest.raises(ValueError, match="completed run"):
        run.set_operator_decision(decision)


def test_operator_decision_cannot_be_set_for_failed_run() -> None:
    run = InspectionRun(inspection_config_version_id=uuid4())
    run.fail("CAMERA_ERROR", "Camera is unavailable.")

    decision = OperatorDecision(
        decision=OperatorDecisionStatus.REJECTED,
        decided_at=datetime(2026, 1, 1, tzinfo=UTC),
    )

    with pytest.raises(ValueError, match="completed run"):
        run.set_operator_decision(decision)


def test_set_operator_decision_rejects_invalid_type() -> None:
    run = _create_completed_run()

    with pytest.raises(ValueError, match="OperatorDecision"):
        run.set_operator_decision(object())  # type: ignore[arg-type]


@pytest.mark.parametrize("field", ["id", "inspection_config_version_id"])
def test_inspection_run_rejects_invalid_uuid(field: str) -> None:
    kwargs = {"inspection_config_version_id": uuid4()}
    kwargs[field] = "not-a-uuid"  # type: ignore[assignment]

    with pytest.raises(ValueError, match="UUID"):
        InspectionRun(**kwargs)  # type: ignore[arg-type]
