from datetime import UTC, datetime, timedelta, timezone

import pytest

from mas_vis.domain.products import ProductType


def test_product_type_generates_default_values() -> None:
    product_type = ProductType(code="EEG", name="EEG helmet")

    assert product_type.id is not None
    assert product_type.created_at.tzinfo is UTC
    assert product_type.updated_at == product_type.created_at


def test_product_type_normalizes_code_and_name() -> None:
    product_type = ProductType(code=" EEG ", name=" EEG helmet ")

    assert product_type.code == "EEG"
    assert product_type.name == "EEG helmet"


@pytest.mark.parametrize(
    ("code", "name"),
    [("", "Name"), ("   ", "Name"), ("CODE", ""), ("CODE", "   ")],
)
def test_product_type_rejects_empty_code_or_name(
    code: str,
    name: str,
) -> None:
    with pytest.raises(ValueError):
        ProductType(code=code, name=name)


def test_product_type_accepts_explicit_values() -> None:
    created_at = datetime(
        2026, 1, 1, 12, 0,
        tzinfo=timezone(timedelta(hours=3)),
    )
    updated_at = datetime(2026, 1, 2, 12, 0, tzinfo=UTC)

    product_type = ProductType(
        code="EEG",
        name="EEG helmet",
        id=ProductType(code="OTHER", name="Other").id,
        created_at=created_at,
        updated_at=updated_at,
    )

    assert product_type.created_at == datetime(
        2026, 1, 1, 9, 0, tzinfo=UTC
    )
    assert product_type.updated_at == updated_at


def test_rename_updates_name_and_timestamp() -> None:
    product_type = ProductType(code="EEG", name="Old name")
    original_timestamp = product_type.updated_at

    product_type.rename(" New name ")

    assert product_type.name == "New name"
    assert product_type.updated_at >= original_timestamp


def test_rename_rejects_empty_name() -> None:
    product_type = ProductType(code="EEG", name="Name")

    with pytest.raises(ValueError):
        product_type.rename("   ")


def test_update_description() -> None:
    product_type = ProductType(code="EEG", name="Name")
    original_timestamp = product_type.updated_at

    product_type.update_description("New description")

    assert product_type.description == "New description"
    assert product_type.updated_at >= original_timestamp


def test_product_type_identity_fields_are_read_only() -> None:
    product_type = ProductType(code="EEG", name="Name")

    with pytest.raises(AttributeError):
        product_type.code = "NEW"  # type: ignore[misc]

    with pytest.raises(AttributeError):
        product_type.id = product_type.id  # type: ignore[misc]