from __future__ import annotations

from fastapi import Response

from app.core.config import get_settings


def _cookie_domain() -> str | None:
    return get_settings().COOKIE_DOMAIN or None


def _cookie_samesite() -> str:
    return get_settings().COOKIE_SAMESITE.lower()


def _access_token_max_age_seconds() -> int:
    return get_settings().ACCESS_TOKEN_EXPIRE_MINUTES * 60


def _refresh_token_max_age_seconds() -> int:
    return get_settings().REFRESH_TOKEN_EXPIRE_DAYS * 24 * 60 * 60


def set_access_token_cookie(response: Response, token: str) -> None:
    settings = get_settings()
    max_age = _access_token_max_age_seconds()
    response.set_cookie(
        key=settings.ACCESS_TOKEN_COOKIE_NAME,
        value=token,
        max_age=max_age,
        expires=max_age,
        httponly=True,
        secure=settings.COOKIE_SECURE,
        samesite=_cookie_samesite(),
        domain=_cookie_domain(),
        path=settings.ACCESS_TOKEN_COOKIE_PATH,
    )


def set_refresh_token_cookie(response: Response, token: str) -> None:
    settings = get_settings()
    max_age = _refresh_token_max_age_seconds()
    response.set_cookie(
        key=settings.REFRESH_TOKEN_COOKIE_NAME,
        value=token,
        max_age=max_age,
        expires=max_age,
        httponly=True,
        secure=settings.COOKIE_SECURE,
        samesite=_cookie_samesite(),
        domain=_cookie_domain(),
        path=settings.REFRESH_TOKEN_COOKIE_PATH,
    )


def delete_access_token_cookie(response: Response) -> None:
    settings = get_settings()
    response.delete_cookie(
        key=settings.ACCESS_TOKEN_COOKIE_NAME,
        secure=settings.COOKIE_SECURE,
        samesite=_cookie_samesite(),
        domain=_cookie_domain(),
        path=settings.ACCESS_TOKEN_COOKIE_PATH,
    )


def delete_refresh_token_cookie(response: Response) -> None:
    settings = get_settings()
    response.delete_cookie(
        key=settings.REFRESH_TOKEN_COOKIE_NAME,
        secure=settings.COOKIE_SECURE,
        samesite=_cookie_samesite(),
        domain=_cookie_domain(),
        path=settings.REFRESH_TOKEN_COOKIE_PATH,
    )


def delete_auth_cookies(response: Response) -> None:
    delete_access_token_cookie(response)
    delete_refresh_token_cookie(response)
