
from datetime import UTC, datetime, timedelta, timezone
from uuid import uuid4

import pytest

from mas_vis.domain.inspection_config import InspectionConfig


def test_inspection_config_defaults() -> None:
    product_component_id = uuid4()

    config = InspectionConfig(
        product_component_id=product_component_id,
        code=" FRONT ",
        name=" Front side ",
    )

    assert config.id is not None
    assert config.product_component_id == product_component_id
    assert config.code == "FRONT"
    assert config.name == "Front side"
    assert config.description is None
    assert config.created_at.tzinfo == UTC
    assert config.updated_at == config.created_at


@pytest.mark.parametrize(
    ("code", "name"),
    [
        ("", "Front side"),
        ("   ", "Front side"),
        ("FRONT", ""),
        ("FRONT", "   "),
    ],
)
def test_inspection_config_rejects_empty_code_or_name(
    code: str,
    name: str,
) -> None:
    with pytest.raises(ValueError):
        InspectionConfig(
            product_component_id=uuid4(),
            code=code,
            name=name,
        )


def test_inspection_config_preserves_explicit_values() -> None:
    product_component_id = uuid4()
    config_id = uuid4()
    created_at = datetime(2026, 1, 1, tzinfo=timezone(timedelta(hours=3)))
    updated_at = datetime(2026, 1, 2, tzinfo=UTC)

    config = InspectionConfig(
        product_component_id=product_component_id,
        code="FRONT",
        name="Front side",
        description="Front inspection",
        id=config_id,
        created_at=created_at,
        updated_at=updated_at,
    )

    assert config.id == config_id
    assert config.product_component_id == product_component_id
    assert config.description == "Front inspection"
    assert config.created_at == created_at.astimezone(UTC)
    assert config.updated_at == updated_at


def test_code_and_product_component_id_are_read_only() -> None:
    config = InspectionConfig(
        product_component_id=uuid4(),
        code="FRONT",
        name="Front side",
    )

    with pytest.raises(AttributeError):
        config.code = "BACK"  # type: ignore[misc]

    with pytest.raises(AttributeError):
        config.product_component_id = uuid4()  # type: ignore[misc]


def test_rename_updates_timestamp_only_when_name_changes() -> None:
    config = InspectionConfig(
        product_component_id=uuid4(),
        code="FRONT",
        name="Front side",
    )

    old_updated_at = config.updated_at

    config.rename("Front side")
    assert config.updated_at == old_updated_at

    config.rename("Back side")
    assert config.name == "Back side"
    assert config.updated_at >= old_updated_at


def test_rename_rejects_empty_name() -> None:
    config = InspectionConfig(
        product_component_id=uuid4(),
        code="FRONT",
        name="Front side",
    )

    with pytest.raises(ValueError):
        config.rename("   ")


def test_update_description_changes_value() -> None:
    config = InspectionConfig(
        product_component_id=uuid4(),
        code="FRONT",
        name="Front side",
    )

    old_updated_at = config.updated_at

    config.update_description("Updated description")

    assert config.description == "Updated description"
    assert config.updated_at >= old_updated_at


def test_update_description_with_same_value_does_not_change_timestamp() -> None:
    config = InspectionConfig(
        product_component_id=uuid4(),
        code="FRONT",
        name="Front side",
        description="Description",
    )

    old_updated_at = config.updated_at

    config.update_description("Description")

    assert config.updated_at == old_updated_at
