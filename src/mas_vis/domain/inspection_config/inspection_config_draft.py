
"""InspectionConfigDraft domain model."""

from datetime import datetime

from mas_vis.domain.common import Identifier, as_utc, new_id, utc_now


class InspectionConfigDraft:
    """The current editable state of an InspectionConfig."""

    __slots__ = (
        "_id",
        "_inspection_config_id",
        "_base_version_id",
        "_created_at",
        "_updated_at",
    )

    def __init__(
        self,
        inspection_config_id: Identifier,
        base_version_id: Identifier | None = None,
        *,
        id: Identifier | None = None,
        created_at: datetime | None = None,
        updated_at: datetime | None = None,
    ) -> None:
        self._id = id if id is not None else new_id()
        self._inspection_config_id = inspection_config_id
        self._base_version_id = base_version_id

        self._created_at = as_utc(
            created_at if created_at is not None else utc_now()
        )
        self._updated_at = as_utc(
            updated_at if updated_at is not None else self._created_at
        )

    @property
    def id(self) -> Identifier:
        return self._id

    @property
    def inspection_config_id(self) -> Identifier:
        return self._inspection_config_id

    @property
    def base_version_id(self) -> Identifier | None:
        return self._base_version_id

    @property
    def created_at(self) -> datetime:
        return self._created_at

    @property
    def updated_at(self) -> datetime:
        return self._updated_at
