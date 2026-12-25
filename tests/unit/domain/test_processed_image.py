
import pytest

from mas_vis.domain.inspection_run import ProcessedImage


def test_create_processed_image() -> None:
    image = ProcessedImage(
        width=640,
        height=480,
        channels=3,
        dtype="uint8",
        image_path="inspection/processed/image.npy",
    )

    assert image.width == 640
    assert image.height == 480
    assert image.channels == 3
    assert image.dtype == "uint8"
    assert image.image_path == "inspection/processed/image.npy"


def test_strips_string_fields() -> None:
    image = ProcessedImage(
        width=640,
        height=480,
        channels=3,
        dtype=" uint8 ",
        image_path=" inspection/image.npy ",
    )

    assert image.dtype == "uint8"
    assert image.image_path == "inspection/image.npy"


@pytest.mark.parametrize(
    ("field", "value"),
    [
        ("width", 0),
        ("width", -1),
        ("height", 0),
        ("height", -1),
        ("channels", 0),
        ("channels", -1),
        ("width", True),
        ("height", False),
        ("channels", True),
        ("width", 1.5),
    ],
)
def test_rejects_invalid_dimensions(
    field: str,
    value: object,
) -> None:
    parameters: dict[str, object] = {
        "width": 640,
        "height": 480,
        "channels": 3,
        "dtype": "uint8",
        "image_path": "inspection/image.npy",
    }
    parameters[field] = value

    with pytest.raises(ValueError):
        ProcessedImage(**parameters)  # type: ignore[arg-type]


@pytest.mark.parametrize("dtype", ["", " ", None, 123])
def test_rejects_invalid_dtype(dtype: object) -> None:
    with pytest.raises(ValueError):
        ProcessedImage(
            width=640,
            height=480,
            channels=3,
            dtype=dtype,  # type: ignore[arg-type]
            image_path="inspection/image.npy",
        )


@pytest.mark.parametrize(
    "path",
    [
        "",
        " ",
        None,
        "/inspection/image.npy",
        "C:\\inspection\\image.npy",
        "../image.npy",
        "inspection/../image.npy",
    ],
)
def test_rejects_invalid_image_path(path: object) -> None:
    with pytest.raises(ValueError):
        ProcessedImage(
            width=640,
            height=480,
            channels=3,
            dtype="uint8",
            image_path=path,  # type: ignore[arg-type]
        )


def test_properties_are_read_only() -> None:
    image = ProcessedImage(
        width=640,
        height=480,
        channels=3,
        dtype="uint8",
        image_path="inspection/image.npy",
    )

    with pytest.raises(AttributeError):
        image.width = 800  # type: ignore[misc]
