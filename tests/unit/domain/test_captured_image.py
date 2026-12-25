
"""Tests for the CapturedImage domain model."""

from datetime import UTC, datetime, timedelta, timezone

import pytest

from mas_vis.domain.inspection_run import CapturedImage


@pytest.fixture
def captured_image() -> CapturedImage:
    return CapturedImage(
        width=640,
        height=480,
        channels=3,
        dtype="uint8",
        image_checksum="image-checksum",
        image_path="inspection/captured_image.npy",
        captured_at=datetime(2026, 1, 1, tzinfo=UTC),
    )


def test_create_captured_image(captured_image: CapturedImage) -> None:
    assert captured_image.width == 640
    assert captured_image.height == 480
    assert captured_image.channels == 3
    assert captured_image.dtype == "uint8"
    assert captured_image.image_checksum == "image-checksum"
    assert captured_image.image_path == "inspection/captured_image.npy"
    assert captured_image.captured_at == datetime(2026, 1, 1, tzinfo=UTC)


def test_captured_at_defaults_to_utc() -> None:
    image = CapturedImage(
        width=640,
        height=480,
        channels=3,
        dtype="uint8",
        image_checksum="checksum",
        image_path="captured.npy",
    )

    assert image.captured_at.tzinfo == UTC


def test_captured_at_is_normalized_to_utc() -> None:
    captured_at = datetime(
        2026, 1, 1, 12, 0, tzinfo=timezone(timedelta(hours=3))
    )

    image = CapturedImage(
        width=640,
        height=480,
        channels=3,
        dtype="uint8",
        image_checksum="checksum",
        image_path="captured.npy",
        captured_at=captured_at,
    )

    assert image.captured_at == captured_at.astimezone(UTC)
    assert image.captured_at.tzinfo == UTC


def test_captured_image_rejects_naive_datetime() -> None:
    with pytest.raises(ValueError):
        CapturedImage(
            width=640,
            height=480,
            channels=3,
            dtype="uint8",
            image_checksum="checksum",
            image_path="captured.npy",
            captured_at=datetime(2026, 1, 1),
        )


@pytest.mark.parametrize(
    ("field", "value"),
    [
        ("width", 0),
        ("width", -1),
        ("height", 0),
        ("channels", 0),
        ("width", True),
        ("height", False),
        ("channels", True),
        ("dtype", ""),
        ("dtype", "   "),
        ("image_checksum", ""),
        ("image_checksum", "   "),
        ("image_path", ""),
        ("image_path", "   "),
        ("image_path", "../captured.npy"),
        ("image_path", "/absolute/captured.npy"),
        ("image_path", "C:\\captured.npy"),
    ],
)
def test_create_captured_image_rejects_invalid_values(
    field: str,
    value: object,
) -> None:
    arguments: dict[str, object] = {
        "width": 640,
        "height": 480,
        "channels": 3,
        "dtype": "uint8",
        "image_checksum": "checksum",
        "image_path": "captured.npy",
    }
    arguments[field] = value

    with pytest.raises(ValueError):
        CapturedImage(**arguments)


def test_captured_image_metadata_is_read_only(
    captured_image: CapturedImage,
) -> None:
    with pytest.raises(AttributeError):
        captured_image.width = 800  # type: ignore[misc]

    with pytest.raises(AttributeError):
        captured_image.image_path = "other.npy"  # type: ignore[misc]

    with pytest.raises(AttributeError):
        captured_image.captured_at = datetime.now(UTC)  # type: ignore[misc]


def test_captured_image_accepts_non_rgb_format() -> None:
    image = CapturedImage(
        width=640,
        height=480,
        channels=1,
        dtype="float32",
        image_checksum="checksum",
        image_path="captured.npy",
    )

    assert image.channels == 1
    assert image.dtype == "float32"
