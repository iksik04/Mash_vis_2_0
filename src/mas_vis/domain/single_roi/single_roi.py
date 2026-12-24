
from __future__ import annotations

import math

from mas_vis.domain.common import Identifier, new_id

type Point = tuple[float, float]


class SingleROI:
    """Rectangular region of interest defined relative to a reference image."""

    __slots__ = (
        "_id",
        "_name",
        "_offset_x",
        "_offset_y",
        "_width",
        "_height",
        "_rotation_angle",
    )

    def __init__(
        self,
        name: str,
        offset_x: float,
        offset_y: float,
        width: float,
        height: float,
        rotation_angle: float = 0.0,
        *,
        id: Identifier | None = None,
    ) -> None:
        self._id = id if id is not None else new_id()
        self._name = self._validate_name(name)

        self._offset_x = self._validate_finite(offset_x, "offset_x")
        self._offset_y = self._validate_finite(offset_y, "offset_y")
        self._width = self._validate_positive(width, "width")
        self._height = self._validate_positive(height, "height")
        self._rotation_angle = self._validate_finite(
            rotation_angle,
            "rotation_angle",
        )

    @staticmethod
    def _validate_name(value: str) -> str:
        if not isinstance(value, str):
            raise ValueError("name must be a string")

        result = value.strip()
        if not result:
            raise ValueError("name must not be empty")

        return result

    @staticmethod
    def _validate_finite(value: float, field_name: str) -> float:
        if not isinstance(value, (int, float)) or isinstance(value, bool):
            raise ValueError(f"{field_name} must be a number")

        result = float(value)
        if not math.isfinite(result):
            raise ValueError(f"{field_name} must be finite")

        return result

    @classmethod
    def _validate_positive(cls, value: float, field_name: str) -> float:
        result = cls._validate_finite(value, field_name)
        if result <= 0:
            raise ValueError(f"{field_name} must be greater than zero")

        return result

    @property
    def id(self) -> Identifier:
        return self._id

    @property
    def name(self) -> str:
        return self._name

    @property
    def offset_x(self) -> float:
        return self._offset_x

    @property
    def offset_y(self) -> float:
        return self._offset_y

    @property
    def width(self) -> float:
        return self._width

    @property
    def height(self) -> float:
        return self._height

    @property
    def rotation_angle(self) -> float:
        return self._rotation_angle

    def rename(self, name: str) -> None:
        self._name = self._validate_name(name)

    def update_geometry(
        self,
        offset_x: float,
        offset_y: float,
        width: float,
        height: float,
        rotation_angle: float,
    ) -> None:
        new_offset_x = self._validate_finite(offset_x, "offset_x")
        new_offset_y = self._validate_finite(offset_y, "offset_y")
        new_width = self._validate_positive(width, "width")
        new_height = self._validate_positive(height, "height")
        new_rotation_angle = self._validate_finite(
            rotation_angle,
            "rotation_angle",
        )

        self._offset_x = new_offset_x
        self._offset_y = new_offset_y
        self._width = new_width
        self._height = new_height
        self._rotation_angle = new_rotation_angle

    def get_corners(self, reference_center: Point) -> tuple[Point, ...]:
        """Return the four rotated corners in image coordinates."""

        if len(reference_center) != 2:
            raise ValueError("reference_center must contain exactly two coordinates")
        
        center_x = self._validate_finite(
            reference_center[0],
            "reference_center.x",
        ) + self._offset_x
        center_y = self._validate_finite(
            reference_center[1],
            "reference_center.y",
        ) + self._offset_y

        half_width = self._width / 2
        half_height = self._height / 2

        angle = math.radians(self._rotation_angle)
        cos_angle = math.cos(angle)
        sin_angle = math.sin(angle)

        local_corners = (
            (-half_width, -half_height),
            (half_width, -half_height),
            (half_width, half_height),
            (-half_width, half_height),
        )

        return tuple(
            (
                center_x + dx * cos_angle + dy * sin_angle,
                center_y - dx * sin_angle + dy * cos_angle,
            )
            for dx, dy in local_corners
        )

    def is_valid(
        self,
        image_width: int,
        image_height: int,
        reference_center: Point,
    ) -> bool:
        """Check whether all four corners lie within the image bounds."""
        if (
            not isinstance(image_width, int)
            or isinstance(image_width, bool)
            or image_width <= 0
            or not isinstance(image_height, int)
            or isinstance(image_height, bool)
            or image_height <= 0
        ):
            raise ValueError("Image dimensions must be positive integers")

        corners = self.get_corners(reference_center)

        return all(
            0 <= x <= image_width - 1
            and 0 <= y <= image_height - 1
            for x, y in corners
        )
