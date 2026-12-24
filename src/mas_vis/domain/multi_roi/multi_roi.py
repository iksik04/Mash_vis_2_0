
from __future__ import annotations

from collections.abc import Iterable

from mas_vis.domain.common import Identifier, new_id
from mas_vis.domain.single_roi import SingleROI


class MultiROI:
    """A named group of SingleROI instances."""

    __slots__ = ("_id", "_name", "_rois")

    def __init__(
        self,
        name: str,
        rois: Iterable[SingleROI],
        *,
        id: Identifier | None = None,
    ) -> None:
        self._id = id if id is not None else new_id()
        self._name = self._validate_name(name)
        self._rois: dict[Identifier, SingleROI] = {}

        for roi in rois:
            self._add_roi(roi)

        if not self._rois:
            raise ValueError("MultiROI must contain at least one SingleROI")

    @property
    def id(self) -> Identifier:
        return self._id

    @property
    def name(self) -> str:
        return self._name

    @property
    def rois(self) -> tuple[SingleROI, ...]:
        return tuple(self._rois.values())

    @staticmethod
    def _validate_name(name: str) -> str:
        if not isinstance(name, str):
            raise ValueError("name must be a string")

        normalized = name.strip()
        if not normalized:
            raise ValueError("name must not be empty")

        return normalized

    def _add_roi(self, roi: SingleROI) -> None:
        if not isinstance(roi, SingleROI):
            raise ValueError("roi must be a SingleROI instance")

        if roi.id in self._rois:
            raise ValueError(f"ROI with id {roi.id} already exists")

        if any(existing.name == roi.name for existing in self._rois.values()):
            raise ValueError(f"ROI with name {roi.name!r} already exists")

        self._rois[roi.id] = roi

    def rename(self, name: str) -> None:
        self._name = self._validate_name(name)

    def add_roi(self, roi: SingleROI) -> None:
        """Add a ROI while preserving group invariants."""
        self._add_roi(roi)

    def remove_roi(self, roi_id: Identifier) -> SingleROI:
        """Remove a ROI, keeping the group non-empty."""
        if roi_id not in self._rois:
            raise KeyError(f"ROI with id {roi_id} does not exist")

        if len(self._rois) == 1:
            raise ValueError(
                "Cannot remove the last ROI; the parent must remove the group"
            )

        return self._rois.pop(roi_id)

    def get_roi(self, roi_id: Identifier) -> SingleROI:
        """Return a ROI by its identifier."""
        try:
            return self._rois[roi_id]
        except KeyError:
            raise KeyError(f"ROI with id {roi_id} does not exist") from None

    def rename_roi(self, roi_id: Identifier, name: str) -> None:
        """Rename a ROI while preserving name uniqueness within the group."""
        roi = self.get_roi(roi_id)
        if not isinstance(name, str) or not name.strip():
            raise ValueError("name must be a non-empty string")

        normalized = name.strip()

        if any(
            existing.id != roi_id and existing.name == normalized
            for existing in self._rois.values()
        ):
            raise ValueError(f"ROI with name {normalized!r} already exists")

        roi.rename(normalized)
