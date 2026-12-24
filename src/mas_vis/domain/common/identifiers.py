"""Common identifier type and generation helpers."""

from uuid import UUID, uuid4

Identifier = UUID


def new_id() -> Identifier:
    """Return a newly generated UUID4 identifier."""
    return uuid4()