from __future__ import annotations

from math import ceil
from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.error_codes import ErrorCode
from app.core.exceptions import (
    AppException,
    BusinessValidationException,
    NotFoundException,
)
from app.database.session import commit_or_rollback
from app.modules.catalog import repository as catalog_repository
from app.modules.catalog.models import Product
from app.modules.catalog.schemas import ProductSummary
from app.modules.rbac import repository
from app.modules.rbac.models import Permission
from app.modules.rbac.schemas import (
    PermissionDetail,
    PermissionListItem,
    PermissionPublic,
    PermissionUpdate,
)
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


def _product_not_found() -> NotFoundException:
    return NotFoundException(message="Product not found.", code=ErrorCode.PRODUCT_NOT_FOUND)


def _permission_response(
    permission: Permission,
    product: Product,
    schema: type[PermissionListItem] | type[PermissionDetail],
) -> PermissionListItem | PermissionDetail:
    return schema(
        **PermissionPublic.model_validate(permission).model_dump(),
        product=ProductSummary.model_validate(product, from_attributes=True),
    )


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
        items=[
            _permission_response(permission, product, PermissionListItem)
            for permission, product in permissions
        ],
        meta=_page_meta(page=page, page_size=page_size, total=total),
    )


async def get_permission_detail(session: AsyncSession, *, permission_id: UUID) -> PermissionDetail:
    row = await repository.get_permission_with_product_by_id(session, permission_id)
    if row is None:
        raise _permission_not_found()
    permission, product = row
    return _permission_response(permission, product, PermissionDetail)


async def update_permission(
    session: AsyncSession,
    *,
    permission_id: UUID,
    payload: PermissionUpdate,
) -> PermissionDetail:
    changes = payload.model_dump(exclude_unset=True)
    if not changes:
        raise AppException(
            code=ErrorCode.VALIDATION_ERROR,
            message="Update payload cannot be empty.",
        )
    for field in ("name", "product_id", "is_active"):
        if field in changes and changes[field] is None:
            raise BusinessValidationException(
                message=f"{field} cannot be null.",
                field=field,
            )
    if "name" in changes and not str(changes["name"]).strip():
        raise BusinessValidationException(message="name cannot be empty.", field="name")

    async with commit_or_rollback(session):
        row = await repository.get_permission_with_product_by_id(session, permission_id)
        if row is None:
            raise _permission_not_found()
        permission, product = row

        if "product_id" in changes and changes["product_id"] != permission.product_id:
            product = await catalog_repository.get_product_by_id(
                session,
                changes["product_id"],
            )
            if product is None:
                raise _product_not_found()

        permission = await repository.update_permission(session, permission, changes)

    return _permission_response(permission, product, PermissionDetail)
