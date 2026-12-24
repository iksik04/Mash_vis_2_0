from __future__ import annotations

import re
from enum import StrEnum
from math import isfinite


class ProcessingStatus(StrEnum):
    """State of ReferenceImage processing."""

    NOT_PROCESSED = "NOT_PROCESSED"
    SUCCEEDED = "SUCCEEDED"
    FAILED = "FAILED"


class ReferenceImage:
    """Reference image metadata and processing state.

    Image arrays are stored externally. This model contains only metadata
    and relative paths to the corresponding files.
    """

    __slots__ = (
        "_width",
        "_height",
        "_channels",
        "_dtype",
        "_image_checksum",
        "_source_image_path",
        "_bin_threshold",
        "_min_ext_contour_len",
        "_binary_image_shape",
        "_binary_image_dtype",
        "_binary_image_path",
        "_contour_shape",
        "_contour_dtype",
        "_contour_checksum",
        "_contour_path",
        "_center",
        "_processing_status",
        "_is_valid",
    )

    def __init__(
        self,
        *,
        width: int,
        height: int,
        channels: int,
        dtype: str,
        image_checksum: str,
        source_image_path: str,
        bin_threshold: int,
        min_ext_contour_len: int,
    ) -> None:
        self._validate_source(
            width=width,
            height=height,
            channels=channels,
            dtype=dtype,
            image_checksum=image_checksum,
            source_image_path=source_image_path,
        )
        self._validate_processing_parameters(
            bin_threshold=bin_threshold,
            min_ext_contour_len=min_ext_contour_len,
        )

        self._width = width
        self._height = height
        self._channels = channels
        self._dtype = dtype
        self._image_checksum = image_checksum.strip()
        self._source_image_path = source_image_path.strip()

        self._bin_threshold = bin_threshold
        self._min_ext_contour_len = min_ext_contour_len

        self._clear_results()
        self._processing_status = ProcessingStatus.NOT_PROCESSED
        self._is_valid = False

    # ------------------------------------------------------------------
    # Read-only properties
    # ------------------------------------------------------------------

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
    def source_image_path(self) -> str:
        return self._source_image_path

    @property
    def bin_threshold(self) -> int:
        return self._bin_threshold

    @property
    def min_ext_contour_len(self) -> int:
        return self._min_ext_contour_len

    @property
    def binary_image_shape(self) -> tuple[int, int] | None:
        return self._binary_image_shape

    @property
    def binary_image_dtype(self) -> str | None:
        return self._binary_image_dtype

    @property
    def binary_image_path(self) -> str | None:
        return self._binary_image_path

    @property
    def contour_shape(self) -> tuple[int, int] | None:
        return self._contour_shape

    @property
    def contour_dtype(self) -> str | None:
        return self._contour_dtype

    @property
    def contour_checksum(self) -> str | None:
        return self._contour_checksum

    @property
    def contour_path(self) -> str | None:
        return self._contour_path

    @property
    def center(self) -> tuple[float, float] | None:
        return self._center

    @property
    def processing_status(self) -> ProcessingStatus:
        return self._processing_status

    @property
    def is_valid(self) -> bool:
        return self._is_valid

    # ------------------------------------------------------------------
    # Source and processing parameters
    # ------------------------------------------------------------------

    def update_source(
        self,
        *,
        width: int,
        height: int,
        channels: int,
        dtype: str,
        image_checksum: str,
        source_image_path: str,
    ) -> None:
        """Replace source image metadata and invalidate previous results."""

        self._validate_source(
            width=width,
            height=height,
            channels=channels,
            dtype=dtype,
            image_checksum=image_checksum,
            source_image_path=source_image_path,
        )

        self._width = width
        self._height = height
        self._channels = channels
        self._dtype = dtype
        self._image_checksum = image_checksum.strip()
        self._source_image_path = source_image_path.strip()

        self._reset_processing()

    def update_processing_parameters(
        self,
        *,
        bin_threshold: int | None = None,
        min_ext_contour_len: int | None = None,
    ) -> None:
        """Update processing parameters.

        Results are reset only if at least one parameter actually changes.
        """

        new_threshold = (
            self._bin_threshold
            if bin_threshold is None
            else bin_threshold
        )
        new_min_contour_len = (
            self._min_ext_contour_len
            if min_ext_contour_len is None
            else min_ext_contour_len
        )

        self._validate_processing_parameters(
            bin_threshold=new_threshold,
            min_ext_contour_len=new_min_contour_len,
        )

        if (
            new_threshold == self._bin_threshold
            and new_min_contour_len == self._min_ext_contour_len
        ):
            return

        self._bin_threshold = new_threshold
        self._min_ext_contour_len = new_min_contour_len

        self._reset_processing()

    # ------------------------------------------------------------------
    # Processing results
    # ------------------------------------------------------------------

    def set_processing_results(
        self,
        *,
        processing_status: ProcessingStatus,
        binary_image_shape: tuple[int, int] | None = None,
        binary_image_dtype: str | None = None,
        binary_image_path: str | None = None,
        contour_shape: tuple[int, int] | None = None,
        contour_dtype: str | None = None,
        contour_checksum: str | None = None,
        contour_path: str | None = None,
        center: tuple[float, float] | None = None,
    ) -> None:
        """Register metadata of processing results."""

        if not isinstance(processing_status, ProcessingStatus):
            raise ValueError("Invalid processing status.")

        self._validate_binary_image(
            shape=binary_image_shape,
            dtype=binary_image_dtype,
            path=binary_image_path,
        )
        self._validate_contour(
            shape=contour_shape,
            dtype=contour_dtype,
            checksum=contour_checksum,
            path=contour_path,
        )
        self._validate_center(center)

        has_contour = contour_shape is not None

        if processing_status == ProcessingStatus.NOT_PROCESSED:
            raise ValueError(
                "NOT_PROCESSED cannot be used when registering results."
            )

        if processing_status == ProcessingStatus.SUCCEEDED:
            if (
                binary_image_shape is None
                or not has_contour
                or center is None
            ):
                raise ValueError(
                    "Successful processing requires a binary image, "
                    "contour and center."
                )

        if processing_status == ProcessingStatus.FAILED:
            if has_contour or center is not None:
                raise ValueError(
                    "Failed processing cannot contain a contour or center."
                )

        self._binary_image_shape = binary_image_shape
        self._binary_image_dtype = binary_image_dtype
        self._binary_image_path = (
            binary_image_path.strip()
            if binary_image_path is not None
            else None
        )

        self._contour_shape = contour_shape
        self._contour_dtype = contour_dtype
        self._contour_checksum = (
            contour_checksum.strip()
            if contour_checksum is not None
            else None
        )
        self._contour_path = (
            contour_path.strip()
            if contour_path is not None
            else None
        )

        self._center = center
        self._processing_status = processing_status
        self._is_valid = processing_status == ProcessingStatus.SUCCEEDED

    def clear_processing_results(self) -> None:
        """Clear processing results and reset processing state."""

        self._reset_processing()

    def compare_processing_results(
        self,
        *,
        processing_status: ProcessingStatus,
        center_tolerance: float,
        binary_image_shape: tuple[int, int] | None = None,
        binary_image_dtype: str | None = None,
        contour_shape: tuple[int, int] | None = None,
        contour_dtype: str | None = None,
        contour_checksum: str | None = None,
        center: tuple[float, float] | None = None,
    ) -> bool:
        """Compare new processing metadata with stored results.

        File paths are deliberately excluded from comparison because
        they describe storage locations, not processing output.

        Returns True if the metadata matches within center_tolerance.
        This method does not modify the model.
        """

        if not isinstance(processing_status, ProcessingStatus):
            raise ValueError("Invalid processing status.")

        if (
            isinstance(center_tolerance, bool)
            or not isinstance(center_tolerance, (int, float))
            or not isfinite(center_tolerance)
            or center_tolerance < 0
        ):
            raise ValueError("center_tolerance must be non-negative.")

        self._validate_binary_image(
            shape=binary_image_shape,
            dtype=binary_image_dtype,
            path=None,
            validate_path=False,
        )
        self._validate_contour(
            shape=contour_shape,
            dtype=contour_dtype,
            checksum=contour_checksum,
            path=None,
            validate_path=False,
        )
        self._validate_center(center)

        if processing_status != self._processing_status:
            return False

        if binary_image_shape != self._binary_image_shape:
            return False

        if binary_image_dtype != self._binary_image_dtype:
            return False

        if contour_shape != self._contour_shape:
            return False

        if contour_dtype != self._contour_dtype:
            return False

        if contour_checksum != self._contour_checksum:
            return False

        if center is None or self._center is None:
            return center is None and self._center is None

        tolerance = float(center_tolerance)

        return (
            abs(center[0] - self._center[0]) <= tolerance
            and abs(center[1] - self._center[1]) <= tolerance
        )

    # ------------------------------------------------------------------
    # Validation helpers
    # ------------------------------------------------------------------

    @staticmethod
    def _validate_source(
        *,
        width: int,
        height: int,
        channels: int,
        dtype: str,
        image_checksum: str,
        source_image_path: str,
    ) -> None:
        if isinstance(width, bool) or not isinstance(width, int) or width <= 0:
            raise ValueError("width must be a positive integer.")

        if isinstance(height, bool) or not isinstance(height, int) or height <= 0:
            raise ValueError("height must be a positive integer.")

        if channels != 3:
            raise ValueError("channels must be equal to 3.")

        if dtype != "uint8":
            raise ValueError("dtype must be 'uint8'.")

        if not isinstance(image_checksum, str) or not image_checksum.strip():
            raise ValueError("image_checksum must be a non-empty string.")

        ReferenceImage._validate_relative_path(source_image_path)

    @staticmethod
    def _validate_processing_parameters(
        *,
        bin_threshold: int,
        min_ext_contour_len: int,
    ) -> None:
        if (
            isinstance(bin_threshold, bool)
            or not isinstance(bin_threshold, int)
            or not 0 <= bin_threshold <= 255
        ):
            raise ValueError("bin_threshold must be an integer in range 0..255.")

        if (
            isinstance(min_ext_contour_len, bool)
            or not isinstance(min_ext_contour_len, int)
            or min_ext_contour_len <= 0
        ):
            raise ValueError("min_ext_contour_len must be a positive integer.")

    @staticmethod
    def _validate_relative_path(path: str | None) -> None:
        if not isinstance(path, str) or not path.strip():
            raise ValueError("File path must be a non-empty string.")

        normalized = path.strip().replace("\\", "/")

        if (
            normalized.startswith("/")
            or re.match(r"^[A-Za-z]:", normalized)
            or any(part == ".." for part in normalized.split("/"))
        ):
            raise ValueError("File path must be relative.")

    def _validate_binary_image(
        self,
        *,
        shape: tuple[int, int] | None,
        dtype: str | None,
        path: str | None,
        validate_path: bool = True,
    ) -> None:
        if shape is None and dtype is None and path is None:
            return

        if shape is None or dtype is None:
            raise ValueError(
                "Binary image shape and dtype must be provided together."
            )

        if validate_path and path is None:
            raise ValueError("Binary image path is required.")

        if (
            not isinstance(shape, tuple)
            or len(shape) != 2
            or any(
                isinstance(value, bool)
                or not isinstance(value, int)
                or value <= 0
                for value in shape
            )
        ):
            raise ValueError("Invalid binary image shape.")

        if shape != (self._height, self._width):
            raise ValueError(
                "Binary image shape must match the source image dimensions."
            )

        if dtype != "uint8":
            raise ValueError("Binary image dtype must be 'uint8'.")

        if validate_path:
            self._validate_relative_path(path)

    def _validate_contour(
        self,
        *,
        shape: tuple[int, int] | None,
        dtype: str | None,
        checksum: str | None,
        path: str | None,
        validate_path: bool = True,
    ) -> None:
        if all(value is None for value in (shape, dtype, checksum, path)):
            return

        if shape is None or dtype is None or checksum is None:
            raise ValueError(
                "Contour shape, dtype and checksum must be provided together."
            )

        if validate_path and path is None:
            raise ValueError("Contour path is required.")

        if (
            not isinstance(shape, tuple)
            or len(shape) != 2
            or isinstance(shape[0], bool)
            or not isinstance(shape[0], int)
            or shape[0] <= 0
            or shape[1] != 2
        ):
            raise ValueError("Invalid contour shape. Expected (N, 2), N > 0.")

        if dtype != "int32":
            raise ValueError("Contour dtype must be 'int32'.")

        if not isinstance(checksum, str) or not checksum.strip():
            raise ValueError("contour_checksum must be a non-empty string.")

        if validate_path:
            self._validate_relative_path(path)

    @staticmethod
    def _validate_center(
        center: tuple[float, float] | None,
    ) -> None:
        if center is None:
            return

        if not isinstance(center, tuple) or len(center) != 2:
            raise ValueError("center must be a tuple of two coordinates.")

        if any(
            isinstance(value, bool)
            or not isinstance(value, (int, float))
            or not isfinite(value)
            for value in center
        ):
            raise ValueError("Center coordinates must be finite numbers.")

    # ------------------------------------------------------------------
    # Internal state management
    # ------------------------------------------------------------------

    def _clear_results(self) -> None:
        self._binary_image_shape = None
        self._binary_image_dtype = None
        self._binary_image_path = None

        self._contour_shape = None
        self._contour_dtype = None
        self._contour_checksum = None
        self._contour_path = None

        self._center = None

    def _reset_processing(self) -> None:
        self._clear_results()
        self._processing_status = ProcessingStatus.NOT_PROCESSED
        self._is_valid = False