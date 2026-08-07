from __future__ import annotations

from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.rbac import repository
from app.modules.rbac.schemas import PermissionResolveRequest, PermissionResolveResponse, ResolvedPermissionItem


async def resolve_permissions(session: AsyncSession, payload: PermissionResolveRequest) -> PermissionResolveResponse:
    rows = await repository.get_permissions_with_features_by_codes(session, set(payload.permission_codes))
    by_code = {permission.code: (permission, feature) for permission, feature in rows}
    items: list[ResolvedPermissionItem] = []
    for code in payload.permission_codes:
        row = by_code.get(code)
        if row is None:
            continue
        permission, feature = row
        items.append(ResolvedPermissionItem(code=permission.code, name=permission.name, description=permission.description, is_active=permission.is_active, feature_code=feature.code, feature_name=feature.name))
    return PermissionResolveResponse(items=items)
