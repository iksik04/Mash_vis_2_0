
"""Tests for AttemptResult domain model."""

import pytest

from mas_vis.domain.inspection_run import (
    AttemptError,
    AttemptResult,
    AttemptResultStatus,
)


@pytest.mark.parametrize(
    "status",
    [
        AttemptResultStatus.PASS,
        AttemptResultStatus.FAIL,
    ],
)
def test_creates_result_without_error(
    status: AttemptResultStatus,
) -> None:
    result = AttemptResult(
        status=status,
        applied_parameters={"threshold": 0.5},
    )

    assert result.status is status
    assert result.applied_parameters == {"threshold": 0.5}
    assert result.processed_image is None
    assert result.error is None


def test_creates_skip_result_with_error() -> None:
    error = AttemptError(
        error_code="PROCESSING_ERROR",
        error_description="Image processing failed.",
    )

    result = AttemptResult(
        status=AttemptResultStatus.SKIP,
        applied_parameters={},
        error=error,
    )

    assert result.status is AttemptResultStatus.SKIP
    assert result.error is error


def test_rejects_invalid_status() -> None:
    with pytest.raises(ValueError, match="AttemptResultStatus"):
        AttemptResult(
            status="PASS",  # type: ignore[arg-type]
            applied_parameters={},
        )


def test_rejects_non_dictionary_applied_parameters() -> None:
    with pytest.raises(ValueError, match="dictionary"):
        AttemptResult(
            status=AttemptResultStatus.PASS,
            applied_parameters=[],  # type: ignore[arg-type]
        )


def test_rejects_non_string_parameter_keys() -> None:
    with pytest.raises(ValueError, match="keys must be strings"):
        AttemptResult(
            status=AttemptResultStatus.PASS,
            applied_parameters={1: "value"},  # type: ignore[dict-item]
        )


def test_rejects_skip_without_error() -> None:
    with pytest.raises(ValueError, match="error is required"):
        AttemptResult(
            status=AttemptResultStatus.SKIP,
            applied_parameters={},
        )


@pytest.mark.parametrize(
    "status",
    [
        AttemptResultStatus.PASS,
        AttemptResultStatus.FAIL,
    ],
)
def test_rejects_error_for_non_skip_status(
    status: AttemptResultStatus,
) -> None:
    error = AttemptError(
        error_code="PROCESSING_ERROR",
        error_description="Image processing failed.",
    )

    with pytest.raises(ValueError, match="only allowed"):
        AttemptResult(
            status=status,
            applied_parameters={},
            error=error,
        )


def test_rejects_invalid_error_type() -> None:
    with pytest.raises(ValueError, match="AttemptError"):
        AttemptResult(
            status=AttemptResultStatus.SKIP,
            applied_parameters={},
            error="error",  # type: ignore[arg-type]
        )


def test_applied_parameters_are_copied_on_creation() -> None:
    parameters = {
        "threshold": 0.5,
        "options": {"mode": "strict"},
    }

    result = AttemptResult(
        status=AttemptResultStatus.PASS,
        applied_parameters=parameters,
    )

    parameters["threshold"] = 0.9
    parameters["options"]["mode"] = "relaxed"

    assert result.applied_parameters == {
        "threshold": 0.5,
        "options": {"mode": "strict"},
    }


def test_applied_parameters_property_returns_a_copy() -> None:
    result = AttemptResult(
        status=AttemptResultStatus.PASS,
        applied_parameters={"options": {"mode": "strict"}},
    )

    parameters = result.applied_parameters
    parameters["options"]["mode"] = "relaxed"

    assert result.applied_parameters == {
        "options": {"mode": "strict"},
    }


def test_result_is_immutable() -> None:
    result = AttemptResult(
        status=AttemptResultStatus.PASS,
        applied_parameters={},
    )

    with pytest.raises(AttributeError):
        result.status = AttemptResultStatus.FAIL  # type: ignore[misc]
