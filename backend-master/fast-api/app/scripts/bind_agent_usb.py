"""Link an enrolled node to an authorized USB device from the trusted Master CLI."""

import argparse
import asyncio
import re

from fastapi import HTTPException

from app.modules.infrastructure.usb_links import bind_usb
from app.scripts.common import cli_session


def identifier(value: str) -> str:
    if not re.fullmatch(r"device-[a-f0-9]{20}", value):
        raise argparse.ArgumentTypeError("Expected a device-* identifier")
    return value


async def run(args: argparse.Namespace) -> None:
    async with cli_session() as db:
        async with db.begin():
            changed = await bind_usb(db, args.device_id, args.usb_device_id)
    print("USB association saved." if changed else "USB association already saved.")
    print("Stop active streams and restart Automation to load the new mapping.")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--device-id", required=True, type=identifier)
    parser.add_argument("--usb-device-id", required=True, type=identifier)
    parser.add_argument("--confirm", required=True, action="store_true",
                        help="Confirm both IDs are the same physical phone and streams are stopped")
    try:
        asyncio.run(run(parser.parse_args()))
    except HTTPException as exc:
        parser.exit(1, f"USB binding rejected: {exc.detail}\n")


if __name__ == "__main__":
    main()
