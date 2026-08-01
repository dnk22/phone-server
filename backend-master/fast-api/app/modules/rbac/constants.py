from __future__ import annotations

SUPER_ADMIN_ROLE_CODE = "super_admin"
DEFAULT_USER_ROLE_CODE = "user"


class CorePermissionCodes:
    USER_READ = "system.user.read"
    USER_CREATE = "system.user.create"
    USER_UPDATE = "system.user.update"
    USER_ACTIVATE = "system.user.activate"
    USER_DEACTIVATE = "system.user.deactivate"
    USER_ASSIGN_ROLE = "system.user.assign_role"
    USER_ASSIGN_PERMISSION = "system.user.assign_permission"
    USER_VIEW_SESSION = "system.user.view_session"
    USER_REVOKE_SESSION = "system.user.revoke_session"
    ROLE_READ = "system.role.read"
    ROLE_CREATE = "system.role.create"
    ROLE_UPDATE = "system.role.update"
    ROLE_DELETE = "system.role.delete"
    ROLE_ASSIGN_PERMISSION = "system.role.assign_permission"
    PERMISSION_READ = "system.permission.read"
    PERMISSION_CREATE = "system.permission.create"
    PERMISSION_UPDATE = "system.permission.update"
    PRODUCT_READ = "system.product.read"
    PRODUCT_CREATE = "system.product.create"
    PRODUCT_UPDATE = "system.product.update"
    FEATURE_READ = "system.feature.read"
    FEATURE_CREATE = "system.feature.create"
    FEATURE_UPDATE = "system.feature.update"
    PLAN_READ = "system.plan.read"
    PLAN_CREATE = "system.plan.create"
    PLAN_UPDATE = "system.plan.update"
    PLAN_ASSIGN_PERMISSION = "system.plan.assign_permission"
    SUBSCRIPTION_READ = "system.subscription.read"
    SUBSCRIPTION_CREATE = "system.subscription.create"
    SUBSCRIPTION_UPDATE = "system.subscription.update"
    MENU_READ = "system.menu.read"
    MENU_CREATE = "system.menu.create"
    MENU_UPDATE = "system.menu.update"
    MENU_DELETE = "system.menu.delete"
    MENU_ASSIGN_PERMISSION = "system.menu.assign_permission"
    SESSION_READ_OWN = "system.session.read_own"
    SESSION_REVOKE_OWN = "system.session.revoke_own"
    PROFILE_READ_OWN = "system.profile.read_own"
    PROFILE_UPDATE_OWN = "system.profile.update_own"


CORE_PERMISSION_CODES = {
    value
    for key, value in CorePermissionCodes.__dict__.items()
    if key.isupper() and isinstance(value, str)
}

DEFAULT_USER_PERMISSION_CODES = {
    CorePermissionCodes.PROFILE_READ_OWN,
    CorePermissionCodes.PROFILE_UPDATE_OWN,
    CorePermissionCodes.SESSION_READ_OWN,
    CorePermissionCodes.SESSION_REVOKE_OWN,
}

SYSTEM_ROLE_CODES = {
    SUPER_ADMIN_ROLE_CODE,
    DEFAULT_USER_ROLE_CODE,
}
