"""Base exceptions raised by the domain layer."""


class DomainError(Exception):
    """Base class for domain-level errors."""


class DomainValidationError(DomainError, ValueError):
    """Raised when a domain object's data violates an invariant."""