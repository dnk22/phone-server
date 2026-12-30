from __future__ import annotations

from fastapi import APIRouter, status
from fastapi.responses import JSONResponse

from app.core.config import get_settings
from app.core.error_codes import ErrorCode
from app.database.session import check_database_connection
from app.modules.automation.router import router as automation_router
from app.modules.catalog.admin_router import (
    features_router,
    plans_router,
    products_router,
)
from app.modules.catalog.router import router as catalog_router
from app.modules.identity.admin_router import router as identity_admin_router
from app.modules.identity.router import router as auth_router
from app.modules.infrastructure import ingress
from app.modules.infrastructure import router as infrastructure
from app.modules.infrastructure.usb_links import router as usb_links_router
from app.modules.infrastructure.network_policy import internal_router as network_internal_router
from app.modules.multimedia.router import router as multimedia_router
from app.modules.navigation.admin_router import menu_groups_router
from app.modules.navigation.admin_router import router as navigation_admin_router
from app.modules.navigation.router import router as navigation_router
from app.modules.rbac.admin_router import permissions_router
from app.modules.rbac.router import router as rbac_router
from app.modules.subscription.admin_router import router as subscription_admin_router
from app.modules.subscription.router import router as subscription_router
from app.shared.schemas import HealthResponse, ReadyResponse

api_router = APIRouter()
api_router.include_router(ingress.router)
api_router.include_router(usb_links_router)
api_router.include_router(network_internal_router)
api_router.include_router(infrastructure.router, prefix=get_settings().API_V1_PREFIX)
api_router.include_router(auth_router, prefix=get_settings().API_V1_PREFIX)
api_router.include_router(rbac_router, prefix=get_settings().API_V1_PREFIX)
api_router.include_router(identity_admin_router, prefix=get_settings().API_V1_PREFIX)
api_router.include_router(permissions_router, prefix=get_settings().API_V1_PREFIX)
api_router.include_router(products_router, prefix=get_settings().API_V1_PREFIX)
api_router.include_router(features_router, prefix=get_settings().API_V1_PREFIX)
api_router.include_router(plans_router, prefix=get_settings().API_V1_PREFIX)
api_router.include_router(
    subscription_admin_router, prefix=get_settings().API_V1_PREFIX
)
api_router.include_router(catalog_router, prefix=get_settings().API_V1_PREFIX)
api_router.include_router(subscription_router, prefix=get_settings().API_V1_PREFIX)
api_router.include_router(navigation_admin_router, prefix=get_settings().API_V1_PREFIX)
api_router.include_router(menu_groups_router, prefix=get_settings().API_V1_PREFIX)
api_router.include_router(navigation_router, prefix=get_settings().API_V1_PREFIX)
api_router.include_router(automation_router, prefix=get_settings().API_V1_PREFIX)
api_router.include_router(multimedia_router, prefix=get_settings().API_V1_PREFIX)


@api_router.get(
    "/health",
    response_model=HealthResponse,
    operation_id="getHealth",
    tags=["Health"],
    summary="Get health status",
)
async def health() -> HealthResponse:
    settings = get_settings()
    database_ok = await check_database_connection()

    return HealthResponse(
        status="ok",
        app=settings.APP_NAME,
        environment=settings.APP_ENV,
        database="ok" if database_ok else "unavailable",
    )


@api_router.get(
    "/ready",
    response_model=ReadyResponse,
    operation_id="getReadiness",
    tags=["Health"],
    summary="Get readiness status",
    responses={503: {"model": ReadyResponse}},
)
async def ready() -> ReadyResponse | JSONResponse:
    database_ok = await check_database_connection()
    response = ReadyResponse(
        status="ready" if database_ok else "unavailable",
        database="ok" if database_ok else "unavailable",
    )
    if database_ok:
        return response

    return JSONResponse(
        status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
        content={
            "status": response.status,
            "database": response.database,
            "code": ErrorCode.DATABASE_UNAVAILABLE.value,
        },
    )
