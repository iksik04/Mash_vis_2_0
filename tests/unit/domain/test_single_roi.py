
import math
from uuid import uuid4

import pytest

from mas_vis.domain.single_roi import SingleROI


def make_roi(**overrides: object) -> SingleROI:
    values: dict[str, object] = {
        "name": "ROI 1",
        "offset_x": 10.0,
        "offset_y": 20.0,
        "width": 40.0,
        "height": 20.0,
    }
    values.update(overrides)
    return SingleROI(**values)  # type: ignore[arg-type]


def test_create_roi() -> None:
    roi = make_roi()

    assert roi.name == "ROI 1"
    assert roi.offset_x == 10.0
    assert roi.offset_y == 20.0
    assert roi.width == 40.0
    assert roi.height == 20.0
    assert roi.rotation_angle == 0.0
    assert roi.id is not None


def test_create_roi_with_custom_id() -> None:
    identifier = uuid4()

    roi = SingleROI(
        name="ROI 1",
        offset_x=0,
        offset_y=0,
        width=10,
        height=10,
        id=identifier,
    )

    assert roi.id == identifier


def test_name_is_stripped() -> None:
    assert make_roi(name="  ROI 1  ").name == "ROI 1"


@pytest.mark.parametrize("name", ["", " ", "\t", "\n"])
def test_empty_name_is_rejected(name: str) -> None:
    with pytest.raises(ValueError):
        make_roi(name=name)


def test_non_string_name_is_rejected() -> None:
    with pytest.raises(ValueError):
        make_roi(name=123)


@pytest.mark.parametrize(
    ("field", "value"),
    [
        ("offset_x", math.nan),
        ("offset_x", math.inf),
        ("offset_y", -math.inf),
        ("width", math.nan),
        ("width", math.inf),
        ("height", math.nan),
        ("height", -math.inf),
        ("rotation_angle", math.nan),
        ("rotation_angle", math.inf),
    ],
)
def test_non_finite_geometry_is_rejected(field: str, value: float) -> None:
    with pytest.raises(ValueError):
        make_roi(**{field: value})


@pytest.mark.parametrize(
    ("field", "value"),
    [
        ("offset_x", True),
        ("offset_y", "1"),
        ("width", False),
        ("height", "10"),
        ("rotation_angle", True),
    ],
)
def test_invalid_numeric_types_are_rejected(field: str, value: object) -> None:
    with pytest.raises(ValueError):
        make_roi(**{field: value})


@pytest.mark.parametrize(
    ("field", "value"),
    [
        ("width", 0),
        ("width", -1),
        ("height", 0),
        ("height", -1),
    ],
)
def test_non_positive_dimensions_are_rejected(
    field: str,
    value: float,
) -> None:
    with pytest.raises(ValueError):
        make_roi(**{field: value})


def test_properties_are_read_only() -> None:
    roi = make_roi()

    with pytest.raises(AttributeError):
        roi.name = "Changed"  # type: ignore[misc]


def test_rename_preserves_id() -> None:
    roi = make_roi()
    identifier = roi.id

    roi.rename("New name")

    assert roi.name == "New name"
    assert roi.id == identifier


def test_update_geometry() -> None:
    roi = make_roi()

    roi.update_geometry(
        offset_x=5,
        offset_y=6,
        width=30,
        height=15,
        rotation_angle=45,
    )

    assert roi.offset_x == 5
    assert roi.offset_y == 6
    assert roi.width == 30
    assert roi.height == 15
    assert roi.rotation_angle == 45


def test_update_geometry_is_atomic() -> None:
    roi = make_roi()
    original = (
        roi.offset_x,
        roi.offset_y,
        roi.width,
        roi.height,
        roi.rotation_angle,
    )

    with pytest.raises(ValueError):
        roi.update_geometry(
            offset_x=100,
            offset_y=200,
            width=0,
            height=50,
            rotation_angle=90,
        )

    assert (
        roi.offset_x,
        roi.offset_y,
        roi.width,
        roi.height,
        roi.rotation_angle,
    ) == original


def test_get_corners_without_rotation() -> None:
    roi = make_roi(
        offset_x=0,
        offset_y=0,
        width=40,
        height=20,
    )

    assert roi.get_corners((100, 100)) == (
        (80.0, 90.0),
        (120.0, 90.0),
        (120.0, 110.0),
        (80.0, 110.0),
    )


def test_get_corners_with_90_degree_rotation() -> None:
    roi = make_roi(
        offset_x=0,
        offset_y=0,
        width=40,
        height=20,
        rotation_angle=90,
    )

    corners = roi.get_corners((100, 100))

    expected = (
        (90.0, 120.0),
        (90.0, 80.0),
        (110.0, 80.0),
        (110.0, 120.0),
    )

    for actual_point, expected_point in zip(corners, expected, strict=True):
        assert actual_point[0] == pytest.approx(expected_point[0])
        assert actual_point[1] == pytest.approx(expected_point[1])


def test_is_valid_when_roi_is_inside_image() -> None:
    roi = make_roi(
        offset_x=0,
        offset_y=0,
        width=20,
        height=10,
    )

    assert roi.is_valid(200, 200, (100, 100))


def test_is_valid_when_corners_are_on_image_boundaries() -> None:
    roi = make_roi(
        offset_x=-90,
        offset_y=-95,
        width=20,
        height=10,
    )

    assert roi.is_valid(200, 200, (100, 100))


def test_is_invalid_when_roi_exceeds_image_boundary() -> None:
    roi = make_roi(
        offset_x=-91,
        offset_y=0,
        width=20,
        height=10,
    )

    assert not roi.is_valid(200, 200, (100, 100))


def test_is_invalid_when_rotated_corner_exceeds_image_boundary() -> None:
    roi = make_roi(
        offset_x=0,
        offset_y=0,
        width=40,
        height=20,
        rotation_angle=45,
    )

    assert not roi.is_valid(30, 30, (15, 15))


@pytest.mark.parametrize(
    ("image_width", "image_height"),
    [
        (0, 100),
        (100, 0),
        (-1, 100),
        (100, -1),
        (100.5, 100),
        (100, 100.5),
        (True, 100),
    ],
)
def test_is_valid_rejects_invalid_image_dimensions(
    image_width: int,
    image_height: int,
) -> None:
    roi = make_roi()

    with pytest.raises(ValueError):
        roi.is_valid(image_width, image_height, (50, 50))


@pytest.mark.parametrize(
    "reference_center",
    [
        (0,),
        (0, 0, 0),
        (math.nan, 0),
        (0, math.inf),
        ("0", 0),
        (True, 0),
    ],
)
def test_get_corners_rejects_invalid_reference_center(
    reference_center: tuple[object, ...],
) -> None:
    roi = make_roi()

    with pytest.raises(ValueError):
        roi.get_corners(reference_center)  # type: ignore[arg-type]


@pytest.mark.parametrize(
    "reference_center",
    [
        (0,),
        (0, 0, 0),
        (math.nan, 0),
        (0, math.inf),
        ("0", 0),
        (True, 0),
    ],
)
def test_is_valid_rejects_invalid_reference_center(
    reference_center: tuple[object, ...],
) -> None:
    roi = make_roi()

    with pytest.raises(ValueError):
        roi.is_valid(100, 100, reference_center)  # type: ignore[arg-type]
