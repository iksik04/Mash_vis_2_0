
from __future__ import annotations

from copy import deepcopy
from typing import Any

from mas_vis.domain.common import Identifier, new_id


class FilterInstance:
    __slots__ = ("_instance_id", "_type_id", "_enabled", "_parameters")

    def __init__(
        self,
        type_id: str,
        parameters: dict[str, Any] | None = None,
        enabled: bool = True,
        *,
        instance_id: Identifier | None = None,
    ) -> None:
        self._instance_id = instance_id if instance_id is not None else new_id()
        self._type_id = self._validate_type_id(type_id)
        self._enabled = self._validate_enabled(enabled)
        self._parameters = self._copy_parameters(parameters)

    @property
    def instance_id(self) -> Identifier:
        return self._instance_id

    @property
    def type_id(self) -> str:
        return self._type_id

    @property
    def enabled(self) -> bool:
        return self._enabled

    @property
    def parameters(self) -> dict[str, Any]:
        return deepcopy(self._parameters)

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
    def _copy_parameters(
        parameters: dict[str, Any] | None,
    ) -> dict[str, Any]:
        if parameters is None:
            return {}

        if not isinstance(parameters, dict):
            raise ValueError("parameters must be a dictionary")

        return deepcopy(parameters)

    def set_enabled(self, enabled: bool) -> None:
        self._enabled = self._validate_enabled(enabled)

    def update_parameters(self, parameters: dict[str, Any]) -> None:
        self._parameters = self._copy_parameters(parameters)
