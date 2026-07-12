from __future__ import annotations


def validate_license_key(license_key: str | None) -> bool:
    return bool(license_key and license_key.strip())
