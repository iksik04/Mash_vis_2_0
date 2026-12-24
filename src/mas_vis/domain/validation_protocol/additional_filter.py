
from __future__ import annotations

from mas_vis.domain.validation_protocol.filter_instance import FilterInstance


class AdditionalFilter:
    __slots__ = ("_filter_instance", "_insert_position")

    def __init__(
        self,
        filter_instance: FilterInstance,
        insert_position: int,
    ) -> None:
        self._filter_instance = self._validate_filter_instance(filter_instance)
        self._insert_position = self._validate_insert_position(insert_position)

    @property
    def filter_instance(self) -> FilterInstance:
        return self._filter_instance

    @property
    def insert_position(self) -> int:
        return self._insert_position

    @staticmethod
    def _validate_filter_instance(
        filter_instance: FilterInstance,
    ) -> FilterInstance:
        if not isinstance(filter_instance, FilterInstance):
            raise ValueError("filter_instance must be a FilterInstance")
        return filter_instance

    @staticmethod
    def _validate_insert_position(insert_position: int) -> int:
        if isinstance(insert_position, bool) or not isinstance(insert_position, int):
            raise ValueError("insert_position must be an integer")
        if insert_position < 0:
            raise ValueError("insert_position must not be negative")
        return insert_position

    def set_insert_position(self, insert_position: int) -> None:
        self._insert_position = self._validate_insert_position(insert_position)
