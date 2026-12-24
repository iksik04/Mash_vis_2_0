from __future__ import annotations

from copy import deepcopy
from typing import Any

from mas_vis.domain.common import Identifier, new_id
from mas_vis.domain.validation_protocol.additional_filter import AdditionalFilter
from mas_vis.domain.validation_protocol.filter_override import FilterOverride


class ValidationAttempt:
    __slots__ = (
        "_attempt_id",
        "_check_parameter_overrides",
        "_filter_overrides",
        "_additional_filters",
    )

    def __init__(
        self,
        check_parameter_overrides: dict[str, Any] | None = None,
        filter_overrides: list[FilterOverride] | None = None,
        additional_filters: list[AdditionalFilter] | None = None,
        *,
        attempt_id: Identifier | None = None,
    ) -> None:
        self._attempt_id = attempt_id if attempt_id is not None else new_id()
        self._check_parameter_overrides = self._copy_parameters(
            check_parameter_overrides
        )
        self._filter_overrides = self._copy_filter_overrides(filter_overrides)
        self._additional_filters = self._copy_additional_filters(additional_filters)

        self._validate_unique_filter_overrides()
        self._validate_unique_additional_filters()

    @property
    def attempt_id(self) -> Identifier:
        return self._attempt_id

    @property
    def check_parameter_overrides(self) -> dict[str, Any] | None:
        if self._check_parameter_overrides is None:
            return None
        return deepcopy(self._check_parameter_overrides)

    @property
    def filter_overrides(self) -> tuple[FilterOverride, ...]:
        return tuple(self._filter_overrides)

    @property
    def additional_filters(self) -> tuple[AdditionalFilter, ...]:
        return tuple(self._additional_filters)

    @staticmethod
    def _copy_parameters(
        parameters: dict[str, Any] | None,
    ) -> dict[str, Any] | None:
        if parameters is None:
            return None
        if not isinstance(parameters, dict):
            raise ValueError("check_parameter_overrides must be a dictionary")
        return deepcopy(parameters)

    @staticmethod
    def _copy_filter_overrides(
        filter_overrides: list[FilterOverride] | None,
    ) -> list[FilterOverride]:
        if filter_overrides is None:
            return []
        if not isinstance(filter_overrides, list):
            raise ValueError("filter_overrides must be a list")
        if not all(isinstance(item, FilterOverride) for item in filter_overrides):
            raise ValueError("all items must be FilterOverride instances")
        return list(filter_overrides)

    @staticmethod
    def _copy_additional_filters(
        additional_filters: list[AdditionalFilter] | None,
    ) -> list[AdditionalFilter]:
        if additional_filters is None:
            return []
        if not isinstance(additional_filters, list):
            raise ValueError("additional_filters must be a list")
        if not all(isinstance(item, AdditionalFilter) for item in additional_filters):
            raise ValueError("all items must be AdditionalFilter instances")
        return list(additional_filters)

    def _validate_unique_filter_overrides(self) -> None:
        identifiers = [
            item.filter_instance_id for item in self._filter_overrides
        ]
        if len(identifiers) != len(set(identifiers)):
            raise ValueError("filter overrides must have unique filter_instance_id")

    def _validate_unique_additional_filters(self) -> None:
        identifiers = [
            item.filter_instance.instance_id for item in self._additional_filters
        ]
        if len(identifiers) != len(set(identifiers)):
            raise ValueError("additional filters must have unique instance_id")

    def set_check_parameter_overrides(
        self,
        parameters: dict[str, Any] | None,
    ) -> None:
        self._check_parameter_overrides = self._copy_parameters(parameters)

    def add_filter_override(self, filter_override: FilterOverride) -> None:
        if not isinstance(filter_override, FilterOverride):
            raise ValueError("filter_override must be a FilterOverride")
        if any(
            item.filter_instance_id == filter_override.filter_instance_id
            for item in self._filter_overrides
        ):
            raise ValueError("filter override already exists")
        self._filter_overrides.append(filter_override)

    def remove_filter_override(self, filter_instance_id: Identifier) -> None:
        for index, item in enumerate(self._filter_overrides):
            if item.filter_instance_id == filter_instance_id:
                del self._filter_overrides[index]
                return
        raise KeyError(filter_instance_id)

    def get_filter_override(
        self,
        filter_instance_id: Identifier,
    ) -> FilterOverride:
        for item in self._filter_overrides:
            if item.filter_instance_id == filter_instance_id:
                return item
        raise KeyError(filter_instance_id)

    def add_additional_filter(self, additional_filter: AdditionalFilter) -> None:
        if not isinstance(additional_filter, AdditionalFilter):
            raise ValueError("additional_filter must be an AdditionalFilter")

        instance_id = additional_filter.filter_instance.instance_id
        if any(
            item.filter_instance.instance_id == instance_id
            for item in self._additional_filters
        ):
            raise ValueError("additional filter already exists")
        self._additional_filters.append(additional_filter)

    def remove_additional_filter(self, instance_id: Identifier) -> None:
        for index, item in enumerate(self._additional_filters):
            if item.filter_instance.instance_id == instance_id:
                del self._additional_filters[index]
                return
        raise KeyError(instance_id)

    def get_additional_filter(self, instance_id: Identifier) -> AdditionalFilter:
        for item in self._additional_filters:
            if item.filter_instance.instance_id == instance_id:
                return item
        raise KeyError(instance_id)