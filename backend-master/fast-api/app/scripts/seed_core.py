from __future__ import annotations

import argparse
import asyncio
import logging
from dataclasses import dataclass

from sqlalchemy import select

from app.database.metadata import import_all_models
from app.modules.navigation.models import Menu, MenuGroup
from app.scripts.common import cli_session

import_all_models()

logger = logging.getLogger(__name__)


@dataclass(frozen=True, slots=True)
class CoreMenuGroupSeed:
    group_code: str
    group_name: str


@dataclass(frozen=True, slots=True)
class CoreMenuSeed:
    code: str
    name: str
    group_code: str
    path: str | None
    icon: str | None
    sort_order: int
    product_code: str | None = None
    feature_code: str | None = None
    parent_code: str | None = None


CORE_MENU_GROUPS = (
    CoreMenuGroupSeed("infrastructure", "Infrastructure"),
    CoreMenuGroupSeed(group_code="system", group_name="System Management"),
    CoreMenuGroupSeed(group_code="catalog", group_name="Product & Plans"),
    CoreMenuGroupSeed(group_code="automation", group_name="Automation"),
    CoreMenuGroupSeed(group_code="multimedia", group_name="Multimedia"),
)

CORE_MENUS = (
    CoreMenuSeed(
        "infrastructure",
        "Infrastructure",
        "infrastructure",
        None,
        "server",
        10,
        "infrastructure",
    ),
    CoreMenuSeed(
        "infra.overview",
        "Overview",
        "infrastructure",
        "/cms/infrastructure/overview",
        "layout-dashboard",
        10,
        "infrastructure",
        "infra.nodes",
        "infrastructure",
    ),
    CoreMenuSeed(
        "infra.nodes",
        "Nodes",
        "infrastructure",
        "/cms/infrastructure/nodes",
        "server",
        20,
        "infrastructure",
        "infra.nodes",
        "infrastructure",
    ),
    CoreMenuSeed(
        code="admin.users",
        name="Users",
        group_code="system",
        path="/cms/users",
        icon="users",
        sort_order=10,
    ),
    CoreMenuSeed(
        code="admin.menu-groups",
        name="Menu Groups",
        group_code="system",
        path="/cms/menu-groups",
        icon="folder-tree",
        sort_order=20,
    ),
    CoreMenuSeed(
        code="admin.menus",
        name="Menus",
        group_code="system",
        path="/cms/menus",
        icon="menu",
        sort_order=30,
    ),
    CoreMenuSeed(
        code="admin.products",
        name="Products",
        group_code="catalog",
        path="/cms/products",
        icon="boxes",
        sort_order=10,
    ),
    CoreMenuSeed(
        code="admin.features",
        name="Features",
        group_code="catalog",
        path="/cms/features",
        icon="shield",
        sort_order=20,
    ),
    CoreMenuSeed(
        code="admin.plans",
        name="Plans",
        group_code="catalog",
        path="/cms/plans",
        icon="layers",
        sort_order=30,
    ),
    CoreMenuSeed(
        code="admin.subscriptions",
        name="Subscriptions",
        group_code="catalog",
        path="/cms/subscriptions",
        icon="credit-card",
        sort_order=40,
    ),
    CoreMenuSeed(
        code="automation",
        name="Automation",
        group_code="automation",
        path=None,
        icon="workflow",
        sort_order=10,
        product_code="automation",
    ),
    CoreMenuSeed(
        code="auto.device",
        name="Screen Streaming",
        group_code="infrastructure",
        path="/cms/infrastructure/screen-streaming",
        icon="smartphone",
        sort_order=30,
        product_code="automation",
        feature_code="auto.device",
        parent_code="infrastructure",
    ),
    CoreMenuSeed(
        code="multimedia",
        name="Multimedia",
        group_code="multimedia",
        path=None,
        icon="video",
        sort_order=10,
        product_code="multimedia",
    ),
    CoreMenuSeed(
        code="auto.workflow",
        name="Workflows",
        group_code="automation",
        path="/cms/automation/workflows",
        icon="workflow",
        sort_order=10,
        product_code="automation",
        feature_code="auto.workflow",
        parent_code="automation",
    ),
    CoreMenuSeed(
        code="media.workflow",
        name="Workflows",
        group_code="multimedia",
        path="/cms/multimedia/workflows",
        icon="video",
        sort_order=10,
        product_code="multimedia",
        feature_code="media.workflow",
        parent_code="multimedia",
    ),
)


async def seed_core_navigation(*, dry_run: bool = False) -> tuple[int, int, int, int]:
    async with cli_session() as session:
        async with session.begin():
            group_codes = {item.group_code for item in CORE_MENU_GROUPS}
            existing_group_codes = set(
                await session.scalars(
                    select(MenuGroup.group_code).where(
                        MenuGroup.group_code.in_(group_codes)
                    )
                )
            )
            groups_created = 0
            for definition in CORE_MENU_GROUPS:
                if definition.group_code in existing_group_codes:
                    continue
                session.add(
                    MenuGroup(
                        group_code=definition.group_code,
                        group_name=definition.group_name,
                    )
                )
                groups_created += 1
            await session.flush()

            menu_codes = {item.code for item in CORE_MENUS}
            existing_menus = {
                menu.code: menu
                for menu in await session.scalars(
                    select(Menu).where(Menu.code.in_(menu_codes))
                )
            }
            menus_created = 0
            for definition in CORE_MENUS:
                if definition.code in existing_menus:
                    continue
                parent = (
                    existing_menus.get(definition.parent_code)
                    if definition.parent_code
                    else None
                )
                menu = Menu(
                    code=definition.code,
                    name=definition.name,
                    group_code=definition.group_code,
                    path=definition.path,
                    icon=definition.icon,
                    sort_order=definition.sort_order,
                    product_code=definition.product_code,
                    feature_code=definition.feature_code,
                    parent_id=parent.id if parent else None,
                    is_active=True,
                    is_visible=True,
                )
                session.add(menu)
                existing_menus[definition.code] = menu
                menus_created += 1
                await session.flush()

            if dry_run:
                await session.rollback()

    return (
        groups_created,
        len(CORE_MENU_GROUPS) - groups_created,
        menus_created,
        len(CORE_MENUS) - menus_created,
    )


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Bootstrap non-destructive core menu groups and admin menus."
    )
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument(
        "--check",
        action="store_true",
        help="Validate and print seed definitions without connecting to the database.",
    )
    mode.add_argument(
        "--dry-run",
        action="store_true",
        help="Calculate seed changes and roll back the transaction.",
    )
    return parser


def check_seed_definitions() -> None:
    group_codes = [group.group_code for group in CORE_MENU_GROUPS]
    menu_codes = [menu.code for menu in CORE_MENUS]
    if len(group_codes) != len(set(group_codes)):
        raise ValueError("Core menu group codes must be unique.")
    if len(menu_codes) != len(set(menu_codes)):
        raise ValueError("Core menu codes must be unique.")

    known_groups = set(group_codes)
    known_menu_codes: set[str] = set()
    for menu in CORE_MENUS:
        if menu.group_code not in known_groups:
            raise ValueError(
                f'Unknown group "{menu.group_code}" for menu "{menu.code}".'
            )
        if menu.path is not None and not menu.path.startswith("/cms/"):
            raise ValueError(f'Menu "{menu.code}" must use a /cms path.')
        if menu.parent_code is not None and menu.parent_code not in known_menu_codes:
            raise ValueError(
                f'Parent "{menu.parent_code}" must be defined before menu "{menu.code}".'
            )
        if menu.feature_code is not None and menu.product_code is None:
            raise ValueError(
                f'Menu "{menu.code}" cannot have a feature without a product.'
            )
        known_menu_codes.add(menu.code)


async def run(*, check: bool = False, dry_run: bool = False) -> int:
    check_seed_definitions()
    if check:
        print("Core navigation seed definitions are valid:")
        print(f"- Menu groups: {len(CORE_MENU_GROUPS)}")
        print(f"- Menus: {len(CORE_MENUS)}")
        return 0

    (
        groups_created,
        groups_existing,
        menus_created,
        menus_existing,
    ) = await seed_core_navigation(dry_run=dry_run)
    print("Core navigation seed result:")
    print(f"- Menu groups created: {groups_created}")
    print(f"- Menu groups existing: {groups_existing}")
    print(f"- Menus created: {menus_created}")
    print(f"- Menus existing: {menus_existing}")
    if dry_run:
        print("- Dry run: transaction rolled back")
    return 0


def main(argv: list[str] | None = None) -> int:
    logging.basicConfig(level=logging.INFO, format="%(levelname)s: %(message)s")
    args = build_parser().parse_args(argv)
    try:
        return asyncio.run(run(check=args.check, dry_run=args.dry_run))
    except Exception as exc:
        logger.error("Core seed failed: %s", exc)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
