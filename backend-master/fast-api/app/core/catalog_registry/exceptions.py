from __future__ import annotations


class CatalogDefinitionError(ValueError):
    """Base error for invalid catalog definitions."""


class CatalogDefinitionConflictError(CatalogDefinitionError):
    """Raised when a definition code has conflicting metadata."""


class CatalogValidationError(CatalogDefinitionError):
    """Raised when collected catalog definitions fail validation."""
