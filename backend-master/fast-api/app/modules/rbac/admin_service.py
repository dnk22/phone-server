from __future__ import annotations

from math import ceil
from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.error_codes import ErrorCode
from app.core.exceptions import NotFoundException
from app.modules.rbac import repository
from app.modules.rbac.schemas import PermissionDetail, PermissionListItem
from app.shared.schemas import PageMeta, PageResponse


def _page_meta(*, page: int, page_size: int, total: int) -> PageMeta:
    return PageMeta(
        page=page,
        page_size=page_size,
        total=total,
        total_pages=ceil(total / page_size) if total else 0,
    )


def _normalize_optional(value: str | None) -> str | None:
    if value is None:
        return None
    stripped = value.strip()
    return stripped or None


def _permission_not_found() -> NotFoundException:
    return NotFoundException(message="Permission not found.", code=ErrorCode.PERMISSION_NOT_FOUND)


async def list_permissions(
    session: AsyncSession,
    *,
    page: int,
    page_size: int,
    search: str | None,
    is_active: bool | None,
    product_id: UUID | None,
) -> PageResponse[PermissionListItem]:
    normalized_search = _normalize_optional(search)
    total = await repository.count_permissions(
        session,
        search=normalized_search,
        is_active=is_active,
        product_id=product_id,
    )
    permissions = await repository.list_permissions(
        session,
        page=page,
        page_size=page_size,
        search=normalized_search,
        is_active=is_active,
        product_id=product_id,
    )
    return PageResponse(
        items=[PermissionListItem.model_validate(permission) for permission in permissions],
        meta=_page_meta(page=page, page_size=page_size, total=total),
    )


async def get_permission_detail(session: AsyncSession, *, permission_id: UUID) -> PermissionDetail:
    permission = await repository.get_permission_by_id(session, permission_id)
    if permission is None:
        raise _permission_not_found()
    return PermissionDetail.model_validate(permission)
