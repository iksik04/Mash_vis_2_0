from datetime import UTC, datetime, timedelta, timezone
from uuid import uuid4

import pytest

from mas_vis.domain.products import ProductComponent


def test_product_component_defaults() -> None:
    product_variant_id = uuid4()

    component = ProductComponent(
        product_variant_id=product_variant_id,
        code=" BODY ",
        name=" Main body ",
    )

    assert component.id is not None
    assert component.product_variant_id == product_variant_id
    assert component.code == "BODY"
    assert component.name == "Main body"
    assert component.description is None
    assert component.attributes == {}
    assert component.created_at.tzinfo == UTC
    assert component.updated_at == component.created_at


@pytest.mark.parametrize(
    ("code", "name"),
    [
        ("", "Main body"),
        ("   ", "Main body"),
        ("BODY", ""),
        ("BODY", "   "),
    ],
)
def test_product_component_rejects_empty_code_or_name(
    code: str,
    name: str,
) -> None:
    with pytest.raises(ValueError):
        ProductComponent(
            product_variant_id=uuid4(),
            code=code,
            name=name,
        )


def test_product_component_preserves_explicit_values() -> None:
    product_variant_id = uuid4()
    component_id = uuid4()
    created_at = datetime(2026, 1, 1, tzinfo=timezone(timedelta(hours=3)))
    updated_at = datetime(2026, 1, 2, tzinfo=UTC)

    component = ProductComponent(
        product_variant_id=product_variant_id,
        code="BODY",
        name="Main body",
        id=component_id,
        created_at=created_at,
        updated_at=updated_at,
    )

    assert component.id == component_id
    assert component.product_variant_id == product_variant_id
    assert component.created_at == created_at.astimezone(UTC)
    assert component.updated_at == updated_at


def test_attributes_are_copied_on_input_and_output() -> None:
    source = {"dimensions": {"width": 10}, "tags": ["A", "B"]}

    component = ProductComponent(
        product_variant_id=uuid4(),
        code="BODY",
        name="Main body",
        attributes=source,
    )

    source["dimensions"]["width"] = 20
    source["tags"].append("C")

    result = component.attributes
    result["dimensions"]["width"] = 30
    result["tags"].append("D")

    assert component.attributes == {
        "dimensions": {"width": 10},
        "tags": ["A", "B"],
    }


def test_update_attributes_changes_value() -> None:
    component = ProductComponent(
        product_variant_id=uuid4(),
        code="BODY",
        name="Main body",
        attributes={"width": 10},
    )

    old_updated_at = component.updated_at

    component.update_attributes({"width": 20})

    assert component.attributes == {"width": 20}
    assert component.updated_at >= old_updated_at


def test_update_attributes_with_same_value_does_not_change_timestamp() -> None:
    component = ProductComponent(
        product_variant_id=uuid4(),
        code="BODY",
        name="Main body",
        attributes={"width": 10},
    )

    old_updated_at = component.updated_at

    component.update_attributes({"width": 10})

    assert component.updated_at == old_updated_at


def test_rename_updates_timestamp_only_when_name_changes() -> None:
    component = ProductComponent(
        product_variant_id=uuid4(),
        code="BODY",
        name="Main body",
    )

    old_updated_at = component.updated_at

    component.rename("Main body")
    assert component.updated_at == old_updated_at

    component.rename("Side body")
    assert component.name == "Side body"
    assert component.updated_at >= old_updated_at


def test_code_and_product_variant_id_are_read_only() -> None:
    component = ProductComponent(
        product_variant_id=uuid4(),
        code="BODY",
        name="Main body",
    )

    with pytest.raises(AttributeError):
        component.code = "COVER"  # type: ignore[misc]

    with pytest.raises(AttributeError):
        component.product_variant_id = uuid4()  # type: ignore[misc]