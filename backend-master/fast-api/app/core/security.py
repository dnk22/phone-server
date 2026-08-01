from __future__ import annotations

import hmac
import secrets
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from uuid import UUID

import jwt
from pwdlib import PasswordHash

from app.core.config import get_settings

password_hash = PasswordHash.recommended()


@dataclass(frozen=True)
class AccessTokenPayload:
    user_id: UUID
    session_id: UUID
    issued_at: datetime
    expires_at: datetime


class AccessTokenError(Exception):
    pass


class AccessTokenExpiredError(AccessTokenError):
    pass


def hash_password(password: str) -> str:
    return password_hash.hash(password)


def verify_password(password: str, hashed_password: str) -> bool:
    return password_hash.verify(password, hashed_password)


def create_access_token(user_id: UUID, session_id: UUID) -> str:
    settings = get_settings()
    issued_at = datetime.now(tz=UTC)
    expires_at = issued_at + timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES)
    payload = {
        "sub": str(user_id),
        "sid": str(session_id),
        "type": "access",
        "iat": issued_at,
        "exp": expires_at,
    }
    return jwt.encode(payload, settings.JWT_SECRET_KEY, algorithm=settings.JWT_ALGORITHM)


def decode_access_token(token: str) -> AccessTokenPayload:
    settings = get_settings()
    try:
        payload = jwt.decode(token, settings.JWT_SECRET_KEY, algorithms=[settings.JWT_ALGORITHM])
    except jwt.ExpiredSignatureError as exc:
        raise AccessTokenExpiredError("Access token has expired.") from exc
    except jwt.PyJWTError as exc:
        raise AccessTokenError("Access token is invalid.") from exc

    if payload.get("type") != "access":
        raise AccessTokenError("Access token type is invalid.")

    try:
        user_id = UUID(str(payload["sub"]))
        session_id = UUID(str(payload["sid"]))
        issued_at = datetime.fromtimestamp(int(payload["iat"]), tz=UTC)
        expires_at = datetime.fromtimestamp(int(payload["exp"]), tz=UTC)
    except (KeyError, TypeError, ValueError) as exc:
        raise AccessTokenError("Access token payload is invalid.") from exc

    return AccessTokenPayload(
        user_id=user_id,
        session_id=session_id,
        issued_at=issued_at,
        expires_at=expires_at,
    )


def generate_refresh_token() -> str:
    return secrets.token_urlsafe(64)


def hash_refresh_token(token: str) -> str:
    settings = get_settings()
    return hmac.digest(
        settings.REFRESH_TOKEN_HASH_SECRET.encode("utf-8"),
        token.encode("utf-8"),
        "sha256",
    ).hex()


def generate_password_reset_token() -> str:
    return secrets.token_urlsafe(64)


def hash_password_reset_token(token: str) -> str:
    settings = get_settings()
    return hmac.digest(
        settings.PASSWORD_RESET_TOKEN_HASH_SECRET.encode("utf-8"),
        token.encode("utf-8"),
        "sha256",
    ).hex()
