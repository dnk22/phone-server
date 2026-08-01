from __future__ import annotations

import logging
from typing import Any

from fastapi import FastAPI, Request, status
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse

from app.core.error_codes import ErrorCode
from app.shared.schemas import ErrorDetail, ErrorResponse

logger = logging.getLogger(__name__)


class AppException(Exception):
    def __init__(
        self,
        *,
        code: ErrorCode,
        message: str,
        status_code: int = status.HTTP_400_BAD_REQUEST,
        field: str | None = None,
        details: dict[str, Any] | None = None,
    ) -> None:
        self.code = code
        self.message = message
        self.status_code = status_code
        self.field = field
        self.details = details
        super().__init__(message)


class NotFoundException(AppException):
    def __init__(
        self,
        message: str = "Resource not found.",
        *,
        code: ErrorCode = ErrorCode.NOT_FOUND,
        **kwargs: Any,
    ) -> None:
        super().__init__(code=code, message=message, status_code=status.HTTP_404_NOT_FOUND, **kwargs)


class ConflictException(AppException):
    def __init__(
        self,
        message: str = "Resource conflict.",
        *,
        code: ErrorCode = ErrorCode.CONFLICT,
        **kwargs: Any,
    ) -> None:
        super().__init__(code=code, message=message, status_code=status.HTTP_409_CONFLICT, **kwargs)


class ForbiddenException(AppException):
    def __init__(
        self,
        message: str = "Forbidden.",
        *,
        code: ErrorCode = ErrorCode.FORBIDDEN,
        **kwargs: Any,
    ) -> None:
        super().__init__(code=code, message=message, status_code=status.HTTP_403_FORBIDDEN, **kwargs)


class UnauthorizedException(AppException):
    def __init__(
        self,
        message: str = "Unauthorized.",
        *,
        code: ErrorCode = ErrorCode.UNAUTHORIZED,
        **kwargs: Any,
    ) -> None:
        super().__init__(code=code, message=message, status_code=status.HTTP_401_UNAUTHORIZED, **kwargs)


class BusinessValidationException(AppException):
    def __init__(self, message: str = "Validation error.", **kwargs: Any) -> None:
        super().__init__(
            code=ErrorCode.VALIDATION_ERROR,
            message=message,
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            **kwargs,
        )


def register_exception_handlers(app: FastAPI) -> None:
    @app.exception_handler(AppException)
    async def app_exception_handler(request: Request, exc: AppException) -> JSONResponse:
        error = ErrorResponse(
            error=ErrorDetail(
                code=exc.code,
                message=exc.message,
                field=exc.field,
                details=exc.details,
            )
        )
        return JSONResponse(status_code=exc.status_code, content=error.model_dump(mode="json"))

    @app.exception_handler(RequestValidationError)
    async def validation_exception_handler(request: Request, exc: RequestValidationError) -> JSONResponse:
        error = ErrorResponse(
            error=ErrorDetail(
                code=ErrorCode.VALIDATION_ERROR,
                message="Request validation failed.",
                details={"errors": exc.errors()},
            )
        )
        return JSONResponse(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, content=error.model_dump(mode="json"))

    @app.exception_handler(Exception)
    async def unhandled_exception_handler(request: Request, exc: Exception) -> JSONResponse:
        logger.exception("Unhandled application error.")
        error = ErrorResponse(
            error=ErrorDetail(
                code=ErrorCode.INTERNAL_ERROR,
                message="Internal server error.",
            )
        )
        return JSONResponse(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, content=error.model_dump(mode="json"))
