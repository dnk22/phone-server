from __future__ import annotations

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.error_codes import ErrorCode
from app.core.exceptions import NotFoundException
from app.modules.rbac import repository
from app.modules.rbac.schemas import PermissionResolveRequest, PermissionResolveResponse, ResolvedPermissionItem


async def resolve_permissions(session: AsyncSession, payload: PermissionResolveRequest) -> PermissionResolveResponse:
    result = await repository.resolve_permissions_by_product_code(session, payload.product_code)
    if result is None:
        raise NotFoundException(message="Product not found.", code=ErrorCode.PRODUCT_NOT_FOUND)
    _, rows = result
    return PermissionResolveResponse(
        items=[
            ResolvedPermissionItem(
                code=permission.code,
                name=permission.name,
                description=permission.description,
                is_active=permission.is_active,
                feature_code=feature.code,
                feature_name=feature.name,
            )
            for permission, feature in rows
        ]
    )
