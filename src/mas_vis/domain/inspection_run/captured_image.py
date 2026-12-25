
"""Captured image domain model."""

from __future__ import annotations

import re
from datetime import datetime

from mas_vis.domain.common import as_utc, utc_now


class CapturedImage:
    """Immutable metadata and storage reference for a captured image."""

    __slots__ = (
        "_width",
        "_height",
        "_channels",
        "_dtype",
        "_image_checksum",
        "_image_path",
        "_captured_at",
    )

    def __init__(
        self,
        *,
        width: int,
        height: int,
        channels: int,
        dtype: str,
        image_checksum: str,
        image_path: str,
        captured_at: datetime | None = None,
    ) -> None:
        self._validate_dimensions(width=width, height=height, channels=channels)
        self._validate_text(dtype, "dtype")
        self._validate_text(image_checksum, "image_checksum")
        self._validate_relative_path(image_path)

        self._width = width
        self._height = height
        self._channels = channels
        self._dtype = dtype.strip()
        self._image_checksum = image_checksum.strip()
        self._image_path = image_path.strip()
        self._captured_at = (
            as_utc(captured_at) if captured_at is not None else utc_now()
        )

    @property
    def width(self) -> int:
        return self._width

    @property
    def height(self) -> int:
        return self._height

    @property
    def channels(self) -> int:
        return self._channels

    @property
    def dtype(self) -> str:
        return self._dtype

    @property
    def image_checksum(self) -> str:
        return self._image_checksum

    @property
    def image_path(self) -> str:
        return self._image_path

    @property
    def captured_at(self) -> datetime:
        return self._captured_at

    @staticmethod
    def _validate_dimensions(
        *,
        width: int,
        height: int,
        channels: int,
    ) -> None:
        for name, value in (
            ("width", width),
            ("height", height),
            ("channels", channels),
        ):
            if isinstance(value, bool) or not isinstance(value, int) or value <= 0:
                raise ValueError(f"{name} must be a positive integer.")

    @staticmethod
    def _validate_text(value: str, name: str) -> None:
        if not isinstance(value, str) or not value.strip():
            raise ValueError(f"{name} must be a non-empty string.")

    @staticmethod
    def _validate_relative_path(path: str) -> None:
        if not isinstance(path, str) or not path.strip():
            raise ValueError("image_path must be a non-empty relative path.")

        normalized = path.strip().replace("\\", "/")

        if (
            normalized.startswith("/")
            or re.match(r"^[A-Za-z]:", normalized)
            or any(part == ".." for part in normalized.split("/"))
        ):
            raise ValueError("image_path must be relative.")
