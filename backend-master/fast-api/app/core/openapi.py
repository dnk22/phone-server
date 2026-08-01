from __future__ import annotations

from copy import deepcopy
from typing import Any

from fastapi import FastAPI
from fastapi.openapi.utils import get_openapi

from app.shared.schemas import ErrorResponse

OPENAPI_TAGS = [
    {"name": "Health", "description": "Liveness and readiness checks."},
    {"name": "Auth", "description": "Authentication, session, and password reset APIs."},
    {"name": "RBAC", "description": "Current-user authorization views."},
    {"name": "Admin Users", "description": "Administrative user management."},
    {"name": "Admin Roles", "description": "Administrative role management."},
    {"name": "Admin Permissions", "description": "Administrative permission management."},
    {"name": "Admin Products", "description": "Administrative product management."},
    {"name": "Admin Features", "description": "Administrative feature management."},
    {"name": "Admin Plans", "description": "Administrative plan management."},
    {"name": "Admin Subscriptions", "description": "Administrative subscription lifecycle management."},
    {"name": "Products", "description": "Public product discovery and registration."},
    {"name": "Subscriptions", "description": "Current-user subscription APIs."},
    {"name": "Admin Menus", "description": "Administrative navigation menu management."},
    {"name": "Navigation", "description": "Current-user navigation tree APIs."},
]

ERROR_RESPONSE_REF = {
    "description": "Error response",
    "content": {
        "application/json": {
            "schema": {"$ref": "#/components/schemas/ErrorResponse"},
        }
    },
}
COMMON_ERROR_STATUS_CODES = ("400", "401", "403", "404", "409", "422")


def configure_openapi(app: FastAPI) -> None:
    def custom_openapi() -> dict[str, Any]:
        if app.openapi_schema:
            return app.openapi_schema

        schema = get_openapi(
            title=app.title,
            version=app.version,
            description=app.description,
            routes=app.routes,
            tags=OPENAPI_TAGS,
        )
        components = schema.setdefault("components", {})
        schemas = components.setdefault("schemas", {})
        schemas.setdefault("ErrorResponse", ErrorResponse.model_json_schema(ref_template="#/components/schemas/{model}"))

        for methods in schema.get("paths", {}).values():
            for operation in methods.values():
                if not isinstance(operation, dict) or "operationId" not in operation:
                    continue
                responses = operation.setdefault("responses", {})
                for status_code in COMMON_ERROR_STATUS_CODES:
                    responses[status_code] = deepcopy(ERROR_RESPONSE_REF)

        app.openapi_schema = schema
        return app.openapi_schema

    app.openapi = custom_openapi
