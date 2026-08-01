from __future__ import annotations

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from pydantic import EmailStr, TypeAdapter
from sqlalchemy.ext.asyncio import AsyncSession

from app.database.session import get_sessionmaker

_EMAIL_ADAPTER = TypeAdapter(EmailStr)


@asynccontextmanager
async def cli_session() -> AsyncIterator[AsyncSession]:
    session = get_sessionmaker()()
    try:
        yield session
    finally:
        await session.close()


def normalize_email(email: str) -> str:
    normalized = email.strip().lower()
    _EMAIL_ADAPTER.validate_python(normalized)
    return normalized


def validate_password(password: str) -> None:
    if password != password.strip():
        raise ValueError("Password must not start or end with whitespace.")
    if not password.strip():
        raise ValueError("Password must not be empty or whitespace only.")
    if len(password) < 8:
        raise ValueError("Password must be at least 8 characters.")
    if len(password) > 128:
        raise ValueError("Password must be at most 128 characters.")


def mask_email(email: str) -> str:
    local, separator, domain = email.partition("@")
    if not separator:
        return "***"
    if len(local) <= 2:
        masked_local = local[:1] + "***"
    else:
        masked_local = f"{local[:2]}***"
    return f"{masked_local}@{domain}"
