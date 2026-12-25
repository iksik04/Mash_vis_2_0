
"""Tests for the AttemptError domain model."""

import pytest

from mas_vis.domain.inspection_run import AttemptError


def test_attempt_error_creation() -> None:
    error = AttemptError(
        error_code="FILTER_ERROR",
        error_description="Filter execution failed.",
    )

    assert error.error_code == "FILTER_ERROR"
    assert error.error_description == "Filter execution failed."


def test_attempt_error_strips_text() -> None:
    error = AttemptError(
        error_code=" FILTER_ERROR ",
        error_description=" Filter execution failed. ",
    )

    assert error.error_code == "FILTER_ERROR"
    assert error.error_description == "Filter execution failed."


@pytest.mark.parametrize(
    ("error_code", "error_description"),
    [
        ("", "Description"),
        ("   ", "Description"),
        ("ERROR", ""),
        ("ERROR", "   "),
    ],
)
def test_attempt_error_rejects_empty_fields(
    error_code: str,
    error_description: str,
) -> None:
    with pytest.raises(ValueError):
        AttemptError(
            error_code=error_code,
            error_description=error_description,
        )


def test_attempt_error_fields_are_read_only() -> None:
    error = AttemptError(
        error_code="ERROR",
        error_description="Failure",
    )

    with pytest.raises(AttributeError):
        error.error_code = "ANOTHER_ERROR"  # type: ignore[misc]

    with pytest.raises(AttributeError):
        error.error_description = "Another failure"  # type: ignore[misc]
