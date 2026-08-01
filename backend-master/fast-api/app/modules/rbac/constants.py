from __future__ import annotations

SUPER_ADMIN_ROLE_CODE = "super_admin"
DEFAULT_USER_ROLE_CODE = "user"

DEFAULT_USER_PERMISSION_CODES = {
    "system.profile.read_own",
    "system.profile.update_own",
    "system.session.read_own",
    "system.session.revoke_own",
}

SYSTEM_ROLE_CODES = {
    SUPER_ADMIN_ROLE_CODE,
    DEFAULT_USER_ROLE_CODE,
}
