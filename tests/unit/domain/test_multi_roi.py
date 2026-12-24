
from uuid import uuid4

import pytest

from mas_vis.domain.multi_roi import MultiROI
from mas_vis.domain.single_roi import SingleROI


def make_roi(name: str = "ROI 1", **overrides: object) -> SingleROI:
    values: dict[str, object] = {
        "name": name,
        "offset_x": 0.0,
        "offset_y": 0.0,
        "width": 20.0,
        "height": 10.0,
    }
    values.update(overrides)
    return SingleROI(**values)  # type: ignore[arg-type]


def make_multi_roi(
    name: str = "Group 1",
    rois: tuple[SingleROI, ...] | None = None,
) -> MultiROI:
    if rois is None:
        rois = (make_roi(),)

    return MultiROI(name=name, rois=rois)


def test_create_multi_roi() -> None:
    roi1 = make_roi("ROI 1")
    roi2 = make_roi("ROI 2")

    group = make_multi_roi(rois=(roi1, roi2))

    assert group.name == "Group 1"
    assert group.id is not None
    assert len(group.rois) == 2
    assert group.get_roi(roi1.id) is roi1
    assert group.get_roi(roi2.id) is roi2


def test_create_multi_roi_with_custom_id() -> None:
    identifier = uuid4()

    group = MultiROI(
        name="Group 1",
        rois=(make_roi(),),
        id=identifier,
    )

    assert group.id == identifier


def test_name_is_stripped() -> None:
    group = make_multi_roi(name="  Group 1  ")

    assert group.name == "Group 1"


@pytest.mark.parametrize("name", ["", " ", "\t", "\n"])
def test_empty_name_is_rejected(name: str) -> None:
    with pytest.raises(ValueError):
        make_multi_roi(name=name)


def test_non_string_name_is_rejected() -> None:
    with pytest.raises(ValueError):
        MultiROI(name=123, rois=(make_roi(),))  # type: ignore[arg-type]


def test_empty_group_is_rejected() -> None:
    with pytest.raises(ValueError):
        MultiROI(name="Group 1", rois=())


def test_duplicate_roi_id_is_rejected() -> None:
    roi = make_roi()

    duplicate = SingleROI(
        name="ROI 2",
        offset_x=0,
        offset_y=0,
        width=10,
        height=10,
        id=roi.id,
    )

    with pytest.raises(ValueError):
        make_multi_roi(rois=(roi, duplicate))


def test_duplicate_roi_name_is_rejected() -> None:
    roi1 = make_roi("ROI 1")
    roi2 = make_roi("ROI 1")

    with pytest.raises(ValueError):
        make_multi_roi(rois=(roi1, roi2))


def test_non_roi_element_is_rejected() -> None:
    with pytest.raises(ValueError):
        MultiROI(
            name="Group 1",
            rois=(make_roi(), "not a ROI"),  # type: ignore[arg-type]
        )


def test_rois_property_returns_tuple() -> None:
    roi = make_roi()
    group = make_multi_roi(rois=(roi,))

    assert isinstance(group.rois, tuple)
    assert group.rois == (roi,)


def test_rois_property_does_not_expose_internal_collection() -> None:
    roi1 = make_roi("ROI 1")
    roi2 = make_roi("ROI 2")
    group = make_multi_roi(rois=(roi1,))

    returned_rois = group.rois
    returned_rois += (roi2,)

    assert group.rois == (roi1,)


def test_properties_are_read_only() -> None:
    group = make_multi_roi()

    with pytest.raises(AttributeError):
        group.name = "Changed"  # type: ignore[misc]

    with pytest.raises(AttributeError):
        group.id = uuid4()  # type: ignore[misc]


def test_rename_group() -> None:
    group = make_multi_roi()
    identifier = group.id

    group.rename("  New group  ")

    assert group.name == "New group"
    assert group.id == identifier


@pytest.mark.parametrize("name", ["", " ", "\t"])
def test_rename_group_rejects_empty_name(name: str) -> None:
    group = make_multi_roi()
    original_name = group.name

    with pytest.raises(ValueError):
        group.rename(name)

    assert group.name == original_name


def test_add_roi() -> None:
    roi1 = make_roi("ROI 1")
    roi2 = make_roi("ROI 2")
    group = make_multi_roi(rois=(roi1,))

    group.add_roi(roi2)

    assert len(group.rois) == 2
    assert group.get_roi(roi2.id) is roi2


def test_add_roi_rejects_duplicate_id() -> None:
    roi = make_roi()
    duplicate = SingleROI(
        name="ROI 2",
        offset_x=0,
        offset_y=0,
        width=10,
        height=10,
        id=roi.id,
    )
    group = make_multi_roi(rois=(roi,))

    with pytest.raises(ValueError):
        group.add_roi(duplicate)

    assert group.rois == (roi,)


def test_add_roi_rejects_duplicate_name() -> None:
    roi1 = make_roi("ROI 1")
    roi2 = make_roi("ROI 1")
    group = make_multi_roi(rois=(roi1,))

    with pytest.raises(ValueError):
        group.add_roi(roi2)

    assert group.rois == (roi1,)


def test_add_roi_rejects_non_roi_element() -> None:
    group = make_multi_roi()

    with pytest.raises(ValueError):
        group.add_roi("not a ROI")  # type: ignore[arg-type]

    assert len(group.rois) == 1


def test_remove_roi() -> None:
    roi1 = make_roi("ROI 1")
    roi2 = make_roi("ROI 2")
    group = make_multi_roi(rois=(roi1, roi2))

    removed = group.remove_roi(roi1.id)

    assert removed is roi1
    assert group.rois == (roi2,)


def test_remove_last_roi_is_rejected() -> None:
    roi = make_roi()
    group = make_multi_roi(rois=(roi,))

    with pytest.raises(ValueError):
        group.remove_roi(roi.id)

    assert group.rois == (roi,)


def test_remove_unknown_roi_is_rejected() -> None:
    group = make_multi_roi()

    with pytest.raises(KeyError):
        group.remove_roi(uuid4())

    assert len(group.rois) == 1


def test_get_roi_returns_existing_roi() -> None:
    roi = make_roi()
    group = make_multi_roi(rois=(roi,))

    assert group.get_roi(roi.id) is roi


def test_get_unknown_roi_is_rejected() -> None:
    group = make_multi_roi()

    with pytest.raises(KeyError):
        group.get_roi(uuid4())


def test_rename_roi() -> None:
    roi = make_roi("ROI 1")
    group = make_multi_roi(rois=(roi,))
    identifier = roi.id

    group.rename_roi(identifier, "  New name  ")

    assert roi.name == "New name"
    assert roi.id == identifier


def test_rename_roi_rejects_duplicate_name() -> None:
    roi1 = make_roi("ROI 1")
    roi2 = make_roi("ROI 2")
    group = make_multi_roi(rois=(roi1, roi2))

    with pytest.raises(ValueError):
        group.rename_roi(roi2.id, "ROI 1")

    assert roi2.name == "ROI 2"


@pytest.mark.parametrize("name", ["", " ", "\t"])
def test_rename_roi_rejects_empty_name(name: str) -> None:
    roi = make_roi("ROI 1")
    group = make_multi_roi(rois=(roi,))

    with pytest.raises(ValueError):
        group.rename_roi(roi.id, name)

    assert roi.name == "ROI 1"


def test_rename_unknown_roi_is_rejected() -> None:
    group = make_multi_roi()

    with pytest.raises(KeyError):
        group.rename_roi(uuid4(), "New name")
