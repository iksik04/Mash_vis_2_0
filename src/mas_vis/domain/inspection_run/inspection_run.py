
"""Inspection run domain model."""

from __future__ import annotations

from datetime import datetime
from enum import StrEnum
from uuid import UUID

from mas_vis.domain.common import Identifier, as_utc, new_id, utc_now
from mas_vis.domain.inspection_run.captured_image import CapturedImage
from mas_vis.domain.inspection_run.operator_decision import OperatorDecision
from mas_vis.domain.inspection_run.validation_result import ValidationResult


class InspectionRunStatus(StrEnum):
    """Lifecycle status of an inspection run."""

    RUNNING = "RUNNING"
    COMPLETED = "COMPLETED"
    FAILED = "FAILED"


class InspectionRun:
    """The current inspection run for a published configuration version."""

    __slots__ = (
        "_id",
        "_inspection_config_version_id",
        "_status",
        "_captured_image",
        "_validation_result",
        "_operator_decision",
        "_error_code",
        "_error_description",
        "_started_at",
        "_completed_at",
    )

    def __init__(
        self,
        inspection_config_version_id: Identifier,
        *,
        id: Identifier | None = None,
        started_at: datetime | None = None,
    ) -> None:
        if not isinstance(inspection_config_version_id, UUID):
            raise ValueError(
                "inspection_config_version_id must be a UUID."
            )

        if id is not None and not isinstance(id, UUID):
            raise ValueError("id must be a UUID.")

        if started_at is not None and not isinstance(started_at, datetime):
            raise ValueError("started_at must be a datetime.")

        self._id = id if id is not None else new_id()
        self._inspection_config_version_id = inspection_config_version_id
        self._status = InspectionRunStatus.RUNNING
        self._captured_image: CapturedImage | None = None
        self._validation_result: ValidationResult | None = None
        self._operator_decision: OperatorDecision | None = None
        self._error_code: str | None = None
        self._error_description: str | None = None
        self._started_at = as_utc(started_at) if started_at is not None else utc_now()
        self._completed_at: datetime | None = None

    @property
    def id(self) -> Identifier:
        return self._id

    @property
    def inspection_config_version_id(self) -> Identifier:
        return self._inspection_config_version_id

    @property
    def status(self) -> InspectionRunStatus:
        return self._status

    @property
    def captured_image(self) -> CapturedImage | None:
        return self._captured_image

    @property
    def validation_result(self) -> ValidationResult | None:
        return self._validation_result

    @property
    def operator_decision(self) -> OperatorDecision | None:
        return self._operator_decision

    @property
    def error_code(self) -> str | None:
        return self._error_code

    @property
    def error_description(self) -> str | None:
        return self._error_description

    @property
    def started_at(self) -> datetime:
        return self._started_at

    @property
    def completed_at(self) -> datetime | None:
        return self._completed_at

    def set_captured_image(self, captured_image: CapturedImage) -> None:
        """Attach the image captured for this run."""

        self._ensure_running()

        if not isinstance(captured_image, CapturedImage):
            raise ValueError("captured_image must be a CapturedImage instance.")

        if self._captured_image is not None:
            raise ValueError("Captured image has already been set.")

        self._captured_image = captured_image

    def complete(
        self,
        validation_result: ValidationResult,
        *,
        completed_at: datetime | None = None,
    ) -> None:
        """Complete the run with its machine validation result."""

        self._ensure_running()

        if not isinstance(validation_result, ValidationResult):
            raise ValueError(
                "validation_result must be a ValidationResult instance."
            )

        if self._captured_image is None:
            raise ValueError("Cannot complete a run without a captured image.")

        if completed_at is not None and not isinstance(completed_at, datetime):
            raise ValueError("completed_at must be a datetime.")

        timestamp = as_utc(completed_at) if completed_at is not None else utc_now()
        if timestamp < self._started_at:
            raise ValueError("completed_at cannot be earlier than started_at.")

        self._validation_result = validation_result
        self._status = InspectionRunStatus.COMPLETED
        self._completed_at = timestamp
        self._error_code = None
        self._error_description = None

    def set_operator_decision(self, decision: OperatorDecision) -> None:
        """Set the operator decision once after successful completion."""

        if self._status is not InspectionRunStatus.COMPLETED:
            raise ValueError(
                "Operator decision can only be set for a completed run."
            )

        if not isinstance(decision, OperatorDecision):
            raise ValueError("decision must be an OperatorDecision instance.")

        if self._operator_decision is not None:
            raise ValueError("Operator decision has already been set.")

        self._operator_decision = decision

    def fail(
        self,
        error_code: str,
        error_description: str,
        *,
        completed_at: datetime | None = None,
    ) -> None:
        """Mark the run as failed due to a critical technical error."""

        self._ensure_running()

        if not isinstance(error_code, str) or not error_code.strip():
            raise ValueError("error_code must be a non-empty string.")

        if (
            not isinstance(error_description, str)
            or not error_description.strip()
        ):
            raise ValueError("error_description must be a non-empty string.")

        if completed_at is not None and not isinstance(completed_at, datetime):
            raise ValueError("completed_at must be a datetime.")

        timestamp = as_utc(completed_at) if completed_at is not None else utc_now()
        if timestamp < self._started_at:
            raise ValueError("completed_at cannot be earlier than started_at.")

        self._status = InspectionRunStatus.FAILED
        self._validation_result = None
        self._operator_decision = None
        self._error_code = error_code.strip()
        self._error_description = error_description.strip()
        self._completed_at = timestamp

    def _ensure_running(self) -> None:
        if self._status != InspectionRunStatus.RUNNING:
            raise ValueError("Only a running inspection run can be modified.")
