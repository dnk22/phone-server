from __future__ import annotations

from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, Request, Response, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import get_settings
from app.core.error_codes import ErrorCode
from app.core.exceptions import AppException, UnauthorizedException
from app.database.session import get_db_session
from app.modules.identity.dependencies import AuthContext, get_auth_context
from app.modules.identity import service
from app.modules.identity.schemas import (
    ForgotPasswordRequest,
    LoginRequest,
    LoginResponse,
    RefreshResponse,
    ResetPasswordRequest,
    SessionPublic,
    UserPublic,
    UserRegisterRequest,
    VerifyResetTokenRequest,
    VerifyResetTokenResponse,
)
from app.shared.schemas import ErrorResponse, MessageResponse

router = APIRouter(prefix="/auth", tags=["Auth"])


def _cookie_max_age_seconds() -> int:
    return get_settings().REFRESH_TOKEN_EXPIRE_DAYS * 24 * 60 * 60


def _set_refresh_cookie(response: Response, token: str) -> None:
    settings = get_settings()
    response.set_cookie(
        key=settings.REFRESH_TOKEN_COOKIE_NAME,
        value=token,
        max_age=_cookie_max_age_seconds(),
        httponly=True,
        secure=settings.COOKIE_SECURE,
        samesite=settings.COOKIE_SAMESITE.lower(),
        domain=settings.COOKIE_DOMAIN or None,
        path=settings.COOKIE_PATH,
    )


def _delete_refresh_cookie(response: Response) -> None:
    settings = get_settings()
    response.delete_cookie(
        key=settings.REFRESH_TOKEN_COOKIE_NAME,
        secure=settings.COOKIE_SECURE,
        samesite=settings.COOKIE_SAMESITE.lower(),
        domain=settings.COOKIE_DOMAIN or None,
        path=settings.COOKIE_PATH,
    )


def _truncate(value: str | None, max_length: int) -> str | None:
    if value is None:
        return None
    return value[:max_length]


def _client_info(request: Request) -> service.ClientSessionInfo:
    return service.ClientSessionInfo(
        device_id=_truncate(request.headers.get("X-Device-Id"), 255),
        device_name=_truncate(request.headers.get("X-Device-Name"), 255),
        ip_address=_truncate(request.client.host if request.client else None, 64),
        user_agent=_truncate(request.headers.get("User-Agent"), 500),
    )


@router.post(
    "/register",
    response_model=UserPublic,
    status_code=status.HTTP_201_CREATED,
    operation_id="registerUser",
    responses={409: {"model": ErrorResponse}, 403: {"model": ErrorResponse}},
)
async def register_user(
    payload: UserRegisterRequest,
    db_session: Annotated[AsyncSession, Depends(get_db_session)],
) -> UserPublic:
    user = await service.register_user(db_session, payload)
    return UserPublic.model_validate(user)


@router.post(
    "/login",
    response_model=LoginResponse,
    operation_id="loginUser",
    responses={401: {"model": ErrorResponse}, 403: {"model": ErrorResponse}},
)
async def login_user(
    payload: LoginRequest,
    request: Request,
    response: Response,
    db_session: Annotated[AsyncSession, Depends(get_db_session)],
) -> LoginResponse:
    result = await service.login_user(db_session, payload, _client_info(request))
    _set_refresh_cookie(response, result.refresh_token)
    return LoginResponse(
        access_token=result.access_token,
        expires_in=result.expires_in,
        user=UserPublic.model_validate(result.user),
    )


@router.post(
    "/forgot-password",
    response_model=MessageResponse,
    operation_id="requestPasswordReset",
)
async def request_password_reset(
    payload: ForgotPasswordRequest,
    request: Request,
    db_session: Annotated[AsyncSession, Depends(get_db_session)],
) -> MessageResponse:
    message = await service.request_password_reset(db_session, payload, _client_info(request))
    return MessageResponse(message=message)


@router.post(
    "/verify-reset-token",
    response_model=VerifyResetTokenResponse,
    operation_id="verifyPasswordResetToken",
)
async def verify_password_reset_token(
    payload: VerifyResetTokenRequest,
    db_session: Annotated[AsyncSession, Depends(get_db_session)],
) -> VerifyResetTokenResponse:
    valid = await service.verify_password_reset_token(db_session, payload.token)
    return VerifyResetTokenResponse(valid=valid)


@router.post(
    "/reset-password",
    response_model=MessageResponse,
    operation_id="resetPassword",
    responses={400: {"model": ErrorResponse}},
)
async def reset_password(
    payload: ResetPasswordRequest,
    response: Response,
    db_session: Annotated[AsyncSession, Depends(get_db_session)],
) -> MessageResponse:
    message = await service.reset_password(db_session, payload)
    _delete_refresh_cookie(response)
    return MessageResponse(message=message)


@router.post(
    "/refresh",
    response_model=RefreshResponse,
    operation_id="refreshAccessToken",
    responses={401: {"model": ErrorResponse}, 403: {"model": ErrorResponse}},
)
async def refresh_access_token(
    request: Request,
    response: Response,
    db_session: Annotated[AsyncSession, Depends(get_db_session)],
) -> RefreshResponse:
    refresh_token = request.cookies.get(get_settings().REFRESH_TOKEN_COOKIE_NAME)
    if not refresh_token:
        _delete_refresh_cookie(response)
        raise UnauthorizedException(
            message="Refresh token is missing.",
            code=ErrorCode.REFRESH_TOKEN_MISSING,
        )

    try:
        result = await service.refresh_session(db_session, refresh_token)
    except AppException as exc:
        if exc.code in {
            ErrorCode.REFRESH_TOKEN_INVALID,
            ErrorCode.REFRESH_TOKEN_EXPIRED,
            ErrorCode.SESSION_NOT_FOUND,
        }:
            _delete_refresh_cookie(response)
        raise

    _set_refresh_cookie(response, result.refresh_token)
    return RefreshResponse(access_token=result.access_token, expires_in=result.expires_in)


@router.post(
    "/logout",
    response_model=MessageResponse,
    operation_id="logoutCurrentSession",
    responses={401: {"model": ErrorResponse}},
)
async def logout_current_session(
    response: Response,
    auth_context: Annotated[AuthContext, Depends(get_auth_context)],
    db_session: Annotated[AsyncSession, Depends(get_db_session)],
) -> MessageResponse:
    await service.logout_current_session(db_session, auth_context.session)
    _delete_refresh_cookie(response)
    return MessageResponse(message="Logged out.")


@router.post(
    "/logout-all",
    response_model=MessageResponse,
    operation_id="logoutAllSessions",
    responses={401: {"model": ErrorResponse}},
)
async def logout_all_sessions(
    response: Response,
    auth_context: Annotated[AuthContext, Depends(get_auth_context)],
    db_session: Annotated[AsyncSession, Depends(get_db_session)],
) -> MessageResponse:
    await service.logout_all_sessions(db_session, auth_context.user)
    _delete_refresh_cookie(response)
    return MessageResponse(message="Logged out from all sessions.")


@router.get(
    "/me",
    response_model=UserPublic,
    operation_id="getCurrentUser",
    responses={401: {"model": ErrorResponse}},
)
async def get_current_user(
    auth_context: Annotated[AuthContext, Depends(get_auth_context)],
) -> UserPublic:
    return UserPublic.model_validate(auth_context.user)


@router.get(
    "/sessions",
    response_model=list[SessionPublic],
    operation_id="listCurrentUserSessions",
    responses={401: {"model": ErrorResponse}},
)
async def list_current_user_sessions(
    auth_context: Annotated[AuthContext, Depends(get_auth_context)],
    db_session: Annotated[AsyncSession, Depends(get_db_session)],
) -> list[SessionPublic]:
    sessions = await service.list_current_user_sessions(db_session, user=auth_context.user)
    return [
        SessionPublic.model_validate(user_session).model_copy(
            update={"is_current": user_session.id == auth_context.session_id}
        )
        for user_session in sessions
    ]


@router.delete(
    "/sessions/{session_id}",
    response_model=MessageResponse,
    operation_id="revokeCurrentUserSession",
    responses={401: {"model": ErrorResponse}, 404: {"model": ErrorResponse}},
)
async def revoke_current_user_session(
    session_id: UUID,
    response: Response,
    auth_context: Annotated[AuthContext, Depends(get_auth_context)],
    db_session: Annotated[AsyncSession, Depends(get_db_session)],
) -> MessageResponse:
    revoked_session = await service.revoke_current_user_session(
        db_session,
        user=auth_context.user,
        target_session_id=session_id,
    )
    if revoked_session.id == auth_context.session_id:
        _delete_refresh_cookie(response)
    return MessageResponse(message="Session revoked.")
