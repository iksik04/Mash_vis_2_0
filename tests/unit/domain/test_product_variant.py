from datetime import UTC, datetime, timedelta, timezone
from uuid import uuid4

import pytest

from mas_vis.domain.products import ProductVariant


def test_product_variant_defaults() -> None:
    product_type_id = uuid4()

    variant = ProductVariant(
        product_type_id=product_type_id,
        code=" M ",
        name=" Medium ",
    )

    assert variant.id is not None
    assert variant.product_type_id == product_type_id
    assert variant.code == "M"
    assert variant.name == "Medium"
    assert variant.description is None
    assert variant.attributes == {}
    assert variant.created_at.tzinfo == UTC
    assert variant.updated_at == variant.created_at


@pytest.mark.parametrize(
    ("code", "name"),
    [
        ("", "Medium"),
        ("   ", "Medium"),
        ("M", ""),
        ("M", "   "),
    ],
)
def test_product_variant_rejects_empty_code_or_name(
    code: str,
    name: str,
) -> None:
    with pytest.raises(ValueError):
        ProductVariant(
            product_type_id=uuid4(),
            code=code,
            name=name,
        )


def test_product_variant_preserves_explicit_values() -> None:
    product_type_id = uuid4()
    variant_id = uuid4()
    created_at = datetime(2026, 1, 1, tzinfo=timezone(timedelta(hours=3)))
    updated_at = datetime(2026, 1, 2, tzinfo=UTC)

    variant = ProductVariant(
        product_type_id=product_type_id,
        code="M",
        name="Medium",
        id=variant_id,
        created_at=created_at,
        updated_at=updated_at,
    )

    assert variant.id == variant_id
    assert variant.product_type_id == product_type_id
    assert variant.created_at == created_at.astimezone(UTC)
    assert variant.updated_at == updated_at


def test_attributes_are_copied_on_input_and_output() -> None:
    source = {"dimensions": {"width": 10}, "tags": ["A", "B"]}

    variant = ProductVariant(
        product_type_id=uuid4(),
        code="M",
        name="Medium",
        attributes=source,
    )

    source["dimensions"]["width"] = 20
    source["tags"].append("C")

    result = variant.attributes
    result["dimensions"]["width"] = 30
    result["tags"].append("D")

    assert variant.attributes == {
        "dimensions": {"width": 10},
        "tags": ["A", "B"],
    }


def test_update_attributes_changes_value() -> None:
    variant = ProductVariant(
        product_type_id=uuid4(),
        code="M",
        name="Medium",
        attributes={"width": 10},
    )

    old_updated_at = variant.updated_at

    variant.update_attributes({"width": 20})

    assert variant.attributes == {"width": 20}
    assert variant.updated_at >= old_updated_at


def test_update_attributes_with_same_value_does_not_change_timestamp() -> None:
    variant = ProductVariant(
        product_type_id=uuid4(),
        code="M",
        name="Medium",
        attributes={"width": 10},
    )

    old_updated_at = variant.updated_at

    variant.update_attributes({"width": 10})

    assert variant.updated_at == old_updated_at


def test_rename_updates_timestamp_only_when_name_changes() -> None:
    variant = ProductVariant(
        product_type_id=uuid4(),
        code="M",
        name="Medium",
    )

    old_updated_at = variant.updated_at

    variant.rename("Medium")
    assert variant.updated_at == old_updated_at

    variant.rename("Large")
    assert variant.name == "Large"
    assert variant.updated_at >= old_updated_at


def test_code_and_product_type_id_are_read_only() -> None:
    variant = ProductVariant(
        product_type_id=uuid4(),
        code="M",
        name="Medium",
    )

    with pytest.raises(AttributeError):
        variant.code = "L"  # type: ignore[misc]

    with pytest.raises(AttributeError):
        variant.product_type_id = uuid4()  # type: ignore[misc]