
from datetime import UTC, datetime, timedelta, timezone
from uuid import uuid4

import pytest

from mas_vis.domain.inspection_config import InspectionConfigVersion


def test_inspection_config_version_creation() -> None:
    inspection_config_id = uuid4()
    published_at = datetime(2026, 1, 1, tzinfo=UTC)

    version = InspectionConfigVersion(
        inspection_config_id=inspection_config_id,
        version_number=1,
        published_at=published_at,
    )

    assert version.id is not None
    assert version.inspection_config_id == inspection_config_id
    assert version.version_number == 1
    assert version.published_at == published_at


def test_inspection_config_version_preserves_explicit_id() -> None:
    version_id = uuid4()
    inspection_config_id = uuid4()
    published_at = datetime(2026, 1, 1, tzinfo=UTC)

    version = InspectionConfigVersion(
        inspection_config_id=inspection_config_id,
        version_number=2,
        published_at=published_at,
        id=version_id,
    )

    assert version.id == version_id
    assert version.inspection_config_id == inspection_config_id
    assert version.version_number == 2


def test_published_at_is_normalized_to_utc() -> None:
    published_at = datetime(
        2026, 1, 1, tzinfo=timezone(timedelta(hours=3))
    )

    version = InspectionConfigVersion(
        inspection_config_id=uuid4(),
        version_number=1,
        published_at=published_at,
    )

    assert version.published_at == published_at.astimezone(UTC)
    assert version.published_at.tzinfo == UTC


def test_version_metadata_is_read_only() -> None:
    version = InspectionConfigVersion(
        inspection_config_id=uuid4(),
        version_number=1,
        published_at=datetime(2026, 1, 1, tzinfo=UTC),
    )

    with pytest.raises(AttributeError):
        version.id = uuid4()  # type: ignore[misc]

    with pytest.raises(AttributeError):
        version.inspection_config_id = uuid4()  # type: ignore[misc]

    with pytest.raises(AttributeError):
        version.version_number = 2  # type: ignore[misc]

    with pytest.raises(AttributeError):
        version.published_at = datetime.now(UTC)  # type: ignore[misc]


@pytest.mark.parametrize("version_number", [1.5, "1", True])
def test_version_number_must_be_integer(
    version_number: object,
) -> None:
    with pytest.raises(ValueError):
        InspectionConfigVersion(
            inspection_config_id=uuid4(),
            version_number=version_number,  # type: ignore[arg-type]
            published_at=datetime(2026, 1, 1, tzinfo=UTC),
        )


def test_version_rejects_naive_published_at() -> None:
    with pytest.raises(ValueError):
        InspectionConfigVersion(
            inspection_config_id=uuid4(),
            version_number=1,
            published_at=datetime(2026, 1, 1),
        )
