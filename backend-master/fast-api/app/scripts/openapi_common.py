from __future__ import annotations

import json
import os
from pathlib import Path
from typing import Any

PROJECT_ROOT = Path(__file__).resolve().parents[2]
OUTPUT_FILE = PROJECT_ROOT / "openapi.json"

FORBIDDEN_OPENAPI_STRINGS = {
    "password_hash",
    "refresh_token_hash",
    "token_hash",
    "jwt_secret",
    "jwt_secret_key",
    "database_url",
    "migration_database_url",
    "smtp_password",
    "refresh_token_hash_secret",
    "password_reset_token_hash_secret",
}


def prepare_openapi_environment() -> None:
    os.environ.setdefault("APP_ENV", "test")


def get_openapi_schema() -> dict[str, Any]:
    prepare_openapi_environment()
    from app.main import app

    return app.openapi()


def serialize_openapi(schema: dict[str, Any]) -> str:
    return json.dumps(schema, ensure_ascii=False, indent=2, sort_keys=True) + "\n"


def schema_counts(schema: dict[str, Any]) -> tuple[int, int]:
    path_count = len(schema.get("paths", {}))
    schema_count = len(schema.get("components", {}).get("schemas", {}))
    return path_count, schema_count
