"""ProductComponent domain model."""

from copy import deepcopy
from datetime import datetime

from mas_vis.domain.common import Identifier, as_utc, new_id, utc_now


class ProductComponent:
    """A physical component or position of a ProductVariant."""

    __slots__ = (
        "_id",
        "_product_variant_id",
        "_code",
        "_name",
        "_description",
        "_attributes",
        "_created_at",
        "_updated_at",
    )

    def __init__(
        self,
        product_variant_id: Identifier,
        code: str,
        name: str,
        description: str | None = None,
        attributes: dict[str, object] | None = None,
        *,
        id: Identifier | None = None,
        created_at: datetime | None = None,
        updated_at: datetime | None = None,
    ) -> None:
        normalized_code = code.strip()
        normalized_name = name.strip()

        if not normalized_code:
            raise ValueError("ProductComponent code cannot be empty.")
        if not normalized_name:
            raise ValueError("ProductComponent name cannot be empty.")

        self._id = id if id is not None else new_id()
        self._product_variant_id = product_variant_id
        self._code = normalized_code
        self._name = normalized_name
        self._description = description
        self._attributes = deepcopy(attributes) if attributes is not None else {}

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
    def product_variant_id(self) -> Identifier:
        return self._product_variant_id

    @property
    def code(self) -> str:
        return self._code

    @property
    def name(self) -> str:
        return self._name

    @property
    def description(self) -> str | None:
        return self._description

    @property
    def attributes(self) -> dict[str, object]:
        return deepcopy(self._attributes)

    @property
    def created_at(self) -> datetime:
        return self._created_at

    @property
    def updated_at(self) -> datetime:
        return self._updated_at

    def rename(self, name: str) -> None:
        normalized_name = name.strip()
        if not normalized_name:
            raise ValueError("ProductComponent name cannot be empty.")

        if normalized_name != self._name:
            self._name = normalized_name
            self._updated_at = utc_now()

    def update_description(self, description: str | None) -> None:
        if description != self._description:
            self._description = description
            self._updated_at = utc_now()

    def update_attributes(self, attributes: dict[str, object]) -> None:
        new_attributes = deepcopy(attributes)

        if new_attributes != self._attributes:
            self._attributes = new_attributes
            self._updated_at = utc_now()