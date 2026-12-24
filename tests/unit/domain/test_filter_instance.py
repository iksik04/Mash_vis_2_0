
from copy import deepcopy
from uuid import UUID, uuid4

import pytest

from mas_vis.domain.validation_protocol import FilterInstance


def test_creates_filter_instance_with_default_values() -> None:
    instance = FilterInstance(type_id="gaussian_blur")

    assert isinstance(instance.instance_id, UUID)
    assert instance.type_id == "gaussian_blur"
    assert instance.enabled is True
    assert instance.parameters == {}


def test_creates_filter_instance_with_explicit_values() -> None:
    instance_id = uuid4()
    parameters = {"kernel_size": 5, "sigma": 1.5}

    instance = FilterInstance(
        type_id=" gaussian_blur ",
        parameters=parameters,
        enabled=False,
        instance_id=instance_id,
    )

    assert instance.instance_id == instance_id
    assert instance.type_id == "gaussian_blur"
    assert instance.enabled is False
    assert instance.parameters == parameters


def test_generates_unique_instance_ids() -> None:
    first = FilterInstance(type_id="gaussian_blur")
    second = FilterInstance(type_id="gaussian_blur")

    assert first.instance_id != second.instance_id


@pytest.mark.parametrize(
    "type_id",
    [
        "",
        " ",
        "\t",
    ],
)
def test_rejects_empty_type_id(type_id: str) -> None:
    with pytest.raises(ValueError):
        FilterInstance(type_id=type_id)


def test_rejects_non_string_type_id() -> None:
    with pytest.raises(ValueError):
        FilterInstance(type_id=123)  # type: ignore[arg-type]


@pytest.mark.parametrize("enabled", [0, 1, None, "true"])
def test_rejects_non_boolean_enabled(enabled: object) -> None:
    with pytest.raises(ValueError):
        FilterInstance(
            type_id="gaussian_blur",
            enabled=enabled,  # type: ignore[arg-type]
        )


def test_rejects_non_dictionary_parameters() -> None:
    with pytest.raises(ValueError):
        FilterInstance(
            type_id="gaussian_blur",
            parameters=[1, 2, 3],  # type: ignore[arg-type]
        )


def test_copies_parameters_on_creation() -> None:
    parameters = {
        "kernel": {"size": 5},
        "values": [1, 2, 3],
    }

    instance = FilterInstance(
        type_id="gaussian_blur",
        parameters=parameters,
    )

    parameters["kernel"]["size"] = 9
    parameters["values"].append(4)

    assert instance.parameters == {
        "kernel": {"size": 5},
        "values": [1, 2, 3],
    }


def test_returns_copy_of_parameters() -> None:
    instance = FilterInstance(
        type_id="gaussian_blur",
        parameters={
            "kernel": {"size": 5},
            "values": [1, 2, 3],
        },
    )

    returned_parameters = instance.parameters
    returned_parameters["kernel"]["size"] = 9
    returned_parameters["values"].append(4)

    assert instance.parameters == {
        "kernel": {"size": 5},
        "values": [1, 2, 3],
    }


def test_updates_parameters() -> None:
    instance = FilterInstance(
        type_id="gaussian_blur",
        parameters={"kernel_size": 3},
    )

    instance.update_parameters({"kernel_size": 7, "sigma": 1.5})

    assert instance.parameters == {
        "kernel_size": 7,
        "sigma": 1.5,
    }


def test_copies_parameters_on_update() -> None:
    instance = FilterInstance(type_id="gaussian_blur")
    parameters = {"nested": {"value": 10}}

    instance.update_parameters(parameters)
    parameters["nested"]["value"] = 20

    assert instance.parameters == {"nested": {"value": 10}}


def test_update_parameters_replaces_previous_values() -> None:
    instance = FilterInstance(
        type_id="gaussian_blur",
        parameters={"old": 1},
    )

    instance.update_parameters({"new": 2})

    assert instance.parameters == {"new": 2}


def test_rejects_non_dictionary_on_update() -> None:
    instance = FilterInstance(type_id="gaussian_blur")

    with pytest.raises(ValueError):
        instance.update_parameters([1, 2])  # type: ignore[arg-type]


def test_set_enabled() -> None:
    instance = FilterInstance(
        type_id="gaussian_blur",
        enabled=True,
    )

    instance.set_enabled(False)

    assert instance.enabled is False


def test_set_enabled_rejects_non_boolean() -> None:
    instance = FilterInstance(type_id="gaussian_blur")

    with pytest.raises(ValueError):
        instance.set_enabled(1)  # type: ignore[arg-type]


def test_instance_id_is_stable_after_updates() -> None:
    instance_id = uuid4()
    instance = FilterInstance(
        type_id="gaussian_blur",
        instance_id=instance_id,
    )

    instance.set_enabled(False)
    instance.update_parameters({"kernel_size": 5})

    assert instance.instance_id == instance_id


def test_parameters_are_deeply_independent_between_instances() -> None:
    source = {"nested": {"values": [1, 2, 3]}}
    first = FilterInstance(type_id="filter", parameters=source)
    second = FilterInstance(type_id="filter", parameters=deepcopy(source))

    first_parameters = first.parameters
    first_parameters["nested"]["values"].append(4)

    assert second.parameters == {"nested": {"values": [1, 2, 3]}}
