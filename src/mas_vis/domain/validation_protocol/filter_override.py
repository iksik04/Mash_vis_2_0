
from __future__ import annotations

from copy import deepcopy
from typing import Any

from mas_vis.domain.common import Identifier


class FilterOverride:
    __slots__ = ("_filter_instance_id", "_enabled", "_parameters")

    def __init__(
        self,
        filter_instance_id: Identifier,
        enabled: bool | None = None,
        parameters: dict[str, Any] | None = None,
    ) -> None:
        self._filter_instance_id = filter_instance_id
        self._enabled = self._validate_enabled(enabled)
        self._parameters = self._copy_parameters(parameters)

    @property
    def filter_instance_id(self) -> Identifier:
        return self._filter_instance_id

    @property
    def enabled(self) -> bool | None:
        return self._enabled

    @property
    def parameters(self) -> dict[str, Any] | None:
        if self._parameters is None:
            return None
        return deepcopy(self._parameters)

    @staticmethod
    def _validate_enabled(enabled: bool | None) -> bool | None:
        if enabled is not None and not isinstance(enabled, bool):
            raise ValueError("enabled must be a boolean or None")
        return enabled

    @staticmethod
    def _copy_parameters(
        parameters: dict[str, Any] | None,
    ) -> dict[str, Any] | None:
        if parameters is None:
            return None
        if not isinstance(parameters, dict):
            raise ValueError("parameters must be a dictionary or None")
        return deepcopy(parameters)

    def set_enabled(self, enabled: bool | None) -> None:
        self._enabled = self._validate_enabled(enabled)

    def set_parameters(self, parameters: dict[str, Any] | None) -> None:
        self._parameters = self._copy_parameters(parameters)
