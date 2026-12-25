
"""Attempt error domain model."""


class AttemptError:
    """Immutable error information for a skipped validation attempt."""

    __slots__ = ("_error_code", "_error_description")

    def __init__(
        self,
        *,
        error_code: str,
        error_description: str,
    ) -> None:
        self._validate_text(error_code, "error_code")
        self._validate_text(error_description, "error_description")

        self._error_code = error_code.strip()
        self._error_description = error_description.strip()

    @property
    def error_code(self) -> str:
        return self._error_code

    @property
    def error_description(self) -> str:
        return self._error_description

    @staticmethod
    def _validate_text(value: str, name: str) -> None:
        if not isinstance(value, str) or not value.strip():
            raise ValueError(f"{name} must be a non-empty string.")
