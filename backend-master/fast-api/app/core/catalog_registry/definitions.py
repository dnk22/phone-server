from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class ProductDefinition:
    code: str
    name: str


@dataclass(frozen=True, slots=True)
class FeatureDefinition:
    code: str
    name: str
    description: str | None
    product: ProductDefinition


@dataclass(frozen=True, slots=True)
class PermissionDefinition:
    code: str
    name: str
    description: str
    feature: FeatureDefinition
