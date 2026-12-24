from datetime import UTC, datetime, timedelta, timezone

import pytest

from mas_vis.domain.common import (
    DomainError,
    DomainValidationError,
    as_utc,
    new_id,
    utc_now,
)


def test_new_id_returns_unique_uuid4() -> None:
    first = new_id()
    second = new_id()

    assert first.version == 4
    assert second.version == 4
    assert first != second


def test_utc_now_returns_aware_utc_datetime() -> None:
    result = utc_now()

    assert result.tzinfo is UTC


def test_as_utc_converts_datetime_to_utc() -> None:
    source = datetime(
        2026, 1, 1, 12, 0,
        tzinfo=timezone(timedelta(hours=3)),
    )

    result = as_utc(source)

    assert result == datetime(2026, 1, 1, 9, 0, tzinfo=UTC)
    assert result.tzinfo is UTC


def test_as_utc_rejects_naive_datetime() -> None:
    with pytest.raises(ValueError):
        as_utc(datetime(2026, 1, 1, 12, 0))


def test_domain_validation_error_inheritance() -> None:
    assert issubclass(DomainValidationError, DomainError)
    assert issubclass(DomainValidationError, ValueError)