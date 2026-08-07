from __future__ import annotations

from collections.abc import Iterable

from fastapi import FastAPI
from fastapi.dependencies.models import Dependant
from starlette.routing import BaseRoute

from fastapi.routing import APIRoute

from app.core.authorization.types import PERMISSION_DEFINITION_ATTR
from app.core.catalog_registry.definitions import PermissionDefinition
from app.core.catalog_registry.types import CatalogDefinitions
from app.core.catalog_registry.validator import normalize_catalog_definitions


def _walk_dependants(dependant: Dependant) -> Iterable[Dependant]:
    yield dependant
    for child in dependant.dependencies:
        yield from _walk_dependants(child)


def _walk_routes(routes: Iterable[BaseRoute]) -> Iterable[APIRoute]:
    for route in routes:
        if isinstance(route, APIRoute):
            yield route
            continue

        nested_router = getattr(route, "original_router", None)
        nested_routes = getattr(nested_router, "routes", None)
        if nested_routes is not None:
            yield from _walk_routes(nested_routes)


def collect_catalog_definitions(app: FastAPI) -> CatalogDefinitions:
    permissions: list[PermissionDefinition] = []
    for route in _walk_routes(app.routes):
        for dependant in _walk_dependants(route.dependant):
            call = dependant.call
            metadata = getattr(call, PERMISSION_DEFINITION_ATTR, None)
            if isinstance(metadata, PermissionDefinition):
                permissions.append(metadata)
            elif isinstance(metadata, tuple):
                permissions.extend(metadata)
    return normalize_catalog_definitions(
        products=(permission.feature.product for permission in permissions),
        features=(permission.feature for permission in permissions),
        permissions=permissions,
    )
