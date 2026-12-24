"""Shared domain primitives."""

from mas_vis.domain.common.datetime import as_utc, utc_now
from mas_vis.domain.common.exceptions import DomainError, DomainValidationError
from mas_vis.domain.common.identifiers import Identifier, new_id

__all__ = [
    "DomainError",
    "DomainValidationError",
    "Identifier",
    "as_utc",
    "new_id",
    "utc_now",
]
