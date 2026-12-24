
from uuid import uuid4

import pytest

from mas_vis.domain.validation_protocol.filter_override import FilterOverride


def test_creates_override_with_defaults() -> None:
    filter_id = uuid4()

    override = FilterOverride(filter_instance_id=filter_id)

    assert override.filter_instance_id == filter_id
    assert override.enabled is None
    assert override.parameters is None


def test_accepts_enabled_override() -> None:
    override = FilterOverride(
        filter_instance_id=uuid4(),
        enabled=False,
    )

    assert override.enabled is False


def test_accepts_empty_parameters() -> None:
    override = FilterOverride(
        filter_instance_id=uuid4(),
        parameters={},
    )

    assert override.parameters == {}


def test_copies_parameters_on_creation() -> None:
    parameters = {"threshold": 10, "nested": {"value": 20}}

    override = FilterOverride(
        filter_instance_id=uuid4(),
        parameters=parameters,
    )

    parameters["threshold"] = 99
    parameters["nested"]["value"] = 99

    assert override.parameters == {
        "threshold": 10,
        "nested": {"value": 20},
    }


def test_returns_copy_of_parameters() -> None:
    override = FilterOverride(
        filter_instance_id=uuid4(),
        parameters={"threshold": 10},
    )

    parameters = override.parameters
    assert parameters is not None
    parameters["threshold"] = 99

    assert override.parameters == {"threshold": 10}


def test_can_update_enabled() -> None:
    override = FilterOverride(
        filter_instance_id=uuid4(),
        enabled=True,
    )

    override.set_enabled(False)

    assert override.enabled is False


def test_can_clear_enabled_override() -> None:
    override = FilterOverride(
        filter_instance_id=uuid4(),
        enabled=True,
    )

    override.set_enabled(None)

    assert override.enabled is None


def test_can_update_parameters() -> None:
    override = FilterOverride(
        filter_instance_id=uuid4(),
        parameters={"threshold": 10},
    )

    override.set_parameters({"threshold": 20})

    assert override.parameters == {"threshold": 20}


def test_can_clear_parameters() -> None:
    override = FilterOverride(
        filter_instance_id=uuid4(),
        parameters={"threshold": 10},
    )

    override.set_parameters(None)

    assert override.parameters is None


@pytest.mark.parametrize("value", [1, 0, "true", [], {}])
def test_rejects_invalid_enabled(value: object) -> None:
    with pytest.raises(ValueError):
        FilterOverride(
            filter_instance_id=uuid4(),
            enabled=value,  # type: ignore[arg-type]
        )


@pytest.mark.parametrize("value", [[], (), "parameters", 10])
def test_rejects_invalid_parameters(value: object) -> None:
    with pytest.raises(ValueError):
        FilterOverride(
            filter_instance_id=uuid4(),
            parameters=value,  # type: ignore[arg-type]
        )
