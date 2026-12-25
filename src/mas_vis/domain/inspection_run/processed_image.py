
"""Processed image domain model."""

import re


class ProcessedImage:
    """Metadata and relative path of a processed image."""

    __slots__ = (
        "_width",
        "_height",
        "_channels",
        "_dtype",
        "_image_path",
    )

    def __init__(
        self,
        *,
        width: int,
        height: int,
        channels: int,
        dtype: str,
        image_path: str,
    ) -> None:
        self._validate_dimensions(
            width=width,
            height=height,
            channels=channels,
        )
        self._validate_dtype(dtype)
        self._validate_path(image_path)

        self._width = width
        self._height = height
        self._channels = channels
        self._dtype = dtype.strip()
        self._image_path = image_path.strip()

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
    def image_path(self) -> str:
        return self._image_path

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
            if (
                isinstance(value, bool)
                or not isinstance(value, int)
                or value <= 0
            ):
                raise ValueError(f"{name} must be a positive integer.")

    @staticmethod
    def _validate_dtype(dtype: str) -> None:
        if not isinstance(dtype, str) or not dtype.strip():
            raise ValueError("dtype must be a non-empty string.")

    @staticmethod
    def _validate_path(path: str) -> None:
        if not isinstance(path, str) or not path.strip():
            raise ValueError("image_path must be a non-empty string.")

        normalized = path.strip().replace("\\", "/")

        if (
            normalized.startswith("/")
            or re.match(r"^[A-Za-z]:", normalized)
            or any(part == ".." for part in normalized.split("/"))
        ):
            raise ValueError("image_path must be a relative path.")
