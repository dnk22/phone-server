from __future__ import annotations

import argparse
import asyncio
import getpass
import logging

from sqlalchemy import select

from app.core.security import hash_password
from app.modules.identity.models import User
from app.scripts.common import cli_session, mask_email, normalize_email, validate_password

logger = logging.getLogger(__name__)


def _prompt_email() -> str:
    return input("System admin email: ")


def _prompt_password() -> str:
    password = getpass.getpass("Password: ")
    confirmation = getpass.getpass("Confirm password: ")
    if password != confirmation:
        raise ValueError("Password confirmation does not match.")
    validate_password(password)
    return password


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
            user = await session.scalar(select(User).where(User.email == normalized_email))

            password: str | None = None
            if user is None or reset_password:
                password = _prompt_password()

            created_user = False
            reset_existing_password = False
            activated_existing_user = False
            promoted_existing_user = False

            if user is None:
                if password is None:
                    raise RuntimeError("Password is required when creating a system admin user.")
                user = User(
                    email=normalized_email,
                    username=None,
                    password_hash=hash_password(password),
                    full_name=full_name,
                    is_active=True,
                    is_system_admin=True,
                )
                session.add(user)
                await session.flush()
                created_user = True
            else:
                if not user.is_system_admin:
                    user.is_system_admin = True
                    promoted_existing_user = True
                if reset_password and password is not None:
                    user.password_hash = hash_password(password)
                    reset_existing_password = True
                if not user.is_active and activate_existing:
                    user.is_active = True
                    activated_existing_user = True

    masked_email = mask_email(normalized_email)
    if created_user:
        return f"Created system admin user {masked_email}."
    message = f"User {masked_email} is already a system admin."
    if promoted_existing_user:
        message = f"Promoted existing user {masked_email} to system admin."
    if reset_existing_password:
        message += " Password was reset."
    if activated_existing_user:
        message += " Existing user was activated."
    return message


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Create or promote a system admin account.")
    parser.add_argument("--email", help="System admin email. Password is still entered interactively.")
    parser.add_argument("--full-name", help="Full name for a newly created user.")
    parser.add_argument(
        "--reset-password",
        action="store_true",
        help="Reset password when the user already exists.",
    )
    parser.add_argument(
        "--activate-existing",
        action="store_true",
        help="Activate an existing inactive user while promoting it.",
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
        logger.error("Create system admin failed: %s", exc)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
