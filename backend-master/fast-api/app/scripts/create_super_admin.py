from __future__ import annotations

import argparse
import asyncio
import getpass
import logging

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.security import hash_password
from app.modules.identity.models import User
from app.modules.rbac.constants import SUPER_ADMIN_ROLE_CODE
from app.modules.rbac.models import Role, UserRole
from app.scripts.common import cli_session, mask_email, normalize_email, validate_password
from app.scripts.seed_core import ensure_core_seed

logger = logging.getLogger(__name__)


def _prompt_email() -> str:
    return input("Super admin email: ")


def _prompt_password() -> str:
    password = getpass.getpass("Password: ")
    confirmation = getpass.getpass("Confirm password: ")
    if password != confirmation:
        raise ValueError("Password confirmation does not match.")
    validate_password(password)
    return password


async def _load_super_admin_role(session: AsyncSession) -> Role:
    role = await session.scalar(select(Role).where(Role.code == SUPER_ADMIN_ROLE_CODE))
    if role is None:
        raise RuntimeError("super_admin role is missing after core seed.")
    if not role.is_system or not role.grants_all_permissions or not role.is_active:
        raise RuntimeError("super_admin role is not configured correctly after core seed.")
    return role


async def create_or_update_super_admin(
    *,
    email: str,
    full_name: str | None,
    reset_password: bool,
    activate_existing: bool,
) -> str:
    normalized_email = normalize_email(email)
    full_name = full_name.strip() if full_name else None
    if full_name == "":
        full_name = None

    async with cli_session() as session:
        async with session.begin():
            await ensure_core_seed(session)
            super_admin_role = await _load_super_admin_role(session)
            user = await session.scalar(select(User).where(User.email == normalized_email))

            password: str | None = None
            if user is None or reset_password:
                password = _prompt_password()

            created_user = False
            reset_existing_password = False
            activated_existing_user = False
            created_mapping = False

            if user is None:
                if password is None:
                    raise RuntimeError("Password is required when creating a super admin user.")
                user = User(
                    email=normalized_email,
                    username=None,
                    password_hash=hash_password(password),
                    full_name=full_name,
                    is_active=True,
                )
                session.add(user)
                await session.flush()
                created_user = True
            else:
                if reset_password and password is not None:
                    user.password_hash = hash_password(password)
                    reset_existing_password = True
                if not user.is_active and activate_existing:
                    user.is_active = True
                    activated_existing_user = True

            existing_mapping = await session.get(UserRole, (user.id, super_admin_role.id))
            if existing_mapping is None:
                session.add(
                    UserRole(
                        user_id=user.id,
                        role_id=super_admin_role.id,
                        assigned_by=None,
                        starts_at=None,
                        expires_at=None,
                    )
                )
                created_mapping = True

    masked_email = mask_email(normalized_email)
    if created_user:
        return f"Created super admin user {masked_email} and assigned role."
    if created_mapping:
        message = f"Assigned super_admin role to existing user {masked_email}."
    else:
        message = f"User {masked_email} is already a super admin."
    if reset_existing_password:
        message += " Password was reset."
    if activated_existing_user:
        message += " Existing user was activated."
    return message


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Create or grant the first super admin account.")
    parser.add_argument("--email", help="Super admin email. Password is still entered interactively.")
    parser.add_argument("--full-name", help="Full name for a newly created user.")
    parser.add_argument(
        "--reset-password",
        action="store_true",
        help="Reset password when the user already exists.",
    )
    parser.add_argument(
        "--activate-existing",
        action="store_true",
        help="Activate an existing inactive user while assigning the role.",
    )
    return parser


async def run(args: argparse.Namespace) -> int:
    raw_email = args.email or _prompt_email()
    message = await create_or_update_super_admin(
        email=raw_email,
        full_name=args.full_name,
        reset_password=args.reset_password,
        activate_existing=args.activate_existing,
    )
    print(message)
    return 0


def main(argv: list[str] | None = None) -> int:
    logging.basicConfig(level=logging.INFO, format="%(levelname)s: %(message)s")
    parser = build_parser()
    args = parser.parse_args(argv)
    try:
        return asyncio.run(run(args))
    except Exception as exc:
        logger.error("Create super admin failed: %s", exc)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
