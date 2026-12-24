from __future__ import annotations

from collections.abc import Sequence
from copy import deepcopy
from typing import Any

from mas_vis.domain.common import Identifier, new_id
from mas_vis.domain.validation_protocol.validation_attempt import (
    ValidationAttempt,
)


class CheckRule:
    __slots__ = (
        "_rule_id",
        "_type_id",
        "_enabled",
        "_parameters",
        "_attempts",
    )

    def __init__(
        self,
        type_id: str,
        parameters: dict[str, Any] | None = None,
        enabled: bool = True,
        attempts: Sequence[ValidationAttempt] | None = None,
        *,
        rule_id: Identifier | None = None,
    ) -> None:
        self._rule_id = rule_id if rule_id is not None else new_id()
        self._type_id = self._validate_type_id(type_id)
        self._enabled = self._validate_enabled(enabled)
        self._parameters = self._copy_parameters(parameters)
        self._attempts = self._validate_attempts(attempts)

    @property
    def rule_id(self) -> Identifier:
        return self._rule_id

    @property
    def type_id(self) -> str:
        return self._type_id

    @property
    def enabled(self) -> bool:
        return self._enabled

    @property
    def parameters(self) -> dict[str, Any]:
        return deepcopy(self._parameters)

    @property
    def attempts(self) -> tuple[ValidationAttempt, ...]:
        return tuple(self._attempts)

    @staticmethod
    def _validate_type_id(type_id: str) -> str:
        if not isinstance(type_id, str):
            raise ValueError("type_id must be a string")
        normalized = type_id.strip()
        if not normalized:
            raise ValueError("type_id must not be empty")
        return normalized

    @staticmethod
    def _validate_enabled(enabled: bool) -> bool:
        if not isinstance(enabled, bool):
            raise ValueError("enabled must be a boolean")
        return enabled

    @staticmethod
    def _copy_parameters(parameters: dict[str, Any] | None) -> dict[str, Any]:
        if parameters is None:
            return {}
        if not isinstance(parameters, dict):
            raise ValueError("parameters must be a dictionary")
        return deepcopy(parameters)

    @staticmethod
    def _validate_attempts(
        attempts: Sequence[ValidationAttempt] | None,
    ) -> list[ValidationAttempt]:
        if attempts is None:
            return []

        if isinstance(attempts, (str, bytes)):
            raise ValueError("attempts must be a sequence of ValidationAttempt")

        result = list(attempts)

        if not all(isinstance(item, ValidationAttempt) for item in result):
            raise ValueError("all items must be ValidationAttempt instances")

        attempt_ids = [attempt.attempt_id for attempt in result]
        if len(attempt_ids) != len(set(attempt_ids)):
            raise ValueError("attempt IDs must be unique")

        return result

    def set_enabled(self, enabled: bool) -> None:
        self._enabled = self._validate_enabled(enabled)

    def update_parameters(self, parameters: dict[str, Any]) -> None:
        self._parameters = self._copy_parameters(parameters)

    def add_attempt(self, attempt: ValidationAttempt) -> None:
        if not isinstance(attempt, ValidationAttempt):
            raise ValueError("attempt must be a ValidationAttempt")
        if any(
            item.attempt_id == attempt.attempt_id
            for item in self._attempts
        ):
            raise ValueError("attempt already exists")
        self._attempts.append(attempt)

    def remove_attempt(self, attempt_id: Identifier) -> None:
        for index, attempt in enumerate(self._attempts):
            if attempt.attempt_id == attempt_id:
                del self._attempts[index]
                return
        raise ValueError(f"ValidationAttempt {attempt_id} not found")

    def get_attempt(self, attempt_id: Identifier) -> ValidationAttempt:
        for attempt in self._attempts:
            if attempt.attempt_id == attempt_id:
                return attempt
        raise ValueError(f"ValidationAttempt {attempt_id} not found")

    @staticmethod
    def _copy_attempts(
        attempts: Sequence[ValidationAttempt] | None,
    ) -> list[ValidationAttempt]:
        if attempts is None:
            return []
        if not isinstance(attempts, (list, tuple)):
            raise ValueError("attempts must be a list or tuple")
        if not all(isinstance(item, ValidationAttempt) for item in attempts):
            raise ValueError("all items must be ValidationAttempt instances")
        return list(attempts)