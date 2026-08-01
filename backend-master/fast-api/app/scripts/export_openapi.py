from __future__ import annotations

from pathlib import Path

from app.scripts.openapi_common import OUTPUT_FILE, get_openapi_schema, schema_counts, serialize_openapi


def export_openapi() -> Path:
    schema = get_openapi_schema()
    OUTPUT_FILE.write_text(serialize_openapi(schema), encoding="utf-8")
    return OUTPUT_FILE


def main() -> None:
    path = export_openapi()
    schema = get_openapi_schema()
    path_count, schema_count = schema_counts(schema)
    print(f"OpenAPI exported to {path}")
    print(f"paths={path_count} schemas={schema_count}")


if __name__ == "__main__":
    main()
