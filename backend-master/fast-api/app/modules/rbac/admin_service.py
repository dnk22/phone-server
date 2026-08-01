from __future__ import annotations

from math import ceil
from uuid import UUID

from fastapi import status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.error_codes import ErrorCode
from app.core.exceptions import AppException, ConflictException, NotFoundException
from app.database.mixins import utc_now
from app.modules.catalog import repository as catalog_repository
from app.modules.identity import repository as identity_repository
from app.modules.rbac import repository
from app.modules.rbac.constants import CORE_PERMISSION_CODES
from app.modules.rbac.models import Permission, Role
from app.modules.rbac.schemas import (
    PermissionCreate,
    PermissionDetail,
    PermissionListItem,
    PermissionPublic,
    PermissionUpdate,
    RoleCreate,
    RoleDetail,
    RoleListItem,
    RolePermissionAssignmentRequest,
    RolePermissionDetail,
    RolePublic,
    RoleUpdate,
)
from app.shared.schemas import PageMeta, PageResponse


def _page_meta(*, page: int, page_size: int, total: int) -> PageMeta:
    return PageMeta(
        page=page,
        page_size=page_size,
        total=total,
        total_pages=ceil(total / page_size) if total else 0,
    )


def _role_not_found() -> NotFoundException:
    return NotFoundException(message="Role not found.", code=ErrorCode.ROLE_NOT_FOUND)


def _permission_not_found() -> NotFoundException:
    return NotFoundException(message="Permission not found.", code=ErrorCode.PERMISSION_NOT_FOUND)


async def _get_role_or_raise(session: AsyncSession, role_id: UUID) -> Role:
    role = await repository.get_role_by_id(session, role_id)
    if role is None:
        raise _role_not_found()
    return role


async def _get_permission_or_raise(session: AsyncSession, permission_id: UUID) -> Permission:
    permission = await repository.get_permission_by_id(session, permission_id)
    if permission is None:
        raise _permission_not_found()
    return permission


def _normalize_code(code: str) -> str:
    return code.strip().lower()


def _normalize_optional(value: str | None) -> str | None:
    if value is None:
        return None
    stripped = value.strip()
    return stripped or None


async def _ensure_active_grants_all_user_remains(session: AsyncSession) -> None:
    now = utc_now()
    await identity_repository.lock_active_grants_all_assignments(session, now=now)
    if await identity_repository.count_active_grants_all_users(session, now=now) <= 0:
        raise ConflictException(
            message="At least one active grants-all user is required.",
            code=ErrorCode.LAST_ACTIVE_SUPER_ADMIN_REQUIRED,
        )


async def _role_detail(session: AsyncSession, role: Role) -> RoleDetail:
    return RoleDetail(
        **RolePublic.model_validate(role).model_dump(),
        permission_count=await repository.count_role_permissions(session, role_id=role.id),
        assigned_user_count=await repository.count_role_user_assignments(session, role_id=role.id),
    )


async def list_roles(
    session: AsyncSession,
    *,
    page: int,
    page_size: int,
    search: str | None,
    is_active: bool | None,
    is_system: bool | None,
) -> PageResponse[RoleListItem]:
    normalized_search = _normalize_optional(search)
    total = await repository.count_roles(
        session,
        search=normalized_search,
        is_active=is_active,
        is_system=is_system,
    )
    roles = await repository.list_roles(
        session,
        page=page,
        page_size=page_size,
        search=normalized_search,
        is_active=is_active,
        is_system=is_system,
    )
    return PageResponse(
        items=[RoleListItem.model_validate(role) for role in roles],
        meta=_page_meta(page=page, page_size=page_size, total=total),
    )


async def create_role(session: AsyncSession, payload: RoleCreate) -> RolePublic:
    code = _normalize_code(payload.code)
    async with session.begin():
        if await repository.get_role_by_code(session, code):
            raise ConflictException(
                message="Role code already exists.",
                code=ErrorCode.ROLE_CODE_ALREADY_EXISTS,
                field="code",
            )
        role = await repository.create_role(
            session,
            code=code,
            name=payload.name,
            description=payload.description,
            is_active=payload.is_active,
        )
    return RolePublic.model_validate(role)


async def get_role_detail(session: AsyncSession, *, role_id: UUID) -> RoleDetail:
    role = await _get_role_or_raise(session, role_id)
    return await _role_detail(session, role)


async def update_role(session: AsyncSession, *, role_id: UUID, payload: RoleUpdate) -> RoleDetail:
    changes = payload.model_dump(exclude_unset=True)
    if not changes:
        raise AppException(
            code=ErrorCode.VALIDATION_ERROR,
            message="Update payload cannot be empty.",
            status_code=status.HTTP_400_BAD_REQUEST,
        )
    async with session.begin():
        role = await _get_role_or_raise(session, role_id)
        if role.is_system and changes.get("is_active") is False:
            raise ConflictException(
                message="System roles cannot be deactivated.",
                code=ErrorCode.SYSTEM_ROLE_PROTECTED,
            )
        updated = await repository.update_role(
            session,
            role,
            name=changes.get("name"),
            description=changes.get("description"),
            update_description="description" in changes,
            is_active=changes.get("is_active"),
        )
        if role.grants_all_permissions and changes.get("is_active") is False:
            await _ensure_active_grants_all_user_remains(session)
    return await _role_detail(session, updated)


async def delete_role(session: AsyncSession, *, role_id: UUID) -> str:
    async with session.begin():
        role = await _get_role_or_raise(session, role_id)
        if role.is_system:
            raise ConflictException(message="System roles cannot be deleted.", code=ErrorCode.SYSTEM_ROLE_PROTECTED)
        if role.grants_all_permissions:
            raise ConflictException(
                message="Grants-all roles cannot be deleted.",
                code=ErrorCode.ROLE_GRANTS_ALL_PERMISSIONS,
            )
        if await repository.role_has_user_assignments(session, role_id=role.id):
            raise ConflictException(message="Role is assigned to users.", code=ErrorCode.ROLE_IN_USE)
        await repository.delete_role(session, role)
    return "Role deleted."


async def get_role_permissions(session: AsyncSession, *, role_id: UUID) -> list[RolePermissionDetail]:
    await _get_role_or_raise(session, role_id)
    rows = await repository.list_role_permissions(session, role_id=role_id)
    return [
        RolePermissionDetail(
            role_id=role_permission.role_id,
            permission_id=role_permission.permission_id,
            permission_code=permission.code,
            permission_name=permission.name,
            resource=permission.resource,
            action=permission.action,
            is_active=permission.is_active,
            created_at=role_permission.created_at,
        )
        for role_permission, permission in rows
    ]


async def replace_role_permissions(
    session: AsyncSession,
    *,
    role_id: UUID,
    payload: RolePermissionAssignmentRequest,
) -> list[RolePermissionDetail]:
    permission_ids = set(payload.permission_ids)
    async with session.begin():
        role = await _get_role_or_raise(session, role_id)
        if role.grants_all_permissions:
            raise ConflictException(
                message="Grants-all roles do not use role permission mappings.",
                code=ErrorCode.ROLE_GRANTS_ALL_PERMISSIONS,
            )
        permissions = await repository.get_permissions_by_ids(session, permission_ids)
        permissions_by_id = {permission.id: permission for permission in permissions}
        if permission_ids - set(permissions_by_id):
            raise AppException(
                code=ErrorCode.INVALID_PERMISSION_ASSIGNMENT,
                message="One or more permissions do not exist.",
                status_code=status.HTTP_400_BAD_REQUEST,
            )
        if any(not permission.is_active for permission in permissions):
            raise AppException(
                code=ErrorCode.INVALID_PERMISSION_ASSIGNMENT,
                message="Cannot assign inactive permissions.",
                status_code=status.HTTP_400_BAD_REQUEST,
            )
        await repository.replace_role_permissions(session, role_id=role.id, permission_ids=permission_ids)
    return await get_role_permissions(session, role_id=role_id)


async def list_permissions(
    session: AsyncSession,
    *,
    page: int,
    page_size: int,
    search: str | None,
    is_active: bool | None,
    product_id: UUID | None,
    feature_id: UUID | None,
    resource: str | None,
    action: str | None,
) -> PageResponse[PermissionListItem]:
    normalized_search = _normalize_optional(search)
    normalized_resource = _normalize_code(resource) if resource else None
    normalized_action = _normalize_code(action) if action else None
    total = await repository.count_permissions(
        session,
        search=normalized_search,
        is_active=is_active,
        product_id=product_id,
        feature_id=feature_id,
        resource=normalized_resource,
        action=normalized_action,
    )
    permissions = await repository.list_permissions(
        session,
        page=page,
        page_size=page_size,
        search=normalized_search,
        is_active=is_active,
        product_id=product_id,
        feature_id=feature_id,
        resource=normalized_resource,
        action=normalized_action,
    )
    return PageResponse(
        items=[PermissionListItem.model_validate(permission) for permission in permissions],
        meta=_page_meta(page=page, page_size=page_size, total=total),
    )


async def _validate_permission_product_feature(
    session: AsyncSession,
    *,
    product_id: UUID | None,
    feature_id: UUID | None,
) -> tuple[UUID | None, UUID | None]:
    if feature_id is None:
        if product_id is not None and await catalog_repository.get_product_by_id(session, product_id) is None:
            raise AppException(
                code=ErrorCode.INVALID_PERMISSION_PRODUCT_FEATURE,
                message="Product does not exist.",
                status_code=status.HTTP_400_BAD_REQUEST,
                field="product_id",
            )
        return product_id, feature_id

    feature = await catalog_repository.get_feature_by_id(session, feature_id)
    if feature is None:
        raise AppException(
            code=ErrorCode.INVALID_PERMISSION_PRODUCT_FEATURE,
            message="Feature does not exist.",
            status_code=status.HTTP_400_BAD_REQUEST,
            field="feature_id",
        )
    if product_id is not None and feature.product_id != product_id:
        raise AppException(
            code=ErrorCode.INVALID_PERMISSION_PRODUCT_FEATURE,
            message="Feature does not belong to product.",
            status_code=status.HTTP_400_BAD_REQUEST,
            field="feature_id",
        )
    return feature.product_id, feature_id


async def create_permission(session: AsyncSession, payload: PermissionCreate) -> PermissionPublic:
    code = _normalize_code(payload.code)
    resource = _normalize_code(payload.resource)
    action = _normalize_code(payload.action)
    async with session.begin():
        if await repository.get_permission_by_code(session, code):
            raise ConflictException(
                message="Permission code already exists.",
                code=ErrorCode.PERMISSION_CODE_ALREADY_EXISTS,
                field="code",
            )
        product_id, feature_id = await _validate_permission_product_feature(
            session,
            product_id=payload.product_id,
            feature_id=payload.feature_id,
        )
        permission = await repository.create_permission(
            session,
            code=code,
            name=payload.name,
            description=payload.description,
            resource=resource,
            action=action,
            is_active=payload.is_active,
            product_id=product_id,
            feature_id=feature_id,
        )
    return PermissionPublic.model_validate(permission)


async def get_permission_detail(session: AsyncSession, *, permission_id: UUID) -> PermissionDetail:
    permission = await _get_permission_or_raise(session, permission_id)
    return PermissionDetail.model_validate(permission)


async def update_permission(
    session: AsyncSession,
    *,
    permission_id: UUID,
    payload: PermissionUpdate,
) -> PermissionPublic:
    changes = payload.model_dump(exclude_unset=True)
    if not changes:
        raise AppException(
            code=ErrorCode.VALIDATION_ERROR,
            message="Update payload cannot be empty.",
            status_code=status.HTTP_400_BAD_REQUEST,
        )
    async with session.begin():
        permission = await _get_permission_or_raise(session, permission_id)
        if permission.code in CORE_PERMISSION_CODES:
            protected_fields = {"resource", "action", "is_active", "product_id", "feature_id"} & set(changes)
            if protected_fields:
                raise ConflictException(
                    message="Core permission contract is protected.",
                    code=ErrorCode.CORE_PERMISSION_PROTECTED,
                )
        product_id = changes.get("product_id", permission.product_id)
        feature_id = changes.get("feature_id", permission.feature_id)
        if "product_id" in changes or "feature_id" in changes:
            product_id, feature_id = await _validate_permission_product_feature(
                session,
                product_id=product_id,
                feature_id=feature_id,
            )
        updated = await repository.update_permission(
            session,
            permission,
            name=changes.get("name"),
            description=changes.get("description"),
            update_description="description" in changes,
            resource=_normalize_code(changes["resource"]) if "resource" in changes else None,
            action=_normalize_code(changes["action"]) if "action" in changes else None,
            is_active=changes.get("is_active"),
            product_id=product_id,
            feature_id=feature_id,
            update_product_id="product_id" in changes or "feature_id" in changes,
            update_feature_id="product_id" in changes or "feature_id" in changes,
        )
    return PermissionPublic.model_validate(updated)
