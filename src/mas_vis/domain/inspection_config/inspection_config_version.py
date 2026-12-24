
"""InspectionConfigVersion domain model."""

from datetime import datetime

from mas_vis.domain.common import Identifier, as_utc, new_id


class InspectionConfigVersion:
    """An immutable published snapshot of an InspectionConfig."""

    __slots__ = (
        "_id",
        "_inspection_config_id",
        "_version_number",
        "_published_at",
    )

    def __init__(
        self,
        inspection_config_id: Identifier,
        version_number: int,
        published_at: datetime,
        *,
        id: Identifier | None = None,
    ) -> None:
        if isinstance(version_number, bool) or not isinstance(version_number, int):
            raise ValueError("Version number must be an integer.")

        self._id = id if id is not None else new_id()
        self._inspection_config_id = inspection_config_id
        self._version_number = version_number
        self._published_at = as_utc(published_at)

    @property
    def id(self) -> Identifier:
        return self._id

    @property
    def inspection_config_id(self) -> Identifier:
        return self._inspection_config_id

    @property
    def version_number(self) -> int:
        return self._version_number

    @property
    def published_at(self) -> datetime:
        return self._published_at
