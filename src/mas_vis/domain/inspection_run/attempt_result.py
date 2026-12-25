
"""Attempt result domain model."""

from copy import deepcopy
from enum import StrEnum

from mas_vis.domain.inspection_run.attempt_error import AttemptError
from mas_vis.domain.inspection_run.processed_image import ProcessedImage


class AttemptResultStatus(StrEnum):
    """Possible statuses of a validation attempt."""

    PASS = "PASS"
    FAIL = "FAIL"
    SKIP = "SKIP"


class AttemptResult:
    """Immutable result of a single validation attempt."""

    __slots__ = (
        "_status",
        "_applied_parameters",
        "_processed_image",
        "_error",
    )

    def __init__(
        self,
        *,
        status: AttemptResultStatus,
        applied_parameters: dict[str, object],
        processed_image: ProcessedImage | None = None,
        error: AttemptError | None = None,
    ) -> None:
        
        self._validate_status(status)
        self._validate_applied_parameters(applied_parameters)
        self._validate_consistency(status=status, error=error)
        if processed_image is not None and not isinstance(
            processed_image, ProcessedImage
        ):
            raise ValueError(
                "processed_image must be a ProcessedImage instance or None."
            )

        self._status = status
        self._applied_parameters = deepcopy(applied_parameters)
        self._processed_image = processed_image
        self._error = error

    @property
    def status(self) -> AttemptResultStatus:
        return self._status

    @property
    def applied_parameters(self) -> dict[str, object]:
        return deepcopy(self._applied_parameters)

    @property
    def processed_image(self) -> ProcessedImage | None:
        return self._processed_image

    @property
    def error(self) -> AttemptError | None:
        return self._error

    @staticmethod
    def _validate_status(status: AttemptResultStatus) -> None:
        if not isinstance(status, AttemptResultStatus):
            raise ValueError("status must be an AttemptResultStatus.")

    @staticmethod
    def _validate_applied_parameters(
        applied_parameters: dict[str, object],
    ) -> None:
        if not isinstance(applied_parameters, dict):
            raise ValueError("applied_parameters must be a dictionary.")

        if any(not isinstance(key, str) for key in applied_parameters):
            raise ValueError("applied_parameters keys must be strings.")

    @staticmethod
    def _validate_consistency(
        *,
        status: AttemptResultStatus,
        error: AttemptError | None,
    ) -> None:
        if status is AttemptResultStatus.SKIP and error is None:
            raise ValueError("error is required when status is SKIP.")

        if status is not AttemptResultStatus.SKIP and error is not None:
            raise ValueError("error is only allowed when status is SKIP.")

        if error is not None and not isinstance(error, AttemptError):
            raise ValueError("error must be an AttemptError instance.")
