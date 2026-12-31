"""Inspect/release a stranded admission; local operator only after verified quiescence."""
import argparse
import asyncio
from uuid import UUID

from sqlalchemy import delete, select
from sqlalchemy.engine import make_url

from app.core.config import get_settings
from app.modules.infrastructure.admission import lock_node
from app.modules.infrastructure.models import admission_reservations as reservations
from app.scripts.common import cli_session


async def run(args):
    database = make_url(get_settings().DATABASE_URL)
    if database.database != args.database:
        raise SystemExit("Confirmed database name does not match runtime configuration")
    async with cli_session() as db:
        query = select(reservations).order_by(reservations.c.created_at)
        if args.release is None:
            rows = (await db.execute(query)).mappings().all()
            # Local terminal only; do not publish device IDs in shared evidence.
            for row in rows:
                print(row["reservation_id"], row["device_id"], row["operation"], row["created_at"])
            print(f"{len(rows)} reservation row(s)")
            return
        if not args.confirm_quiesced:
            raise SystemExit("Release requires explicit verified quiescence confirmation")
        rows = (await db.execute(query.where(reservations.c.reservation_id == args.release))).mappings().all()
        if not rows:
            raise SystemExit("No such reservation")
        await lock_node(db, *(row["device_id"] for row in rows))
        result = await db.execute(delete(reservations).where(reservations.c.reservation_id == args.release))
        if result.rowcount != len(rows):
            await db.rollback()
            raise SystemExit("Reservation changed; recheck")
        await db.commit()
        print(f"Released {result.rowcount} reservation row(s); verify device state before retry")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--database", required=True, help="Exact configured dedicated database name")
    parser.add_argument("--release", type=UUID, help="Exact stranded reservation ID; no wildcard")
    parser.add_argument("--confirm-quiesced", action="store_true",
                        help="Confirm all Core writers/CLI and affected Stream/Automation operations are stopped and reconciled")
    asyncio.run(run(parser.parse_args()))


if __name__ == "__main__":
    main()
