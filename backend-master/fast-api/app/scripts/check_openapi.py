from __future__ import annotations

import argparse
import difflib
import sys

from app.scripts.openapi_common import (
    FORBIDDEN_OPENAPI_STRINGS,
    OUTPUT_FILE,
    get_openapi_schema,
    schema_counts,
    serialize_openapi,
)


def _operation_items(schema: dict[str, object]) -> list[tuple[str, str, dict[str, object]]]:
    operations: list[tuple[str, str, dict[str, object]]] = []
    paths = schema.get("paths", {})
    if not isinstance(paths, dict):
        return operations
    for path, methods in paths.items():
        if not isinstance(methods, dict):
            continue
        for method, operation in methods.items():
            if isinstance(operation, dict):
                operations.append((str(path), str(method).upper(), operation))
    return operations


def validate_openapi_schema(schema: dict[str, object]) -> list[str]:
    errors: list[str] = []
    if "openapi" not in schema:
        errors.append("Missing openapi version.")
    if not schema.get("paths"):
        errors.append("Missing paths.")
    if not schema.get("components", {}).get("schemas", {}):  # type: ignore[union-attr]
        errors.append("Missing component schemas.")

    operations = _operation_items(schema)
    operation_ids = [operation.get("operationId") for _, _, operation in operations]
    if any(not operation_id for operation_id in operation_ids):
        errors.append("One or more operations are missing operationId.")
    if len(operation_ids) != len(set(operation_ids)):
        errors.append("Duplicate operationId detected.")

    for path, method, operation in operations:
        responses = operation.get("responses")
        if not isinstance(responses, dict):
            errors.append(f"{method} {path} is missing responses.")
            continue
        success_responses = [code for code in responses if str(code).startswith("2")]
        if not success_responses:
            errors.append(f"{method} {path} is missing a success response.")
        for status_code in ("400", "401", "403", "404", "409", "422"):
            response = responses.get(status_code)
            if not isinstance(response, dict):
                continue
            content = response.get("content")
            schema_ref = None
            if isinstance(content, dict):
                json_content = content.get("application/json")
                if isinstance(json_content, dict):
                    schema_ref = json_content.get("schema")
            if schema_ref != {"$ref": "#/components/schemas/ErrorResponse"}:
                errors.append(f"{method} {path} has non-standard {status_code} error response.")

    components = schema.get("components", {})
    security_schemes = components.get("securitySchemes", {}) if isinstance(components, dict) else {}
    access_cookie_scheme = security_schemes.get("AccessTokenCookie")
    if not isinstance(access_cookie_scheme, dict):
        errors.append("AccessTokenCookie security scheme is missing.")
    else:
        if access_cookie_scheme.get("type") != "apiKey":
            errors.append("AccessTokenCookie security scheme must use apiKey type.")
        if access_cookie_scheme.get("in") != "cookie":
            errors.append("AccessTokenCookie security scheme must be in cookie.")

    text = serialize_openapi(schema).lower()
    found_sensitive = sorted(item for item in FORBIDDEN_OPENAPI_STRINGS if item in text)
    if found_sensitive:
        errors.append(f"Sensitive internal field(s) found: {', '.join(found_sensitive)}")

    return errors


def check_file_drift(serialized_schema: str) -> list[str]:
    if not OUTPUT_FILE.exists():
        return [f"{OUTPUT_FILE} does not exist. Run python -m app.scripts.export_openapi"]
    current = OUTPUT_FILE.read_text(encoding="utf-8")
    if current == serialized_schema:
        return []
    diff = "\n".join(
        difflib.unified_diff(
            current.splitlines(),
            serialized_schema.splitlines(),
            fromfile="openapi.json",
            tofile="generated",
            lineterm="",
            n=3,
        )
    )
    preview = "\n".join(diff.splitlines()[:80])
    return [
        "OpenAPI contract is out of date. Run python -m app.scripts.export_openapi",
        preview,
    ]


def main() -> None:
    parser = argparse.ArgumentParser(description="Validate generated OpenAPI contract.")
    parser.add_argument("--check-file", action="store_true", help="Fail if openapi.json differs from generated schema.")
    args = parser.parse_args()

    schema = get_openapi_schema()
    serialized = serialize_openapi(schema)
    errors = validate_openapi_schema(schema)
    if args.check_file:
        errors.extend(check_file_drift(serialized))

    if errors:
        for error in errors:
            print(error, file=sys.stderr)
        raise SystemExit(1)

    path_count, schema_count = schema_counts(schema)
    print(f"OpenAPI check ok paths={path_count} schemas={schema_count}")


if __name__ == "__main__":
    main()
