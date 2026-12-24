
import pytest

from mas_vis.domain.validation_protocol.additional_filter import AdditionalFilter
from mas_vis.domain.validation_protocol.filter_instance import FilterInstance


def test_creates_additional_filter() -> None:
    filter_instance = FilterInstance(type_id="blur")

    additional_filter = AdditionalFilter(
        filter_instance=filter_instance,
        insert_position=2,
    )

    assert additional_filter.filter_instance is filter_instance
    assert additional_filter.insert_position == 2


def test_accepts_zero_insert_position() -> None:
    additional_filter = AdditionalFilter(
        filter_instance=FilterInstance(type_id="blur"),
        insert_position=0,
    )

    assert additional_filter.insert_position == 0


def test_can_update_insert_position() -> None:
    additional_filter = AdditionalFilter(
        filter_instance=FilterInstance(type_id="blur"),
        insert_position=1,
    )

    additional_filter.set_insert_position(3)

    assert additional_filter.insert_position == 3


@pytest.mark.parametrize("value", [-1, 1.5, "2", True, False])
def test_rejects_invalid_insert_position(value: object) -> None:
    with pytest.raises(ValueError):
        AdditionalFilter(
            filter_instance=FilterInstance(type_id="blur"),
            insert_position=value,  # type: ignore[arg-type]
        )


def test_rejects_invalid_filter_instance() -> None:
    with pytest.raises(ValueError):
        AdditionalFilter(
            filter_instance="blur",  # type: ignore[arg-type]
            insert_position=0,
        )
