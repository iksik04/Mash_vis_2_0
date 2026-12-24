
from datetime import UTC, datetime, timedelta, timezone
from uuid import uuid4

import pytest

from mas_vis.domain.inspection_config import InspectionConfigDraft


def test_inspection_config_draft_defaults() -> None:
    inspection_config_id = uuid4()

    draft = InspectionConfigDraft(
        inspection_config_id=inspection_config_id,
    )

    assert draft.id is not None
    assert draft.inspection_config_id == inspection_config_id
    assert draft.base_version_id is None
    assert draft.created_at.tzinfo == UTC
    assert draft.updated_at == draft.created_at


def test_inspection_config_draft_with_base_version() -> None:
    inspection_config_id = uuid4()
    base_version_id = uuid4()

    draft = InspectionConfigDraft(
        inspection_config_id=inspection_config_id,
        base_version_id=base_version_id,
    )

    assert draft.inspection_config_id == inspection_config_id
    assert draft.base_version_id == base_version_id


def test_inspection_config_draft_preserves_explicit_values() -> None:
    inspection_config_id = uuid4()
    base_version_id = uuid4()
    draft_id = uuid4()
    created_at = datetime(
        2026, 1, 1, tzinfo=timezone(timedelta(hours=3))
    )
    updated_at = datetime(2026, 1, 2, tzinfo=UTC)

    draft = InspectionConfigDraft(
        inspection_config_id=inspection_config_id,
        base_version_id=base_version_id,
        id=draft_id,
        created_at=created_at,
        updated_at=updated_at,
    )

    assert draft.id == draft_id
    assert draft.inspection_config_id == inspection_config_id
    assert draft.base_version_id == base_version_id
    assert draft.created_at == created_at.astimezone(UTC)
    assert draft.updated_at == updated_at


def test_inspection_config_draft_metadata_is_read_only() -> None:
    draft = InspectionConfigDraft(
        inspection_config_id=uuid4(),
        base_version_id=uuid4(),
    )

    with pytest.raises(AttributeError):
        draft.id = uuid4()  # type: ignore[misc]

    with pytest.raises(AttributeError):
        draft.inspection_config_id = uuid4()  # type: ignore[misc]

    with pytest.raises(AttributeError):
        draft.base_version_id = None  # type: ignore[misc]


def test_inspection_config_draft_rejects_naive_created_at() -> None:
    with pytest.raises(ValueError):
        InspectionConfigDraft(
            inspection_config_id=uuid4(),
            created_at=datetime(2026, 1, 1),
        )


def test_inspection_config_draft_rejects_naive_updated_at() -> None:
    with pytest.raises(ValueError):
        InspectionConfigDraft(
            inspection_config_id=uuid4(),
            updated_at=datetime(2026, 1, 1),
        )
